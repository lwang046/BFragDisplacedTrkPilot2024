"""Review-compliant Pilot Estimators (v6):
  - Measurement A: Candidate-level relative radial double ratio D(r)
  - Measurement B: Conditional host-jet constituent retention with nominal disjoint-track
    arbitration (`deduplicate_shared_tracks=True` default, closing Agent A Q2 / M5), symmetric
    Data/MC geometric pixel-window exclusion (closing Agent B Method #6), and category-free widths.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from src.fitting.mass_fitter import fit_joint_pass_fail_retention, fit_k0s_mass_spectrum
from src.preprocess.root_io import PilotSampleData
from src.preprocess.splot_reweight import build_coarse_sideband_parent_reweighter
from src.utils.config_loader import PilotGrid


@dataclass
class RadialBinRecord:
    bin_index: int
    r_min_cm: float
    r_max_cm: float
    valid: bool
    status: str
    raw_data: int
    raw_mc: int
    y_data: float
    y_data_analytic_err: float
    y_mc: float
    y_mc_analytic_err: float
    double_ratio: float
    double_ratio_analytic_err: float
    double_ratio_boot_err: float = np.nan
    valid_boot_fraction: float = np.nan


@dataclass
class RetentionBinRecord:
    axis_name: str
    bin_index: int
    low_edge: float
    high_edge: float
    valid: bool
    status: str
    raw_data_pass: int
    raw_data_fail: int
    raw_mc_pass: int
    raw_mc_fail: int
    y_data_pass: float
    y_data_fail: float
    f_data: float
    f_data_analytic_err: float
    y_mc_pass: float
    y_mc_fail: float
    f_mc: float
    f_mc_analytic_err: float
    ratio_data_mc: float
    ratio_analytic_err: float
    f_data_boot_err: float = np.nan
    f_mc_boot_err: float = np.nan
    ratio_boot_err: float = np.nan
    sigma_data_pass: float = np.nan
    sigma_data_fail: float = np.nan
    sigma_mc_pass: float = np.nan
    sigma_mc_fail: float = np.nan
    hit_data_fail_sigma_bound: bool = False
    hit_mc_fail_sigma_bound: bool = False
    est_gate_truncation_bias_f_data: float = np.nan
    est_gate_truncation_bias_f_mc: float = np.nan
    gate_bias_warning: bool = False
    f_data_diag_lb: float = np.nan
    f_mc_diag_lb: float = np.nan
    valid_boot_fraction: float = np.nan


def _daughter_dxy_sig(dxy: np.ndarray, dxy_err: np.ndarray) -> np.ndarray:
    valid_e = np.isfinite(dxy_err) & (dxy_err > 0.0) & np.isfinite(dxy)
    return np.where(valid_e, np.abs(dxy) / np.maximum(dxy_err, 1e-12), -1.0)


def select_control_k0s_candidates(
    sample: PilotSampleData,
    cand_event_weights: np.ndarray,
    cos_pointing_min: float = 0.998,
    chi2_max: float = 5.0,
    region: str = "in_jet",
    use_upart_bveto: bool = True,
    require_tight_muons: bool = True,
    deduplicate_shared_tracks: bool = True,
    min_lxy_sig: float = 5.0,
    min_both_dxy_sig: float = 2.0,
    min_any_dxy_sig: float = 0.0,
) -> tuple[np.ndarray, np.ndarray]:
    """Enforce ALL nominal control selections explicitly before any counting or fitting.

    Applies flight-distance significance (`v0_r2d_pv / v0_r2d_pv_err >= min_lxy_sig`) and daughter
    transverse IP significance cuts BEFORE deterministic ascending-`chi2/ndof` shared-track arbitration,
    preventing prompt PV combinatorics from swamping the mass spectrum or stealing genuine Ks daughters.
    """
    ev = sample.events
    c = sample.candidates
    n_c = len(c["event_idx"])
    if n_c == 0:
        return np.zeros(0, dtype=bool), np.zeros(0, dtype=np.float64)

    eidx = c["event_idx"]
    bveto_ev = ev["passUParTBVeto"] if use_upart_bveto else ev["passDeepJetBVeto"]
    met_ok = ev["passMetFilters"] & ev.get("metFiltersAllPresent", np.ones_like(ev["passMetFilters"], dtype=bool))
    mu_ok = ev["bothMuonsTight"] if require_tight_muons else np.ones_like(ev["passTightZWindow10"], dtype=bool)
    ev_ok = met_ok[eidx] & ev["passTightZWindow10"][eidx] & mu_ok[eidx] & bveto_ev[eidx]
    v0_ok = (c["v0_type"] == 1) & (c["v0_chi2ndof"] < chi2_max) & (c["v0_cosPointPV"] > cos_pointing_min)

    if min_lxy_sig > 0.0:
        r_err = c["v0_r2d_pv_err"]
        valid_r_err = np.isfinite(r_err) & (r_err > 0.0) & np.isfinite(c["v0_r2d_pv"])
        lxy_sig = np.where(valid_r_err, c["v0_r2d_pv"] / np.maximum(r_err, 1e-12), -1.0)
        lxy_ok = lxy_sig >= min_lxy_sig
    else:
        lxy_ok = np.ones(n_c, dtype=bool)

    if min_both_dxy_sig > 0.0 or min_any_dxy_sig > 0.0:
        s1 = _daughter_dxy_sig(c["d1_dxy"], c["d1_dxyErr"])
        s2 = _daughter_dxy_sig(c["d2_dxy"], c["d2_dxyErr"])
        ip_ok = np.ones(n_c, dtype=bool)
        if min_both_dxy_sig > 0.0:
            ip_ok = ip_ok & (s1 >= min_both_dxy_sig) & (s2 >= min_both_dxy_sig)
        if min_any_dxy_sig > 0.0:
            ip_ok = ip_ok & (np.maximum(s1, s2) >= min_any_dxy_sig)
    else:
        ip_ok = np.ones(n_c, dtype=bool)

    if region == "in_jet":
        reg_ok = c["v0_jetIdx"] >= 0
    elif region == "out_of_jet":
        reg_ok = c["v0_minDrJet20"] > 0.6
    else:
        reg_ok = np.ones(n_c, dtype=bool)

    mask = ev_ok & v0_ok & lxy_ok & ip_ok & reg_ok
    if deduplicate_shared_tracks and np.any(mask):
        sel_idx = np.flatnonzero(mask)
        order = sel_idx[np.argsort(c["v0_chi2ndof"][sel_idx], kind="mergesort")]
        used_tracks: set[tuple[int, int, int]] = set()
        keep_disjoint = np.zeros(n_c, dtype=bool)
        for ic in order:
            t1 = (int(eidx[ic]), int(c["d1_src"][ic]), int(c["d1_key"][ic]))
            t2 = (int(eidx[ic]), int(c["d2_src"][ic]), int(c["d2_key"][ic]))
            if (t1 in used_tracks) or (t2 in used_tracks):
                continue
            used_tracks.add(t1)
            used_tracks.add(t2)
            keep_disjoint[ic] = True
        mask = keep_disjoint

    return mask, cand_event_weights[mask]


def evaluate_measurement_a_radial(
    data_sample: PilotSampleData,
    mc_sample: PilotSampleData,
    mc_event_weights: np.ndarray,
    grid: PilotGrid,
    ref_bin_idx: int | None = None,
    fit_method: str = "nominal",
    cos_pointing_min: float = 0.998,
    reweight_parent_kinematics: bool = False,
    data_event_weights: np.ndarray | None = None,
    min_lxy_sig: float | None = None,
    min_both_dxy_sig: float | None = None,
) -> list[RadialBinRecord]:
    """Measurement A: Candidate-level relative radial double ratio D(r) (each physical Ks counted once)."""
    r_ref = grid.ref_r_bin if ref_bin_idx is None else ref_bin_idx
    lxy_cut = grid.min_lxy_sig if min_lxy_sig is None else float(min_lxy_sig)
    ip_cut = grid.min_daughter_dxy_sig_meas_a if min_both_dxy_sig is None else float(min_both_dxy_sig)
    w_d_ev = np.ones(len(data_sample.events["run"]), dtype=np.float64) if data_event_weights is None else np.asarray(data_event_weights, dtype=np.float64)
    d_cand_w_all = w_d_ev[data_sample.candidates["event_idx"]] if len(data_sample.candidates["event_idx"]) else np.zeros(0, dtype=np.float64)
    m_cand_w_all = mc_event_weights[mc_sample.candidates["event_idx"]] if len(mc_sample.candidates["event_idx"]) else np.zeros(0, dtype=np.float64)

    d_mask, d_w = select_control_k0s_candidates(
        data_sample, d_cand_w_all, cos_pointing_min=cos_pointing_min, region="in_jet",
        min_lxy_sig=lxy_cut, min_both_dxy_sig=ip_cut,
    )
    m_mask, m_w = select_control_k0s_candidates(
        mc_sample, m_cand_w_all, cos_pointing_min=cos_pointing_min, region="in_jet",
        min_lxy_sig=lxy_cut, min_both_dxy_sig=ip_cut,
    )

    dm = data_sample.candidates["v0_mass"][d_mask]
    dr = data_sample.candidates["v0_r2d_pv"][d_mask]
    dpt = data_sample.candidates["v0_pt"][d_mask]
    deta = np.abs(data_sample.candidates["v0_eta"][d_mask])

    mm = mc_sample.candidates["v0_mass"][m_mask]
    mr = mc_sample.candidates["v0_r2d_pv"][m_mask]
    mpt = mc_sample.candidates["v0_pt"][m_mask]
    meta = np.abs(mc_sample.candidates["v0_eta"][m_mask])

    if reweight_parent_kinematics and len(dm) > 0 and len(mm) > 0:
        rw = build_coarse_sideband_parent_reweighter(
            dm, dpt, deta, mm, mpt, meta, m_w, grid.parent_pt_edges, grid.parent_abseta_edges
        )
        m_w = m_w * rw.evaluate(mpt, meta)

    ir_d = PilotGrid.digitize_strict(dr, grid.r_pv_edges)
    ir_m = PilotGrid.digitize_strict(mr, grid.r_pv_edges)
    n_bins = len(grid.r_pv_edges) - 1

    deidx = data_sample.candidates["event_idx"][d_mask]
    meidx = mc_sample.candidates["event_idx"][m_mask]
    fits_d = []
    fits_m = []
    for b in range(n_bins):
        bd = ir_d == b
        bm = ir_m == b
        fits_d.append(fit_k0s_mass_spectrum(dm[bd], d_w[bd], model=fit_method, cluster_ids=deidx[bd]))
        fits_m.append(fit_k0s_mass_spectrum(mm[bm], m_w[bm], model=fit_method, cluster_ids=meidx[bm]))

    dw_rms = float(np.sqrt(np.mean(d_w * d_w))) if len(d_w) > 0 else 1.0
    mw_rms = float(np.sqrt(np.mean(m_w * m_w))) if len(m_w) > 0 else 1.0

    fd_ref = fits_d[r_ref]
    fm_ref = fits_m[r_ref]
    ref_ok = (
        fd_ref.converged and fm_ref.converged
        and fd_ref.raw_entries >= grid.min_raw_per_bin
        and fm_ref.raw_entries >= grid.min_raw_per_bin
        and (fd_ref.n_sig / max(dw_rms, 1e-15)) >= grid.min_fitted_sig
        and (fm_ref.n_sig / max(mw_rms, 1e-15)) >= grid.min_fitted_sig
    )

    records: list[RadialBinRecord] = []
    for b in range(n_bins):
        fd, fm = fits_d[b], fits_m[b]
        r_lo, r_hi = float(grid.r_pv_edges[b]), float(grid.r_pv_edges[b + 1])
        bin_ok = (
            ref_ok and fd.converged and fm.converged
            and fd.raw_entries >= grid.min_raw_per_bin
            and fm.raw_entries >= grid.min_raw_per_bin
            and (fd.n_sig / max(dw_rms, 1e-15)) >= grid.min_fitted_sig
            and (fm.n_sig / max(mw_rms, 1e-15)) >= grid.min_fitted_sig
        )
        if not bin_ok:
            reason = "insufficient_data_unrenormalizable_ref" if not ref_ok else f"insufficient_data(d:{fd.status},m:{fm.status})"
            records.append(RadialBinRecord(b, r_lo, r_hi, False, reason, fd.raw_entries, fm.raw_entries, fd.n_sig, fd.n_sig_err, fm.n_sig, fm.n_sig_err, np.nan, np.nan))
            continue

        if b == r_ref:
            records.append(RadialBinRecord(b, r_lo, r_hi, True, "reference_bin", fd.raw_entries, fm.raw_entries, fd.n_sig, fd.n_sig_err, fm.n_sig, fm.n_sig_err, 1.0, 0.0, 0.0, np.nan))
        else:
            d_val = (fd.n_sig / fd_ref.n_sig) / (fm.n_sig / fm_ref.n_sig)
            rel_v = (
                (fd.n_sig_err / fd.n_sig) ** 2
                + (fd_ref.n_sig_err / fd_ref.n_sig) ** 2
                + (fm.n_sig_err / fm.n_sig) ** 2
                + (fm_ref.n_sig_err / fm_ref.n_sig) ** 2
            )
            d_err = float(abs(d_val) * np.sqrt(rel_v))
            supported = (d_err / max(abs(d_val), 1e-9)) <= grid.max_rel_err
            records.append(RadialBinRecord(
                b, r_lo, r_hi, supported, "ok" if supported else "rel_err_exceeds_gate",
                fd.raw_entries, fm.raw_entries, fd.n_sig, fd.n_sig_err, fm.n_sig, fm.n_sig_err,
                d_val if supported else np.nan, d_err if supported else np.nan,
            ))
    return records


def build_daughter_probes(
    sample: PilotSampleData,
    event_weights: np.ndarray,
    require_partner_pass: bool = False,
    min_raw_pt_gev: float = 1.00,
    exclude_affected_2024_pixel: bool = False,
    cos_pointing_min: float = 0.998,
    deduplicate_shared_tracks: bool = True,
    probe_leg_mode: str = "both",
    min_lxy_sig: float = 5.0,
    min_partner_dxy_sig: float = 2.0,
) -> dict[str, np.ndarray]:
    """Construct Measurement-B loose daughter probes (disjoint physical tracks by default!).

    Applies vertex `Lxy/sigma >= min_lxy_sig` and requires ONLY the *partner* leg to satisfy
    `|dxy_partner|/dxyErr_partner >= min_partner_dxy_sig` so prompt PV combinatorics are suppressed
    by >97% WITHOUT directly cutting on or sculpting the probe leg's own `|dxy|`!
    When `exclude_affected_2024_pixel=True`, applies the exact same geometric BPix + FPix `(eta, phi)`
    veto symmetrically to BOTH Data and MC so Data/MC ratios compare identical fiducial acceptance!
    """
    c_w_all = event_weights[sample.candidates["event_idx"]] if len(sample.candidates["event_idx"]) else np.zeros(0, dtype=np.float64)
    mask, cw = select_control_k0s_candidates(
        sample, c_w_all, cos_pointing_min=cos_pointing_min, region="in_jet",
        deduplicate_shared_tracks=deduplicate_shared_tracks,
        min_lxy_sig=min_lxy_sig,
        min_both_dxy_sig=0.0,
        min_any_dxy_sig=min_partner_dxy_sig,
    )
    c = {k: v[mask] for k, v in sample.candidates.items()}

    elig1 = (c["d1_pt_raw"] > min_raw_pt_gev) & (np.abs(c["d1_eta"]) < 2.40)
    elig2 = (c["d2_pt_raw"] > min_raw_pt_gev) & (np.abs(c["d2_eta"]) < 2.40)
    if min_partner_dxy_sig > 0.0:
        elig1 = elig1 & (_daughter_dxy_sig(c["d2_dxy"], c["d2_dxyErr"]) >= min_partner_dxy_sig)
        elig2 = elig2 & (_daughter_dxy_sig(c["d1_dxy"], c["d1_dxyErr"]) >= min_partner_dxy_sig)
    if probe_leg_mode == "pos_only":
        elig2 = np.zeros_like(elig2, dtype=bool)
    elif probe_leg_mode == "neg_only":
        elig1 = np.zeros_like(elig1, dtype=bool)

    if require_partner_pass:
        elig1 = elig1 & c["d2_passSameJetRaw1p0"].astype(bool)
        elig2 = elig2 & c["d1_passSameJetRaw1p0"].astype(bool)
    if exclude_affected_2024_pixel:
        elig1 = elig1 & (~c["d1_inBPixWin24"].astype(bool)) & (~c["d1_inFPixWin24"].astype(bool))
        elig2 = elig2 & (~c["d2_inBPixWin24"].astype(bool)) & (~c["d2_inFPixWin24"].astype(bool))

    pt_trk1 = c["d1_pt_trk"] if "d1_pt_trk" in c else c["d1_pt_raw"]
    pt_trk2 = c["d2_pt_trk"] if "d2_pt_trk" in c else c["d2_pt_raw"]

    return {
        "event_idx": np.concatenate([c["event_idx"][elig1], c["event_idx"][elig2]]).astype(np.int64, copy=False),
        "src": np.concatenate([c["d1_src"][elig1], c["d2_src"][elig2]]).astype(np.int32, copy=False),
        "key": np.concatenate([c["d1_key"][elig1], c["d2_key"][elig2]]).astype(np.int32, copy=False),
        "mass": np.concatenate([c["v0_mass"][elig1], c["v0_mass"][elig2]]).astype(np.float64, copy=False),
        "weight": np.concatenate([cw[elig1], cw[elig2]]).astype(np.float64, copy=False),
        "r2d_pv": np.concatenate([c["v0_r2d_pv"][elig1], c["v0_r2d_pv"][elig2]]).astype(np.float64, copy=False),
        "pt_raw": np.concatenate([c["d1_pt_raw"][elig1], c["d2_pt_raw"][elig2]]).astype(np.float64, copy=False),
        "pt_trk": np.concatenate([pt_trk1[elig1], pt_trk2[elig2]]).astype(np.float64, copy=False),
        "pt_refit": np.concatenate([c["d1_pt_refit"][elig1], c["d2_pt_refit"][elig2]]).astype(np.float64, copy=False),
        "abseta": np.abs(np.concatenate([c["d1_eta"][elig1], c["d2_eta"][elig2]])).astype(np.float64, copy=False),
        "abs_dxy": np.abs(np.concatenate([c["d1_dxy"][elig1], c["d2_dxy"][elig2]])).astype(np.float64, copy=False),
        "dr_partner": np.concatenate([c["d1_drPartner"][elig1], c["d2_drPartner"][elig2]]).astype(np.float64, copy=False),
        "dr_third": np.concatenate([c["d1_drThirdJetChg"][elig1], c["d2_drThirdJetChg"][elig2]]).astype(np.float64, copy=False),
        "third_status": np.concatenate([c["d1_thirdStatus"][elig1], c["d2_thirdStatus"][elig2]]).astype(np.int32, copy=False),
        "puppi_w": np.concatenate([c["d1_puppiW"][elig1], c["d2_puppiW"][elig2]]).astype(np.float64, copy=False),
        "is_pf": np.concatenate([c["d1_isPFCand"][elig1], c["d2_isPFCand"][elig2]]).astype(bool, copy=False),
        "is_same_jet": np.concatenate([c["d1_isSameHostJet"][elig1], c["d2_isSameHostJet"][elig2]]).astype(bool, copy=False),
        "passed": np.concatenate([c["d1_passSameJetRaw1p0"][elig1], c["d2_passSameJetRaw1p0"][elig2]]).astype(bool, copy=False),
        "passed_raw0p5": np.concatenate([c["d1_passSameJetRaw0p5"][elig1], c["d2_passSameJetRaw0p5"][elig2]]).astype(bool, copy=False),
    }


def audit_probe_momentum_migrations(
    sample: PilotSampleData,
    event_weights: np.ndarray,
    threshold_gev: float = 1.00,
    min_net_signal_for_fractions: float = 25.0,
) -> dict[str, float]:
    """Audit probe momentum migrations & pre-arbitration track multiplicity safely."""
    probes_raw_all = build_daughter_probes(sample, event_weights, min_raw_pt_gev=0.50, deduplicate_shared_tracks=False)
    probes_0p5 = build_daughter_probes(sample, event_weights, min_raw_pt_gev=0.50, deduplicate_shared_tracks=True)
    m = probes_0p5["mass"]
    w = probes_0p5["weight"]
    dm = np.abs(m - 0.497611)
    in_peak = dm < 0.012
    in_sb = (dm >= 0.018) & (dm < 0.042)
    sb_w = np.where(in_peak, w, np.where(in_sb, -0.5 * w, 0.0))

    pass_raw = probes_0p5["pt_raw"] > threshold_gev
    pass_trk = probes_0p5["pt_trk"] > threshold_gev
    pass_ref = probes_0p5["pt_refit"] > threshold_gev
    pass_samejet_pf = probes_0p5["passed"]
    pass_puppi = (probes_0p5["pt_raw"] * probes_0p5["puppi_w"]) > threshold_gev

    denom_raw = float(np.sum(sb_w[pass_raw]))
    denom_samejet_pf = float(np.sum(sb_w[pass_samejet_pf]))
    raw_peak_gt1 = float(np.sum(w[pass_raw & in_peak]))
    raw_sb_half_gt1 = float(np.sum(0.5 * w[pass_raw & in_sb]))
    w_rms_raw = float(np.sqrt(np.mean(w[pass_raw] ** 2))) if np.any(pass_raw) else 1.0
    w_rms_pf = float(np.sqrt(np.mean(w[pass_samejet_pf] ** 2))) if np.any(pass_samejet_pf) else 1.0
    eff_sig_raw = denom_raw / max(w_rms_raw, 1e-15)

    def safe_frac(num_mask: np.ndarray, den: float, w_scale: float) -> float:
        if (den / max(w_scale, 1e-15)) < min_net_signal_for_fractions or den <= 0.0:
            return np.nan
        return max(0.0, float(np.sum(sb_w[num_mask])) / den)

    raw_all_gt1 = probes_raw_all["pt_raw"] > threshold_gev
    n_pre_dedup_raw1 = int(np.sum(raw_all_gt1))
    if n_pre_dedup_raw1 > 0:
        trk_keys = np.empty(n_pre_dedup_raw1, dtype=[("e", "<i8"), ("s", "<i4"), ("k", "<i4")])
        trk_keys["e"] = probes_raw_all["event_idx"][raw_all_gt1]
        trk_keys["s"] = probes_raw_all["src"][raw_all_gt1]
        trk_keys["k"] = probes_raw_all["key"][raw_all_gt1]
        n_distinct_raw1 = int(len(np.unique(trk_keys)))
        rep_frac_pre = (n_pre_dedup_raw1 - n_distinct_raw1) / n_pre_dedup_raw1
    else:
        n_distinct_raw1 = 0
        rep_frac_pre = np.nan

    return {
        "signal_daughters_raw_gt_1p0": denom_raw,
        "effective_signal_daughters_raw_gt_1p0": eff_sig_raw,
        "raw_peak_daughters_gt_1p0": raw_peak_gt1,
        "raw_sideband_weighted_daughters_gt_1p0": raw_sb_half_gt1,
        "low_stats_fractions_masked": 1.0 if eff_sig_raw < min_net_signal_for_fractions else 0.0,
        "frac_raw_gt1_but_trk_le1": safe_frac(pass_raw & (~pass_trk), denom_raw, w_rms_raw),
        "frac_raw_le1_but_trk_gt1": safe_frac((~pass_raw) & pass_trk, denom_raw, w_rms_raw),
        "frac_raw_gt1_but_refit_le1": safe_frac(pass_raw & (~pass_ref), denom_raw, w_rms_raw),
        "frac_raw_le1_but_refit_gt1": safe_frac((~pass_raw) & pass_ref, denom_raw, w_rms_raw),
        "frac_raw_gt1_lost_or_nonmember": safe_frac(pass_raw & (~pass_samejet_pf), denom_raw, w_rms_raw),
        "frac_passing_samejet_pf_with_puppi_pt_le1": safe_frac(pass_samejet_pf & (~pass_puppi), denom_samejet_pf, w_rms_pf),
        "frac_missing_third_track_among_raw_gt1": safe_frac(pass_raw & (probes_0p5["third_status"] == 0), denom_raw, w_rms_raw),
        "frac_third_track_gt_0p4_among_raw_gt1": safe_frac(
            pass_raw & (probes_0p5["third_status"] == 1) & (probes_0p5["dr_third"] >= 0.40), denom_raw, w_rms_raw
        ),
        "pre_arbitration_probe_entries_raw_gt1": float(n_pre_dedup_raw1),
        "distinct_physical_tracks_raw_gt1": float(n_distinct_raw1),
        "nominal_arbitrated_probe_entries_raw_gt1": float(int(np.sum(pass_raw))),
        "pre_arbitration_repeated_track_fraction": float(rep_frac_pre),
    }


def evaluate_measurement_b_1d(
    probes_data: dict[str, np.ndarray],
    probes_mc: dict[str, np.ndarray],
    axis_name: str,
    edges: np.ndarray,
    grid: PilotGrid,
    fit_method: str = "joint_fit",
    allow_independent_sigma: bool = True,
) -> list[RetentionBinRecord]:
    """Evaluate Measurement B conditional host-jet retention along a 1D axis."""
    val_d = probes_data[axis_name]
    val_m = probes_mc[axis_name]
    valid_coord_d = (probes_data["third_status"] == 1) if axis_name == "dr_third" else np.ones(len(val_d), dtype=bool)
    valid_coord_m = (probes_mc["third_status"] == 1) if axis_name == "dr_third" else np.ones(len(val_m), dtype=bool)

    ib_d = np.where(valid_coord_d, PilotGrid.digitize_strict(val_d, edges), -1) if len(val_d) else np.zeros(0, dtype=np.int64)
    ib_m = np.where(valid_coord_m, PilotGrid.digitize_strict(val_m, edges), -1) if len(val_m) else np.zeros(0, dtype=np.int64)

    passed_d = probes_data["passed"].astype(bool, copy=False)
    passed_m = probes_mc["passed"].astype(bool, copy=False)

    records: list[RetentionBinRecord] = []
    for b in range(len(edges) - 1):
        lo, hi = float(edges[b]), float(edges[b + 1])
        cd = ib_d == b
        cm = ib_m == b
        dp_m = cd & passed_d
        df_m = cd & (~passed_d)
        mp_m = cm & passed_m
        mf_m = cm & (~passed_m)

        res_d = fit_joint_pass_fail_retention(
            probes_data["mass"][dp_m], probes_data["weight"][dp_m],
            probes_data["mass"][df_m], probes_data["weight"][df_m],
            method=fit_method, allow_independent_sigma=allow_independent_sigma,
            min_raw_total=grid.min_raw_per_bin, min_raw_fail=grid.min_fail_raw, min_sig_total=grid.min_fitted_sig,
            cluster_ids_pass=probes_data["event_idx"][dp_m],
            cluster_ids_fail=probes_data["event_idx"][df_m],
        )
        res_m = fit_joint_pass_fail_retention(
            probes_mc["mass"][mp_m], probes_mc["weight"][mp_m],
            probes_mc["mass"][mf_m], probes_mc["weight"][mf_m],
            method=fit_method, allow_independent_sigma=allow_independent_sigma,
            min_raw_total=grid.min_raw_per_bin, min_raw_fail=grid.min_fail_raw, min_sig_total=grid.min_fitted_sig,
            cluster_ids_pass=probes_mc["event_idx"][mp_m],
            cluster_ids_fail=probes_mc["event_idx"][mf_m],
        )

        both_ok = res_d.valid and res_m.valid and res_m.f_ret > 1e-4
        ratio = (res_d.f_ret / res_m.f_ret) if both_ok else np.nan
        ratio_an_err = (
            float(ratio * np.hypot(res_d.f_ret_analytic_err / max(res_d.f_ret, 1e-6), res_m.f_ret_analytic_err / max(res_m.f_ret, 1e-6)))
            if both_ok else np.nan
        )
        bias_warn = bool(
            (np.isfinite(res_d.est_gate_truncation_bias) and abs(res_d.est_gate_truncation_bias) > 0.015)
            or (np.isfinite(res_m.est_gate_truncation_bias) and abs(res_m.est_gate_truncation_bias) > 0.015)
        )
        status = "ok" if both_ok else f"insufficient_data(d:{res_d.status}|m:{res_m.status})"
        records.append(RetentionBinRecord(
            axis_name=axis_name, bin_index=b, low_edge=lo, high_edge=hi,
            valid=both_ok, status=status,
            raw_data_pass=res_d.raw_pass, raw_data_fail=res_d.raw_fail,
            raw_mc_pass=res_m.raw_pass, raw_mc_fail=res_m.raw_fail,
            y_data_pass=res_d.y_pass, y_data_fail=res_d.y_fail,
            f_data=res_d.f_ret if res_d.valid else np.nan,
            f_data_analytic_err=res_d.f_ret_analytic_err if res_d.valid else np.nan,
            y_mc_pass=res_m.y_pass, y_mc_fail=res_m.y_fail,
            f_mc=res_m.f_ret if res_m.valid else np.nan,
            f_mc_analytic_err=res_m.f_ret_analytic_err if res_m.valid else np.nan,
            ratio_data_mc=ratio,
            ratio_analytic_err=ratio_an_err,
            sigma_data_pass=res_d.sigma_pass,
            sigma_data_fail=res_d.sigma_fail,
            sigma_mc_pass=res_m.sigma_pass,
            sigma_mc_fail=res_m.sigma_fail,
            hit_data_fail_sigma_bound=bool(res_d.hit_fail_sigma_bound),
            hit_mc_fail_sigma_bound=bool(res_m.hit_fail_sigma_bound),
            est_gate_truncation_bias_f_data=res_d.est_gate_truncation_bias,
            est_gate_truncation_bias_f_mc=res_m.est_gate_truncation_bias,
            gate_bias_warning=bias_warn,
            f_data_diag_lb=res_d.f_ret_diag_lb,
            f_mc_diag_lb=res_m.f_ret_diag_lb,
        ))
    return records
