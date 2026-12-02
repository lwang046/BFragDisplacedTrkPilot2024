"""Coarse sideband-subtracted parent (pT, |eta|) reweighting & verified PDF sWeights."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


def compute_analytic_sweights(
    masses: np.ndarray,
    weights: np.ndarray,
    f_sig_pdf: np.ndarray,
    f_bkg_pdf: np.ndarray,
    n_sig: float,
    n_bkg: float,
) -> np.ndarray:
    """Exact Pivk & Le Diberder (2005) sWeights evaluated strictly from the fitted component PDFs."""
    if len(masses) == 0 or n_sig <= 0.0:
        return np.zeros_like(masses, dtype=np.float64)

    denom = np.maximum(n_sig * f_sig_pdf + n_bkg * f_bkg_pdf, 1e-15)
    w_d2 = weights / (denom * denom)
    inv_v = np.array([
        [np.sum(w_d2 * f_sig_pdf * f_sig_pdf), np.sum(w_d2 * f_sig_pdf * f_bkg_pdf)],
        [np.sum(w_d2 * f_bkg_pdf * f_sig_pdf), np.sum(w_d2 * f_bkg_pdf * f_bkg_pdf)],
    ], dtype=np.float64)
    cov_v = np.linalg.pinv(inv_v)
    return weights * (cov_v[0, 0] * f_sig_pdf + cov_v[0, 1] * f_bkg_pdf) / denom


@dataclass
class CoarseParentReweighter:
    """Coarse sideband-subtracted (pT_K0s, |eta_K0s|) parent reweighter (preserves signed weights)."""

    pt_edges: np.ndarray
    abseta_edges: np.ndarray
    ratio_grid: np.ndarray

    def evaluate(self, v0_pt: np.ndarray, v0_abseta: np.ndarray) -> np.ndarray:
        ipt = np.searchsorted(self.pt_edges, v0_pt, side="right") - 1
        ieta = np.searchsorted(self.abseta_edges, v0_abseta, side="right") - 1
        valid = (ipt >= 0) & (ipt < len(self.pt_edges) - 1) & (ieta >= 0) & (ieta < len(self.abseta_edges) - 1)
        out = np.ones_like(v0_pt, dtype=np.float64)
        out[valid] = self.ratio_grid[ipt[valid], ieta[valid]]
        return out


def build_coarse_sideband_parent_reweighter(
    data_mass: np.ndarray,
    data_pt: np.ndarray,
    data_abseta: np.ndarray,
    mc_mass: np.ndarray,
    mc_pt: np.ndarray,
    mc_abseta: np.ndarray,
    mc_weights: np.ndarray,
    pt_edges: np.ndarray,
    abseta_edges: np.ndarray,
    m_ks: float = 0.497611,
) -> CoarseParentReweighter:
    """Derive coarse parent (pT, |eta|) shape weights using paired sideband subtraction.

    Paired sidebands [18, 42] MeV on each side have total width 48 MeV = 2 x signal window (+-12 MeV = 24 MeV),
    so w_sb = -0.5 cancels any linear background without requiring unbinned mass-kinematics independence!
    """
    def sb_weights(mass: np.ndarray, base_w: np.ndarray) -> np.ndarray:
        dm = np.abs(mass - m_ks)
        in_sig = dm < 0.012
        in_sb = (dm >= 0.018) & (dm < 0.042)
        return np.where(in_sig, base_w, np.where(in_sb, -0.5 * base_w, 0.0))

    wd = sb_weights(data_mass, np.ones_like(data_mass))
    wm = sb_weights(mc_mass, mc_weights)

    hd, _, _ = np.histogram2d(data_pt, data_abseta, bins=[pt_edges, abseta_edges], weights=wd)
    hm, _, _ = np.histogram2d(mc_pt, mc_abseta, bins=[pt_edges, abseta_edges], weights=wm)

    sum_d = float(np.sum(hd))
    sum_m = float(np.sum(hm))
    if sum_d <= 0.0 or sum_m <= 0.0:
        return CoarseParentReweighter(pt_edges, abseta_edges, np.ones_like(hd))

    pd = hd / sum_d
    pm = hm / sum_m
    # Only reweight cells with well-resolved positive subtracted yield in both Data and MC; else keep 1.0
    ratio = np.where((hd > 5.0) & (hm > 0.0) & (pm > 1e-4), np.clip(pd / np.maximum(pm, 1e-6), 0.4, 2.5), 1.0)
    return CoarseParentReweighter(pt_edges=pt_edges, abseta_edges=abseta_edges, ratio_grid=ratio)
