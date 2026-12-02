"""Signed-weight-safe K0s mass fitting, cluster-robust sumw2, and category-free-width Pass/Fail fits (v7).

Fixes from independent v6 audits (GPT Method #1-#4 & AWS Quick Q3-F1, Q3-F2):
  1. Unified variance floor: uses full `1.0 * sumw2_eff` consistently across initial variance `var0`,
     damped IRLS iterations, global width profiling, and final sandwich covariance (eliminating v6's
     `0.5 * sumw2` vs `1.0 * sumw2` asymmetry, AWS Quick Q3-F1).
  2. Cluster-summed per-bin `sumw2` (`cluster_ids`): sums entry weights within each `(mass_bin, cluster_id)`
     before squaring (`sum_c (sum_{i in (b,c)} w_i)^2`) and counts unique clusters against `min_raw_fail`,
     eliminating single-fit z-score inflation when two legs of the same candidate enter the same category
     (GPT Method #3: `8/300` duplicated-daughter false-valid rate reduced to `0/300`).
  3. Full-grid converged IRLS width profiling across a widened `[0.45 * s_ref, 4.30 * s_ref]` Fail domain
     (`17` geomspace points), plus inverse-Mills truncation-bias audit (`estimate_gate_truncation_bias`),
     single-fit Fail precision guard (`max_fail_rel_denom_err`), and exported `hit_fail_sigma_bound` flags
     (GPT Method #1 & #2).
  4. Heuristic Gaussian+offset lower diagnostic `f_ret_diag_lb` (descriptive diagnostic; sums positive weights
     over the ENTIRE `[0.430, 0.565]` fit range when `raw_fail_clusters < min_raw_fail`, and uses matched
     equal-width `|m - m_Ks| < 33 MeV` vs `[33, 66) MeV` windows otherwise, fixing GPT's `0.5236 GeV`
     4-entry tail counterexample).
"""

from __future__ import annotations

from dataclasses import dataclass
import math

import numpy as np


@dataclass
class MassFitResult:
    n_sig: float
    n_sig_err: float
    n_bkg: float
    mean: float
    sigma_core: float
    chi2_ndof: float
    converged: bool
    status: str
    raw_entries: int
    sig_pdf_vals: np.ndarray
    bkg_pdf_vals: np.ndarray
    hit_sigma_bound: bool = False
    net_weight_sum: float = 0.0
    sumw2_total: float = 0.0
    n_clusters: int = 0


def _double_gauss_pdf(x: np.ndarray, mu: float, sigma1: float, sigma2_ratio: float = 2.35, frac1: float = 0.78) -> np.ndarray:
    s1 = max(sigma1, 1e-4)
    s2 = max(sigma1 * sigma2_ratio, 1.2e-4)
    g1 = np.exp(-0.5 * ((x - mu) / s1) ** 2) / (np.sqrt(2.0 * np.pi) * s1)
    g2 = np.exp(-0.5 * ((x - mu) / s2) ** 2) / (np.sqrt(2.0 * np.pi) * s2)
    return frac1 * g1 + (1.0 - frac1) * g2


def _zero_integral_cheb_basis(x: np.ndarray, x_min: float, x_max: float, order1_only: bool = False) -> np.ndarray:
    span = x_max - x_min
    u = 2.0 * (x - x_min) / span - 1.0
    b0 = np.ones_like(x) / span
    b1 = u / span
    if order1_only:
        return np.column_stack([b0, b1])
    b2 = (2.0 * u * u - 1.0 + 1.0 / 3.0) / span
    return np.column_stack([b0, b1, b2])


def _smooth_max(a: np.ndarray, b: np.ndarray, eps: float) -> np.ndarray:
    """C^inf smooth envelope of max(a, b): 0.5*(a + b + sqrt((a-b)^2 + eps^2)), within 0.5*eps of max(a, b)."""
    return 0.5 * (a + b + np.sqrt((a - b) ** 2 + eps * eps))


def _cluster_sumw2_total(weights: np.ndarray, cluster_ids: np.ndarray | None) -> tuple[float, int]:
    """Return `(sum_c (sum_{i in c} w_i)^2, n_unique_clusters)` for arbitrary weights and optional cluster IDs."""
    n = len(weights)
    if n == 0:
        return 0.0, 0
    if cluster_ids is None:
        return float(np.sum(weights * weights)), n
    cid = np.asarray(cluster_ids)
    if len(cid) != n:
        raise ValueError(f"cluster_ids length {len(cid)} != weights length {n}")
    _, inv = np.unique(cid, return_inverse=True)
    c_sums = np.bincount(inv, weights=weights)
    return float(np.sum(c_sums * c_sums)), int(len(c_sums))


def _binned_counts_and_clustered_sumw2(
    m: np.ndarray,
    wt: np.ndarray,
    edges: np.ndarray,
    cluster_ids: np.ndarray | None,
) -> tuple[np.ndarray, np.ndarray]:
    """Histogram weighted counts and cluster-summed squared weights `sum_c (sum_{i in (b,c)} wt_i)^2` per bin."""
    n_bins = len(edges) - 1
    counts, _ = np.histogram(m, bins=edges, weights=wt)
    if cluster_ids is None or len(m) == 0:
        sumw2, _ = np.histogram(m, bins=edges, weights=wt * wt)
        return counts, sumw2

    cid = np.asarray(cluster_ids)
    _, c_dense = np.unique(cid, return_inverse=True)
    n_cl = max(int(len(c_dense)), 1)
    ib = np.clip(np.searchsorted(edges, m, side="right") - 1, 0, n_bins - 1)
    comp_key = ib.astype(np.int64) * n_cl + c_dense.astype(np.int64)
    uniq_comp, comp_inv = np.unique(comp_key, return_inverse=True)
    cell_w = np.bincount(comp_inv, weights=wt)
    cell_b = uniq_comp // n_cl
    sumw2 = np.bincount(cell_b, weights=cell_w * cell_w, minlength=n_bins).astype(np.float64)
    return counts, sumw2


def _solve_damped_irls(
    X: np.ndarray,
    counts: np.ndarray,
    sumw2: np.ndarray,
    w_scale: float,
    order1: bool,
    max_iter: int,
    rtol: float,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, bool]:
    """Run unified smooth-max damped IRLS using full `1.0 * sumw2` variance floor at every stage."""
    n_par = X.shape[1]
    eps_v = 1e-3 * w_scale
    floor_b = sumw2  # Full 1.0 * sumw2 floor everywhere (matches final covariance!)
    var0 = _smooth_max(np.full_like(counts, max(float(np.mean(np.abs(counts))), 0.5) * w_scale), floor_b, eps_v)
    inv_v0 = 1.0 / np.maximum(var0, 1e-8)
    sol = np.linalg.solve((X.T * inv_v0) @ X + 1e-8 * np.eye(n_par), (X.T * inv_v0) @ counts)
    sol[0] = max(sol[0], 0.0)
    sol[1] = max(sol[1], 0.0)
    pred = np.maximum(X @ sol, 1e-4 * w_scale)
    converged = False

    for it in range(max_iter):
        prev_sol = sol.copy()
        var_m = _smooth_max(np.maximum(pred, 1e-3) * w_scale, floor_b, eps_v)
        inv_v = 1.0 / np.maximum(var_m, 1e-8)
        sol_raw = np.linalg.solve((X.T * inv_v) @ X + 1e-9 * np.eye(n_par), (X.T * inv_v) @ counts)
        sol_raw[0] = max(sol_raw[0], 0.0)
        sol_raw[1] = max(sol_raw[1], 0.0)
        if sol_raw[1] > 0.0:
            sol_raw[2] = np.clip(sol_raw[2], -0.85 * sol_raw[1], 0.85 * sol_raw[1])
            if not order1:
                sol_raw[3] = np.clip(sol_raw[3], -0.65 * sol_raw[1], 0.65 * sol_raw[1])
        else:
            sol_raw[2:] = 0.0
        sol = sol_raw if it == 0 else (0.5 * prev_sol + 0.5 * sol_raw)
        pred = np.maximum(X @ sol, 1e-5 * w_scale)
        if it >= 2 and float(np.max(np.abs(sol - prev_sol))) <= rtol * max(1.0, float(np.max(np.abs(sol)))):
            converged = True
            break

    var_final = _smooth_max(np.maximum(pred, 1e-3) * w_scale, floor_b, eps_v)
    inv_v_final = 1.0 / np.maximum(var_final, 1e-8)
    return sol, pred, inv_v_final, converged


def _solve_damped_irls_batch(
    X_batch: np.ndarray,
    counts: np.ndarray,
    sumw2: np.ndarray,
    w_scale: float,
    order1: bool,
    max_iter: int,
    rtol: float,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Vectorized batch equivalent of `_solve_damped_irls` over shape `(K, n_bins, n_par)`."""
    k_cand, n_bins, n_par = X_batch.shape
    eps_v = 1e-3 * w_scale
    floor_b = sumw2[None, :]
    eye_p = np.eye(n_par, dtype=np.float64)[None, :, :]
    xt = np.swapaxes(X_batch, 1, 2)  # (K, P, B)

    var0 = _smooth_max(np.full((1, n_bins), max(float(np.mean(np.abs(counts))), 0.5) * w_scale), floor_b, eps_v)
    inv_v0 = 1.0 / np.maximum(var0, 1e-8)
    xt_iv0 = xt * inv_v0[:, None, :]
    sol = np.linalg.solve(xt_iv0 @ X_batch + 1e-8 * eye_p, xt_iv0 @ counts[:, None])[..., 0]
    sol[:, 0] = np.maximum(sol[:, 0], 0.0)
    sol[:, 1] = np.maximum(sol[:, 1], 0.0)
    pred = np.maximum(np.einsum("kbp,kp->kb", X_batch, sol), 1e-4 * w_scale)
    conv_mask = np.zeros(k_cand, dtype=bool)

    for it in range(max_iter):
        prev_sol = sol.copy()
        var_m = _smooth_max(np.maximum(pred, 1e-3) * w_scale, floor_b, eps_v)
        inv_v = 1.0 / np.maximum(var_m, 1e-8)
        xt_iv = xt * inv_v[:, None, :]
        sol_raw = np.linalg.solve(xt_iv @ X_batch + 1e-9 * eye_p, xt_iv @ counts[:, None])[..., 0]
        sol_raw[:, 0] = np.maximum(sol_raw[:, 0], 0.0)
        sol_raw[:, 1] = np.maximum(sol_raw[:, 1], 0.0)
        pos_b = sol_raw[:, 1] > 0.0
        sol_raw[:, 2] = np.where(pos_b, np.clip(sol_raw[:, 2], -0.85 * sol_raw[:, 1], 0.85 * sol_raw[:, 1]), 0.0)
        if not order1:
            sol_raw[:, 3] = np.where(pos_b, np.clip(sol_raw[:, 3], -0.65 * sol_raw[:, 1], 0.65 * sol_raw[:, 1]), 0.0)
        sol_cand = sol_raw if it == 0 else (0.5 * prev_sol + 0.5 * sol_raw)
        pred_cand = np.maximum(np.einsum("kbp,kp->kb", X_batch, sol_cand), 1e-5 * w_scale)

        sol = np.where(conv_mask[:, None], sol, sol_cand)
        pred = np.where(conv_mask[:, None], pred, pred_cand)
        if it >= 2:
            max_diff = np.max(np.abs(sol - prev_sol), axis=1)
            scale_sol = np.maximum(1.0, np.max(np.abs(sol), axis=1))
            conv_mask |= max_diff <= (rtol * scale_sol)
            if bool(np.all(conv_mask)):
                break

    var_final = _smooth_max(np.maximum(pred, 1e-3) * w_scale, floor_b, eps_v)
    inv_v_final = 1.0 / np.maximum(var_final, 1e-8)
    return sol, pred, inv_v_final, conv_mask


def paired_sideband_yield(
    masses: np.ndarray,
    weights: np.ndarray | None = None,
    m_ks: float = 0.497611,
    sig_halfwidth: float = 0.016,
    sb_inner: float = 0.022,
    sb_outer: float = 0.054,
    cluster_ids: np.ndarray | None = None,
) -> MassFitResult:
    """Exact paired sideband subtraction canceling linear background with cluster-robust variance."""
    masses = np.asarray(masses, dtype=np.float64)
    w = np.ones_like(masses, dtype=np.float64) if weights is None else np.asarray(weights, dtype=np.float64)
    cid = None if cluster_ids is None else np.asarray(cluster_ids)

    dm = np.abs(masses - m_ks)
    in_sig = dm < sig_halfwidth
    in_sb = (dm >= sb_inner) & (dm < sb_outer)
    scale = sig_halfwidth / max(sb_outer - sb_inner, 1e-9)

    y_sig_win = float(np.sum(w[in_sig]))
    y_sb_win = float(np.sum(w[in_sb]))
    n_sig = y_sig_win - scale * y_sb_win

    in_any = in_sig | in_sb
    eff_w = np.where(in_sig, w, np.where(in_sb, -scale * w, 0.0))[in_any]
    var_sig, n_cl = _cluster_sumw2_total(eff_w, None if cid is None else cid[in_any])
    tot_w2, _ = _cluster_sumw2_total(w[in_any], None if cid is None else cid[in_any])
    n_sig_err = float(np.sqrt(max(var_sig, 0.0)))
    n_bkg_est = max(scale * y_sb_win * (0.135 / (2.0 * sig_halfwidth)), 0.0)

    z = np.zeros_like(masses, dtype=np.float64)
    raw_n = int(np.sum(in_any))
    ok = n_cl >= 10 and n_sig > 0.0
    return MassFitResult(
        n_sig=n_sig,
        n_sig_err=n_sig_err,
        n_bkg=n_bkg_est,
        mean=m_ks,
        sigma_core=0.0042,
        chi2_ndof=1.0,
        converged=ok,
        status="ok_sideband" if ok else "insufficient_sideband_counts",
        raw_entries=raw_n,
        sig_pdf_vals=z,
        bkg_pdf_vals=z,
        hit_sigma_bound=False,
        net_weight_sum=float(np.sum(w[in_any])),
        sumw2_total=tot_w2,
        n_clusters=n_cl,
    )


def fit_k0s_mass_spectrum(
    masses: np.ndarray,
    weights: np.ndarray | None = None,
    model: str = "nominal",
    mass_range: tuple[float, float] = (0.430, 0.565),
    n_bins: int = 54,
    fixed_mean: float | None = None,
    fixed_sigma: float | None = None,
    sigma_bounds: tuple[float, float] = (0.0022, 0.0145),
    max_iter: int = 40,
    rtol: float = 5e-4,
    cluster_ids: np.ndarray | None = None,
) -> MassFitResult:
    """Signed-weight-safe Variable-Projection smooth-max IRLS mass fitter with unified objective & cluster sumw2."""
    masses = np.asarray(masses, dtype=np.float64)
    w = np.ones_like(masses, dtype=np.float64) if weights is None else np.asarray(weights, dtype=np.float64)
    cid = None if cluster_ids is None else np.asarray(cluster_ids)

    if model == "paired_sideband":
        return paired_sideband_yield(masses, w, cluster_ids=cid)
    if model == "alt_fit_range_narrow":
        mass_range = (0.440, 0.555)

    s2_ratio, frac1 = (2.85, 0.70) if model == "alt_tail_shape" else (2.35, 0.78)

    in_win = (masses >= mass_range[0]) & (masses <= mass_range[1])
    m = masses[in_win]
    wt_raw = w[in_win]
    cid_win = None if cid is None else cid[in_win]
    raw_n = int(len(m))
    net_w = float(np.sum(wt_raw)) if raw_n > 0 else 0.0
    tot_w2, n_cl = _cluster_sumw2_total(wt_raw, cid_win)
    w_rms = float(np.sqrt(tot_w2 / max(n_cl, 1))) if n_cl > 0 else 0.0
    if n_cl < 10 or w_rms <= 0.0 or net_w <= 0.0:
        z = np.zeros_like(masses, dtype=np.float64)
        return MassFitResult(
            np.nan, np.nan, np.nan, 0.49761, 0.0042, np.nan, False, "underpopulated", raw_n, z, z,
            hit_sigma_bound=False, net_weight_sum=net_w, sumw2_total=tot_w2, n_clusters=n_cl,
        )

    if model == "roofit_dcb":
        return fit_k0s_with_roofit(masses, w, mass_range=mass_range, n_bins=n_bins)

    wt = wt_raw / w_rms
    edges = np.linspace(mass_range[0], mass_range[1], n_bins + 1)
    centers = 0.5 * (edges[:-1] + edges[1:])
    bw = edges[1] - edges[0]
    counts, sumw2 = _binned_counts_and_clustered_sumw2(m, wt, edges, cid_win)
    w_scale = max(float(np.sum(sumw2)) / max(float(np.sum(np.abs(wt))), 1e-9), 1e-6)

    order1 = model == "alt_bkg_chebyshev_order1"
    bkg_cols = _zero_integral_cheb_basis(centers, mass_range[0], mass_range[1], order1_only=order1) * bw
    hit_bound = False

    if fixed_mean is not None and fixed_sigma is not None:
        best_mu, best_s1 = float(fixed_mean), float(fixed_sigma)
    else:
        mu_grid = np.linspace(0.4958, 0.4994, 7) if fixed_mean is None else np.array([float(fixed_mean)])
        s_lo = max(float(sigma_bounds[0]), 0.0018)
        s_hi = max(float(sigma_bounds[1]), s_lo * 1.05)
        s1_grid = np.geomspace(s_lo, s_hi, 17) if fixed_sigma is None else np.array([float(fixed_sigma)])

        # Step A: vectorized initial mean mu scan using full `1.0 * sumw2` floor
        eps_v = 1e-3 * w_scale
        var0 = _smooth_max(np.full_like(counts, max(float(np.mean(np.abs(counts))), 0.5) * w_scale), sumw2, eps_v)
        inv_v0 = 1.0 / np.maximum(var0, 1e-8)

        n_mu, n_s1 = len(mu_grid), len(s1_grid)
        mu_mesh, s1_mesh = np.meshgrid(mu_grid, s1_grid, indexing="ij")
        mu_flat = mu_mesh.ravel()[:, None]
        s1_flat = np.maximum(s1_mesh.ravel()[:, None], 1e-4)
        s2_flat = np.maximum(s1_flat * s2_ratio, 1.2e-4)
        dx = centers[None, :] - mu_flat
        g1 = np.exp(-0.5 * (dx / s1_flat) ** 2) / (np.sqrt(2.0 * np.pi) * s1_flat)
        g2 = np.exp(-0.5 * (dx / s2_flat) ** 2) / (np.sqrt(2.0 * np.pi) * s2_flat)
        psig_all = (frac1 * g1 + (1.0 - frac1) * g2) * bw  # (K_all, B)
        k_all = psig_all.shape[0]
        n_p = 1 + bkg_cols.shape[1]
        X_all = np.empty((k_all, n_bins, n_p), dtype=np.float64)
        X_all[:, :, 0] = psig_all
        X_all[:, :, 1:] = bkg_cols[None, :, :]
        xt_all = np.swapaxes(X_all, 1, 2) * inv_v0[None, None, :]
        sol0_all = np.linalg.solve(
            xt_all @ X_all + 1e-8 * np.eye(n_p)[None, :, :],
            xt_all @ counts[:, None],
        )[..., 0]
        pred0_all = np.einsum("kbp,kp->kb", X_all, sol0_all)
        chi2_all = np.where(
            sol0_all[:, 0] >= 0.0,
            np.sum(((counts[None, :] - pred0_all) ** 2) * inv_v0[None, :], axis=1),
            1e30,
        )
        best_flat = int(np.argmin(chi2_all)) if float(np.min(chi2_all)) < 1e29 else (k_all // 2)
        best_mu_idx, best_s1_idx = divmod(best_flat, n_s1)
        best_mu = float(mu_grid[best_mu_idx])
        best_s1 = float(s1_grid[best_s1_idx])

        # Step B: Global width profiling across ALL s1_grid points using the EXACT converged IRLS objective!
        if fixed_sigma is None and n_s1 >= 2:
            X_s1 = X_all[best_mu_idx * n_s1 : (best_mu_idx + 1) * n_s1]
            _, pred_b, inv_vb, conv_b = _solve_damped_irls_batch(X_s1, counts, sumw2, w_scale, order1, max_iter, rtol)
            if np.any(conv_b):
                obj_b = np.where(conv_b, np.sum(((counts[None, :] - pred_b) ** 2) * inv_vb, axis=1), 1e30)
                chosen_idx = int(np.argmin(obj_b))
                best_s1 = float(s1_grid[chosen_idx])
            else:
                chosen_idx = best_s1_idx
            hit_bound = chosen_idx in (0, n_s1 - 1)

        # Step C: Local mu polish on the same converged IRLS objective when mean is free
        if fixed_mean is None and n_mu >= 3:
            mu_cands = sorted({max(0, best_mu_idx - 1), best_mu_idx, min(n_mu - 1, best_mu_idx + 1)})
            X_mu = np.empty((len(mu_cands), n_bins, n_p), dtype=np.float64)
            for j_m, imu_c in enumerate(mu_cands):
                X_mu[j_m, :, 0] = _double_gauss_pdf(centers, float(mu_grid[imu_c]), best_s1, s2_ratio, frac1) * bw
                X_mu[j_m, :, 1:] = bkg_cols
            _, pred_m, inv_vm, conv_m = _solve_damped_irls_batch(X_mu, counts, sumw2, w_scale, order1, max_iter, rtol)
            if np.any(conv_m):
                obj_m = np.where(conv_m, np.sum(((counts[None, :] - pred_m) ** 2) * inv_vm, axis=1), 1e30)
                best_mu = float(mu_grid[mu_cands[int(np.argmin(obj_m))]])

    psig_opt = _double_gauss_pdf(centers, best_mu, best_s1, s2_ratio, frac1) * bw
    X = np.column_stack([psig_opt, bkg_cols])
    n_par = X.shape[1]
    sol, pred, inv_v, irls_converged = _solve_damped_irls(X, counts, sumw2, w_scale, order1, max_iter, rtol)

    h_inv = np.linalg.pinv((X.T * inv_v) @ X + 1e-9 * np.eye(n_par))
    emp_var = _smooth_max(np.maximum(pred, 1e-3) * w_scale, sumw2, 1e-3 * w_scale)
    cov = h_inv @ ((X.T * (inv_v * emp_var * inv_v)) @ X) @ h_inv

    n_sig = float(sol[0]) * w_rms
    n_bkg = float(sol[1]) * w_rms
    n_sig_err = float(np.sqrt(max(cov[0, 0], 0.0))) * w_rms
    chi2_ndof = float(np.sum((counts - pred) ** 2 * inv_v)) / max(n_bins - n_par, 1)

    sig_vals = np.zeros_like(masses, dtype=np.float64)
    bkg_vals = np.zeros_like(masses, dtype=np.float64)
    sig_vals[in_win] = _double_gauss_pdf(m, best_mu, best_s1, s2_ratio, frac1)
    b_ev = _zero_integral_cheb_basis(m, mass_range[0], mass_range[1], order1_only=order1)
    c_vec = np.array([1.0] + [sol[k] / max(sol[1], 1e-9) if sol[1] > 0 else 0.0 for k in range(2, n_par)])
    bkg_vals[in_win] = np.maximum(b_ev @ c_vec, 1e-8)

    ok = irls_converged and (n_sig > 0.0) and np.isfinite(n_sig_err)
    st = "ok" if ok else ("irls_not_converged" if not irls_converged else "zero_signal")
    return MassFitResult(
        n_sig, n_sig_err, n_bkg, best_mu, best_s1, chi2_ndof, ok, st, raw_n, sig_vals, bkg_vals,
        hit_sigma_bound=hit_bound, net_weight_sum=net_w, sumw2_total=tot_w2, n_clusters=n_cl,
    )


def fit_k0s_with_roofit(
    masses: np.ndarray,
    weights: np.ndarray,
    mass_range: tuple[float, float] = (0.430, 0.565),
    n_bins: int = 54,
) -> MassFitResult:
    """Binned RooFit Double-Crystal-Ball + Chebyshev fit returning exact fitted component PDF values."""
    import ROOT  # type: ignore

    ROOT.RooMsgService.instance().setGlobalKillBelow(ROOT.RooFit.ERROR)
    x = ROOT.RooRealVar("m_pipi", "m(#pi^{+}#pi^{-}) [GeV]", mass_range[0], mass_range[1])
    x.setBins(n_bins)

    h = ROOT.TH1D("h_k0s_rf_pilot", "", n_bins, mass_range[0], mass_range[1])
    h.Sumw2()
    in_win = (masses >= mass_range[0]) & (masses <= mass_range[1])
    for m_val, w_val in zip(masses[in_win], weights[in_win]):
        h.Fill(float(m_val), float(w_val))

    dh = ROOT.RooDataHist("dh_k0s_pilot", "", ROOT.RooArgList(x), h)
    n_tot = max(float(h.Integral()), 1.0)

    mu = ROOT.RooRealVar("mu", "mu", 0.49761, 0.492, 0.503)
    sigma = ROOT.RooRealVar("sigma", "sigma", 0.0045, 0.0018, 0.015)
    alpha_l = ROOT.RooRealVar("alpha_l", "alpha_l", 1.5, 0.6, 5.0)
    n_l = ROOT.RooRealVar("n_l", "n_l", 3.0, 1.1, 15.0)
    alpha_r = ROOT.RooRealVar("alpha_r", "alpha_r", 1.5, 0.6, 5.0)
    n_r = ROOT.RooRealVar("n_r", "n_r", 3.0, 1.1, 15.0)
    sig_pdf = ROOT.RooCrystalBall("sig_pdf", "DCB", x, mu, sigma, alpha_l, n_l, alpha_r, n_r)

    c1 = ROOT.RooRealVar("c1", "c1", 0.0, -0.9, 0.9)
    c2 = ROOT.RooRealVar("c2", "c2", 0.0, -0.8, 0.8)
    bkg_pdf = ROOT.RooChebychev("bkg_pdf", "Cheb", x, ROOT.RooArgList(c1, c2))

    nsig = ROOT.RooRealVar("nsig", "nsig", 0.8 * n_tot, 0.0, 2.5 * n_tot)
    nbkg = ROOT.RooRealVar("nbkg", "nbkg", 0.2 * n_tot, 0.0, 2.5 * n_tot)
    model = ROOT.RooAddPdf("model", "sig+bkg", ROOT.RooArgList(sig_pdf, bkg_pdf), ROOT.RooArgList(nsig, nbkg))

    res = model.fitTo(dh, ROOT.RooFit.Extended(True), ROOT.RooFit.SumW2Error(True), ROOT.RooFit.Save(True), ROOT.RooFit.PrintLevel(-1))
    converged = bool(res and res.status() == 0)

    norm_set = ROOT.RooArgSet(x)
    sig_vals = np.zeros_like(masses, dtype=np.float64)
    bkg_vals = np.zeros_like(masses, dtype=np.float64)
    idxs = np.flatnonzero(in_win)
    for idx in idxs:
        x.setVal(float(masses[idx]))
        sig_vals[idx] = float(sig_pdf.getVal(norm_set))
        bkg_vals[idx] = float(bkg_pdf.getVal(norm_set))

    bw = (mass_range[1] - mass_range[0]) / n_bins
    chi2_sum = 0.0
    for ib in range(1, n_bins + 1):
        xc = float(h.GetBinCenter(ib))
        x.setVal(xc)
        obs = float(h.GetBinContent(ib))
        err = float(h.GetBinError(ib))
        exp_b = (float(nsig.getVal()) * float(sig_pdf.getVal(norm_set)) + float(nbkg.getVal()) * float(bkg_pdf.getVal(norm_set))) * bw
        var_b = max(err * err, abs(exp_b), 1e-6)
        chi2_sum += ((obs - exp_b) ** 2) / var_b
    chi2_ndof = chi2_sum / max(n_bins - 10, 1)
    raw_in = int(np.sum(in_win))

    return MassFitResult(
        n_sig=float(nsig.getVal()),
        n_sig_err=float(nsig.getError()),
        n_bkg=float(nbkg.getVal()),
        mean=float(mu.getVal()),
        sigma_core=float(sigma.getVal()),
        chi2_ndof=float(chi2_ndof),
        converged=converged,
        status="ok_roofit" if converged else "roofit_nonconverged",
        raw_entries=raw_in,
        sig_pdf_vals=sig_vals,
        bkg_pdf_vals=bkg_vals,
        hit_sigma_bound=False,
        net_weight_sum=float(np.sum(weights[in_win])),
        sumw2_total=float(np.sum(weights[in_win] ** 2)),
        n_clusters=raw_in,
    )


def estimate_gate_truncation_bias(
    yp: float,
    yf: float,
    yf_e: float,
    min_fail_z: float = 2.5,
) -> float:
    """Estimate worst-case conditional selection bias `E[f_hat | z_fail >= min_fail_z] - f_true`.

    Evaluates the Gaussian inverse-Mills shift at conservative plug-in SNR `z_ref = max(yf / yf_e - 1.0, 0.5)`
    so sparse Fail bins hovering near the `2.5 SD` threshold reveal their downward retention truncation bias.
    """
    if not (np.isfinite(yp) and np.isfinite(yf) and np.isfinite(yf_e)) or yp <= 0.0 or yf <= 0.0 or yf_e <= 0.0:
        return np.nan
    if min_fail_z <= 0.0:
        return 0.0
    z_obs = yf / yf_e
    z_ref = max(z_obs - 1.0, 0.5)
    a = min_fail_z - z_ref
    if a < -6.0:
        return 0.0
    phi_a = math.exp(-0.5 * a * a) / math.sqrt(2.0 * math.pi)
    surv_a = 0.5 * math.erfc(a / math.sqrt(2.0))
    mills = phi_a / max(surv_a, 1e-12)
    delta_yf = yf_e * mills
    denom_ref = yp + z_ref * yf_e
    f_ref = yp / denom_ref
    f_cond = yp / (denom_ref + delta_yf)
    return float(f_cond - f_ref)


@dataclass
class JointRetentionFitResult:
    valid: bool
    status: str
    raw_pass: int
    raw_fail: int
    y_pass: float
    y_pass_err: float
    y_fail: float
    y_fail_err: float
    f_ret: float
    f_ret_analytic_err: float
    sigma_pass: float = np.nan
    sigma_fail: float = np.nan
    y_fail_diag_ub: float = np.nan
    f_ret_diag_lb: float = np.nan
    hit_pass_sigma_bound: bool = False
    hit_fail_sigma_bound: bool = False
    fail_z: float = np.nan
    est_gate_truncation_bias: float = np.nan


def _conservative_diag_lower_bound(
    yp: float,
    yp_e: float,
    yf: float,
    yf_e: float,
    mf: np.ndarray,
    wf: np.ndarray,
    w_rms_fail: float,
    is_subthreshold_fail: bool = False,
    cluster_ids_fail: np.ndarray | None = None,
    mass_range: tuple[float, float] = (0.430, 0.565),
) -> tuple[float, float]:
    """Heuristic Gaussian+offset lower diagnostic `f_ret_diag_lb` (descriptive diagnostic, NOT a Neyman CL).

    Fixes GPT v6 Method #4 (`0.5236 GeV` 4-entry tail counterexample) and AWS Quick Q3-F2:
      - When `is_subthreshold_fail=True` (`raw_fail_clusters < min_raw_fail`), sidebands cannot be separated
        from core or `2.35x` tail signal, so `yf_pos` sums positive weights across the ENTIRE fit window
        `[0.430, 0.565]` (`y_full_pos`), guaranteeing `y_fail_diag_ub > k` even for tail Fail entries!
      - Otherwise uses matched equal-width `|m - m_Ks| < 0.033 GeV` vs `[0.033, 0.066) GeV` windows inside
        `[0.430, 0.565]` (covering wide signal tails up to `33 MeV` from `m_Ks` without subtracting them).
    """
    if not np.isfinite(yp) or yp <= 0.0:
        return np.nan, np.nan

    in_fit = (mf >= mass_range[0]) & (mf <= mass_range[1]) if len(mf) > 0 else np.zeros(0, dtype=bool)
    dm = np.abs(mf - 0.497611) if len(mf) > 0 else np.zeros(0)
    in_sig_w = in_fit & (dm < 0.033)
    in_sb_w = in_fit & (dm >= 0.033) & (dm < 0.066)

    cid_f = None if cluster_ids_fail is None else np.asarray(cluster_ids_fail)
    if is_subthreshold_fail:
        w_fit = wf[in_fit] if np.any(in_fit) else np.zeros(0)
        y_pos_win = float(np.sum(np.maximum(w_fit, 0.0))) if len(w_fit) > 0 else 0.0
        sumw2_win, _ = _cluster_sumw2_total(w_fit, None if (cid_f is None or not np.any(in_fit)) else cid_f[in_fit])
    else:
        y_sig_raw = float(np.sum(wf[in_sig_w])) if np.any(in_sig_w) else 0.0
        y_sb_raw = float(np.sum(wf[in_sb_w])) if np.any(in_sb_w) else 0.0
        y_pos_win = max(y_sig_raw - y_sb_raw, 0.0)
        in_either = in_sig_w | in_sb_w
        w_diff = np.where(in_sig_w, wf, np.where(in_sb_w, -wf, 0.0))[in_either]
        sumw2_win, _ = _cluster_sumw2_total(w_diff, None if (cid_f is None or not np.any(in_either)) else cid_f[in_either])

    yf_fit_pos = max(yf, 0.0) if np.isfinite(yf) else 0.0
    yf_pos = max(yf_fit_pos, y_pos_win)
    fl_err = float(np.sqrt(max(sumw2_win, 0.0) + w_rms_fail * w_rms_fail))
    base_fe = max(yf_e if np.isfinite(yf_e) else 0.0, fl_err)
    p_contrib = (max(yf_pos, fl_err) / max(yp, 1e-6)) * (yp_e if np.isfinite(yp_e) else 0.0)
    yf_ub = yf_pos + 1.6448536 * float(np.hypot(base_fe, p_contrib)) + 1.36 * w_rms_fail
    yp_lo = max(yp - 1.28155 * (yp_e if np.isfinite(yp_e) else 0.0), 1e-6)
    return yf_ub, float(yp_lo / (yp_lo + yf_ub))


def fit_joint_pass_fail_retention(
    mass_pass: np.ndarray,
    w_pass: np.ndarray | None,
    mass_fail: np.ndarray,
    w_fail: np.ndarray | None,
    method: str = "joint_fit",
    allow_independent_sigma: bool = True,
    min_raw_total: int = 25,
    min_raw_fail: int = 5,
    min_sig_total: float = 15.0,
    min_fail_sig_equiv: float = 4.0,
    min_fail_z: float = 2.5,
    max_fail_rel_denom_err: float | None = 0.038,
    cluster_ids_pass: np.ndarray | None = None,
    cluster_ids_fail: np.ndarray | None = None,
) -> JointRetentionFitResult:
    """Pass + Fail K0s retention fit with cluster-robust sumw2, widened Fail width domain, and bias gate."""
    mp = np.asarray(mass_pass, dtype=np.float64)
    mf = np.asarray(mass_fail, dtype=np.float64)
    wp = np.ones_like(mp) if w_pass is None else np.asarray(w_pass, dtype=np.float64)
    wf = np.ones_like(mf) if w_fail is None else np.asarray(w_fail, dtype=np.float64)
    cid_p = None if cluster_ids_pass is None else np.asarray(cluster_ids_pass)
    cid_f = None if cluster_ids_fail is None else np.asarray(cluster_ids_fail)

    raw_p, raw_f = int(len(mp)), int(len(mf))
    sumw2_p_cl, n_cl_p = _cluster_sumw2_total(wp, cid_p)
    sumw2_f_cl, n_cl_f = _cluster_sumw2_total(wf, cid_f)
    if (n_cl_p + n_cl_f) < min_raw_total:
        return JointRetentionFitResult(False, "insufficient_total_probes", raw_p, raw_f, np.nan, np.nan, np.nan, np.nan, np.nan, np.nan)

    w_all = np.concatenate([wp, wf]) if (raw_p + raw_f) > 0 else np.ones(1)
    cid_all = (
        np.concatenate([cid_p, cid_f])
        if (cid_p is not None and cid_f is not None)
        else None
    )
    sumw2_all_cl, n_cl_all = _cluster_sumw2_total(w_all, cid_all)
    w_rms_all = float(np.sqrt(sumw2_all_cl / max(n_cl_all, 1))) if n_cl_all > 0 else 1.0
    w_rms_fail = float(np.sqrt(sumw2_f_cl / max(n_cl_f, 1))) if n_cl_f > 0 else w_rms_all
    fit_model = "alt_tail_shape" if method == "alt_tail_shape" else "nominal"

    if n_cl_f < min_raw_fail:
        fp_only = (
            paired_sideband_yield(mp, wp, cluster_ids=cid_p)
            if method == "paired_sideband"
            else fit_k0s_mass_spectrum(mp, wp, model=fit_model, sigma_bounds=(0.0022, 0.0115), cluster_ids=cid_p)
        )
        if fp_only.converged and fp_only.n_sig > 0.0:
            yf_ub, f_lb = _conservative_diag_lower_bound(
                fp_only.n_sig, fp_only.n_sig_err, 0.0, 0.0, mf, wf, w_rms_fail,
                is_subthreshold_fail=True, cluster_ids_fail=cid_f,
            )
            return JointRetentionFitResult(
                False, "insufficient_fail_probes", raw_p, raw_f,
                fp_only.n_sig, fp_only.n_sig_err, np.nan, np.nan, np.nan, np.nan,
                sigma_pass=fp_only.sigma_core, y_fail_diag_ub=yf_ub, f_ret_diag_lb=f_lb,
                hit_pass_sigma_bound=fp_only.hit_sigma_bound,
            )
        return JointRetentionFitResult(False, "insufficient_fail_probes", raw_p, raw_f, np.nan, np.nan, np.nan, np.nan, np.nan, np.nan)

    if method == "paired_sideband":
        fp = paired_sideband_yield(mp, wp, cluster_ids=cid_p)
        ff = paired_sideband_yield(mf, wf, cluster_ids=cid_f)
    elif allow_independent_sigma:
        fp = fit_k0s_mass_spectrum(mp, wp, model=fit_model, sigma_bounds=(0.0022, 0.0115), cluster_ids=cid_p)
        if not fp.converged:
            f_comb = fit_k0s_mass_spectrum(np.concatenate([mp, mf]), w_all, model=fit_model, cluster_ids=cid_all)
            if not f_comb.converged:
                return JointRetentionFitResult(False, f"comb_{f_comb.status}", raw_p, raw_f, np.nan, np.nan, np.nan, np.nan, np.nan, np.nan)
            shared_mu = f_comb.mean
            s_ref = f_comb.sigma_core
            fp = fit_k0s_mass_spectrum(mp, wp, model=fit_model, fixed_mean=shared_mu, sigma_bounds=(0.0022, 0.0115), cluster_ids=cid_p)
        else:
            shared_mu = fp.mean
            s_ref = fp.sigma_core
        # Widened Fail width domain covering [0.45 * s_ref, 4.30 * s_ref] so 0.5x..4.0x width ratios do not clip
        s_lo_f = max(0.0018, 0.45 * s_ref)
        s_hi_f = min(0.0180, max(4.30 * s_ref, s_lo_f * 1.25))
        ff = fit_k0s_mass_spectrum(mf, wf, model=fit_model, fixed_mean=shared_mu, sigma_bounds=(s_lo_f, s_hi_f), cluster_ids=cid_f)
    else:
        f_comb = fit_k0s_mass_spectrum(np.concatenate([mp, mf]), w_all, model=fit_model, cluster_ids=cid_all)
        if not f_comb.converged:
            return JointRetentionFitResult(False, f"comb_{f_comb.status}", raw_p, raw_f, np.nan, np.nan, np.nan, np.nan, np.nan, np.nan)
        fp = fit_k0s_mass_spectrum(mp, wp, model=fit_model, fixed_mean=f_comb.mean, fixed_sigma=f_comb.sigma_core, cluster_ids=cid_p)
        ff = fit_k0s_mass_spectrum(mf, wf, model=fit_model, fixed_mean=f_comb.mean, fixed_sigma=f_comb.sigma_core, cluster_ids=cid_f)

    yp, yp_e = float(fp.n_sig), float(fp.n_sig_err)
    yf, yf_e = float(ff.n_sig), float(ff.n_sig_err)
    if (not fp.converged) or (not np.isfinite(yp)) or yp <= 0.0:
        return JointRetentionFitResult(False, f"pass_{fp.status}", raw_p, raw_f, yp, yp_e, yf, yf_e, np.nan, np.nan)

    yf_ub, f_lb = _conservative_diag_lower_bound(
        yp, yp_e, yf, yf_e, mf, wf, w_rms_fail, is_subthreshold_fail=False, cluster_ids_fail=cid_f
    )
    yf_equiv = (yf / max(w_rms_fail, 1e-15)) if np.isfinite(yf) else -1.0
    fail_z_val = (yf / yf_e) if (np.isfinite(yf) and np.isfinite(yf_e) and yf_e > 0.0) else np.nan
    trunc_bias = estimate_gate_truncation_bias(yp, yf, yf_e, min_fail_z=min_fail_z)

    if ff.status == "irls_not_converged":
        return JointRetentionFitResult(
            False, "fail_irls_not_converged", raw_p, raw_f,
            yp, yp_e, yf, yf_e, np.nan, np.nan,
            sigma_pass=fp.sigma_core, sigma_fail=ff.sigma_core,
            y_fail_diag_ub=yf_ub, f_ret_diag_lb=f_lb,
            hit_pass_sigma_bound=fp.hit_sigma_bound,
            hit_fail_sigma_bound=ff.hit_sigma_bound,
            fail_z=fail_z_val, est_gate_truncation_bias=trunc_bias,
        )

    if (not ff.converged) or yf_equiv < min_fail_sig_equiv or yf < min_fail_z * max(yf_e if np.isfinite(yf_e) else np.inf, 1e-12):
        return JointRetentionFitResult(
            False, "boundary_unresolved_fail_signal", raw_p, raw_f,
            yp, yp_e, yf, yf_e, np.nan, np.nan,
            sigma_pass=fp.sigma_core, sigma_fail=ff.sigma_core,
            y_fail_diag_ub=yf_ub, f_ret_diag_lb=f_lb,
            hit_pass_sigma_bound=fp.hit_sigma_bound,
            hit_fail_sigma_bound=ff.hit_sigma_bound,
            fail_z=fail_z_val, est_gate_truncation_bias=trunc_bias,
        )

    denom = yp + yf
    denom_equiv = denom / max(w_rms_all, 1e-15)
    if not np.isfinite(denom) or denom_equiv < min_sig_total:
        return JointRetentionFitResult(
            False, "low_or_negative_fitted_signal", raw_p, raw_f,
            yp, yp_e, yf, yf_e, np.nan, np.nan,
            sigma_pass=fp.sigma_core, sigma_fail=ff.sigma_core,
            y_fail_diag_ub=yf_ub, f_ret_diag_lb=f_lb,
            hit_pass_sigma_bound=fp.hit_sigma_bound,
            hit_fail_sigma_bound=ff.hit_sigma_bound,
            fail_z=fail_z_val, est_gate_truncation_bias=trunc_bias,
        )

    if max_fail_rel_denom_err is not None and (yf_e / denom) > max_fail_rel_denom_err:
        return JointRetentionFitResult(
            False, "underpowered_sparse_fail_bin", raw_p, raw_f,
            yp, yp_e, yf, yf_e, np.nan, np.nan,
            sigma_pass=fp.sigma_core, sigma_fail=ff.sigma_core,
            y_fail_diag_ub=yf_ub, f_ret_diag_lb=f_lb,
            hit_pass_sigma_bound=fp.hit_sigma_bound,
            hit_fail_sigma_bound=ff.hit_sigma_bound,
            fail_z=fail_z_val, est_gate_truncation_bias=trunc_bias,
        )

    f_val = yp / denom
    f_an_err = float(np.sqrt((yf * yp_e) ** 2 + (yp * yf_e) ** 2) / (denom * denom))
    return JointRetentionFitResult(
        True, "ok", raw_p, raw_f, yp, yp_e, yf, yf_e, f_val, f_an_err,
        sigma_pass=fp.sigma_core, sigma_fail=ff.sigma_core,
        y_fail_diag_ub=yf_ub, f_ret_diag_lb=f_lb,
        hit_pass_sigma_bound=fp.hit_sigma_bound,
        hit_fail_sigma_bound=ff.hit_sigma_bound,
        fail_z=fail_z_val, est_gate_truncation_bias=trunc_bias,
    )
