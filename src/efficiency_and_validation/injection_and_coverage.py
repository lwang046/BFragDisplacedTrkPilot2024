"""Replica-exact MC injection suite & strict zero-support-safe signal coverage (v7).

Fixes from independent v4/v5/v6 audits:
  1. Zero valid control bins NEVER fall back to `supported_pt_max = 10.0` / `19,610` tracks!
  2. Supports BOTH direct track-by-track CSV evaluation (`--target-tracks-csv` or committed fixture) AND
     the SHA256-verified embedded summary `configs/target_tracks_verified_summary.json` so fresh checkouts
     and extracted review bundles never depend on host-local external paths (AWS Quick Q4-F1).
  3. Reports paired effect, two-sample target compatibility z-score, and two-sample unity-exclusion z-score
     separately without labeling >2 SD target pulls as "conclusive_two_sample_recovery" (GPT v6 Method #7).
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
import json
from pathlib import Path
from typing import Any

import numpy as np

from src.fitting.mass_fitter import fit_joint_pass_fail_retention, fit_k0s_mass_spectrum
from src.preprocess.dedup_and_weights import in_2024_affected_pixel_windows
from src.preprocess.root_io import PilotSampleData, filter_pilot_sample_by_events
from src.unfolding.pilot_estimators import build_daughter_probes, select_control_k0s_candidates
from src.utils.config_loader import PilotGrid

from .event_bootstrap import EventClusterIndexer


def _clone_sample(sample: PilotSampleData) -> PilotSampleData:
    return PilotSampleData(
        is_mc=sample.is_mc,
        n_processed_raw=sample.n_processed_raw,
        gen_sumw=sample.gen_sumw,
        gen_sumw2=sample.gen_sumw2,
        fast_filter_audit_all=sample.fast_filter_audit_all,
        fast_filter_audit_passed=sample.fast_filter_audit_passed,
        file_size_bytes=sample.file_size_bytes,
        events={k: v.copy() for k, v in sample.events.items()},
        candidates={k: v.copy() for k, v in sample.candidates.items()},
        pf_identity_audit=dict(sample.pf_identity_audit),
        event_audit=dict(sample.event_audit),
        vtx_pair_audit=dict(sample.vtx_pair_audit),
        visited_lumis=sample.visited_lumis.copy(),
    )


def _eval_inclusive_observables(sample: PilotSampleData, ev_w: np.ndarray, dr_cut: float = 0.15) -> dict[str, float]:
    """Evaluate single-sample inclusive f_b, high-r/ref yield ratio, and close/isolated yield ratio."""
    probes = build_daughter_probes(sample, ev_w, require_partner_pass=False, deduplicate_shared_tracks=True)
    mp = probes["mass"][probes["passed"]]
    wp = probes["weight"][probes["passed"]]
    cp = probes["event_idx"][probes["passed"]]
    mf = probes["mass"][~probes["passed"]]
    wf = probes["weight"][~probes["passed"]]
    cf = probes["event_idx"][~probes["passed"]]
    res_b = fit_joint_pass_fail_retention(
        mp, wp, mf, wf, min_raw_total=25, min_raw_fail=5, min_sig_total=15.0,
        cluster_ids_pass=cp, cluster_ids_fail=cf,
    )
    f_b = res_b.f_ret if res_b.valid else np.nan

    cw = ev_w[sample.candidates["event_idx"]] if len(sample.candidates["event_idx"]) else np.zeros(0, dtype=np.float64)
    cmask, c_wt = select_control_k0s_candidates(sample, cw, region="in_jet")
    m_v0 = sample.candidates["v0_mass"][cmask]
    r_v0 = sample.candidates["v0_r2d_pv"][cmask]
    dr_p = sample.candidates["d1_drPartner"][cmask]

    in_ref = (r_v0 >= 0.40) & (r_v0 < 2.90)
    in_hir = (r_v0 >= 2.90) & (r_v0 < 30.0)
    f_ref = fit_k0s_mass_spectrum(m_v0[in_ref], c_wt[in_ref])
    f_hir = fit_k0s_mass_spectrum(m_v0[in_hir], c_wt[in_hir])
    r_hir_over_ref = (f_hir.n_sig / f_ref.n_sig) if (f_ref.converged and f_hir.converged and f_ref.n_sig > 0) else np.nan

    f_clo = fit_k0s_mass_spectrum(m_v0[dr_p < dr_cut], c_wt[dr_p < dr_cut])
    f_iso = fit_k0s_mass_spectrum(m_v0[dr_p >= dr_cut], c_wt[dr_p >= dr_cut])
    r_close_over_iso = (f_clo.n_sig / f_iso.n_sig) if (f_clo.converged and f_iso.converged and f_iso.n_sig > 0) else np.nan

    return {
        "f_b": float(f_b),
        "hir_over_ref": float(r_hir_over_ref),
        "close_over_iso": float(r_close_over_iso),
    }


def _apply_physical_track_retention_drop(
    sample: PilotSampleData,
    rng: np.random.Generator,
    drop_prob: float,
) -> PilotSampleData:
    """Thin jet-linked PF tracks by physical identity `(event_idx, src, key)` across ALL occurrences."""
    out = _clone_sample(sample)
    c = out.candidates
    n_c = len(c["event_idx"])
    if n_c == 0:
        return out

    k1 = np.empty(n_c, dtype=[("e", "<i8"), ("s", "<i4"), ("k", "<i4")])
    k1["e"], k1["s"], k1["k"] = c["event_idx"], c["d1_src"], c["d1_key"]
    k2 = np.empty(n_c, dtype=[("e", "<i8"), ("s", "<i4"), ("k", "<i4")])
    k2["e"], k2["s"], k2["k"] = c["event_idx"], c["d2_src"], c["d2_key"]

    elig_keys = np.unique(np.concatenate([k1[c["d1_candJetIdx"] >= 0], k2[c["d2_candJetIdx"] >= 0]]))
    if len(elig_keys) == 0:
        return out
    dropped_keys = elig_keys[rng.random(len(elig_keys)) < drop_prob]
    if len(dropped_keys) == 0:
        return out

    drop1 = np.isin(k1, dropped_keys)
    drop2 = np.isin(k2, dropped_keys)

    c["d1_candJetIdx"][drop1] = -1
    c["d1_isSameHostJet"][drop1] = False
    c["d1_passSameJetRaw1p0"][drop1] = False
    c["d1_passSameJetRaw0p5"][drop1] = False

    c["d2_candJetIdx"][drop2] = -1
    c["d2_isSameHostJet"][drop2] = False
    c["d2_passSameJetRaw1p0"][drop2] = False
    c["d2_passSameJetRaw0p5"][drop2] = False
    return out


def _eval_realized_core_observables(sample: PilotSampleData, ev_w: np.ndarray, dr_cut: float = 0.15) -> dict[str, float]:
    """Direct core-window (`|m - m_Ks| < 15 MeV`) weighted ratios measuring realized Bernoulli thinning."""
    probes = build_daughter_probes(sample, ev_w, require_partner_pass=False, deduplicate_shared_tracks=True)
    in_c_p = np.abs(probes["mass"] - 0.497611) < 0.015
    wp_c = float(np.sum(probes["weight"][in_c_p & probes["passed"]]))
    wt_c = float(np.sum(probes["weight"][in_c_p]))
    f_b_core = (wp_c / wt_c) if wt_c > 0 else np.nan

    cw = ev_w[sample.candidates["event_idx"]] if len(sample.candidates["event_idx"]) else np.zeros(0, dtype=np.float64)
    cmask, c_wt = select_control_k0s_candidates(sample, cw, region="in_jet")
    m_v0 = sample.candidates["v0_mass"][cmask]
    r_v0 = sample.candidates["v0_r2d_pv"][cmask]
    dr_p = sample.candidates["d1_drPartner"][cmask]
    in_c_v = np.abs(m_v0 - 0.497611) < 0.015

    w_ref = float(np.sum(c_wt[in_c_v & (r_v0 >= 0.40) & (r_v0 < 2.90)]))
    w_hir = float(np.sum(c_wt[in_c_v & (r_v0 >= 2.90) & (r_v0 < 30.0)]))
    hir_core = (w_hir / w_ref) if w_ref > 0 else np.nan

    w_clo = float(np.sum(c_wt[in_c_v & (dr_p < dr_cut)]))
    w_iso = float(np.sum(c_wt[in_c_v & (dr_p >= dr_cut)]))
    cp_core = (w_clo / w_iso) if w_iso > 0 else np.nan
    return {"f_b": f_b_core, "hir_over_ref": hir_core, "close_over_iso": cp_core}


@dataclass
class InjectionCheckResult:
    test_name: str
    injected_stage: str
    primary_observable: str
    expected_target_ratio: float
    realized_core_thinning_ratio: float
    paired_target_ratio: float
    paired_target_boot_err: float
    paired_target_pull_sd: float
    paired_realized_pull_sd: float
    unpaired_b_ratio: float
    unpaired_b_boot_err: float
    unpaired_a_high_r: float
    unpaired_a_high_r_boot_err: float
    unpaired_close_pair: float
    unpaired_close_pair_boot_err: float
    unpaired_target_pull_sd: float
    unpaired_unity_pull_sd: float
    paired_recovery_ok: bool
    unpaired_power_status: str
    interpretation_note: str


def run_heldout_mc_injection_suite(
    mc_sample: PilotSampleData,
    mc_event_weights: np.ndarray,
    grid: PilotGrid,
    retention_drop: float = 0.06,
    vertex_drop_high_r: float = 0.14,
    close_pair_joint_drop: float = 0.15,
    n_bootstrap: int = 80,
    seed: int = 20241128,
) -> list[InjectionCheckResult]:
    """Run 3 stage-specific MC injection checks safely (including on sparse/empty samples)."""
    _ = grid
    n_ev = len(mc_sample.events["run"])
    n_cand = len(mc_sample.candidates["event_idx"])
    spec_defs = [
        ("1_host_jet_retention_drop", f"Physical-track PF link thinning: drop {100.0 * retention_drop:.1f}%", "f_b", 1.0 - retention_drop),
        ("2_vertex_only_radial_drop", f"Post-reco candidate thinning: drop {100.0 * vertex_drop_high_r:.1f}% at r_PV >= 2.90 cm (beyond BPIX L1)", "hir_over_ref", 1.0 - vertex_drop_high_r),
        ("3_correlated_close_pair_drop", f"Post-reco close-pair thinning: drop {100.0 * close_pair_joint_drop:.1f}% at dR(pi+,pi-) < 0.15", "close_over_iso", 1.0 - close_pair_joint_drop),
    ]
    if n_ev < 20 or n_cand < 20 or n_bootstrap <= 0:
        return [
            InjectionCheckResult(
                test_name=tn, injected_stage=st, primary_observable=po, expected_target_ratio=ex,
                realized_core_thinning_ratio=np.nan,
                paired_target_ratio=np.nan, paired_target_boot_err=np.nan,
                paired_target_pull_sd=np.nan, paired_realized_pull_sd=np.nan,
                unpaired_b_ratio=np.nan, unpaired_b_boot_err=np.nan,
                unpaired_a_high_r=np.nan, unpaired_a_high_r_boot_err=np.nan,
                unpaired_close_pair=np.nan, unpaired_close_pair_boot_err=np.nan,
                unpaired_target_pull_sd=np.nan, unpaired_unity_pull_sd=np.nan,
                paired_recovery_ok=False, unpaired_power_status="insufficient_data",
                interpretation_note="Insufficient MC events/candidates to run held-out injection check.",
            )
            for tn, st, po, ex in spec_defs
        ]

    rng = np.random.default_rng(seed)
    perm = rng.permutation(n_ev)
    is_heldout = np.zeros(n_ev, dtype=bool)
    is_heldout[perm[: n_ev // 2]] = True

    heldout_nom = filter_pilot_sample_by_events(mc_sample, is_heldout)
    w_heldout = mc_event_weights[is_heldout]
    ref_mc = filter_pilot_sample_by_events(mc_sample, ~is_heldout)
    w_ref = mc_event_weights[~is_heldout]

    s_ret = _apply_physical_track_retention_drop(heldout_nom, rng, retention_drop)

    n_ch = len(heldout_nom.candidates["event_idx"])
    s_vtx = _clone_sample(heldout_nom)
    keep_vtx = ~((s_vtx.candidates["v0_r2d_pv"] >= 2.90) & (rng.random(n_ch) < vertex_drop_high_r))
    s_vtx.candidates = {k: v[keep_vtx] for k, v in s_vtx.candidates.items()}

    s_cp = _clone_sample(heldout_nom)
    keep_cp = ~((s_cp.candidates["d1_drPartner"] < 0.15) & (rng.random(n_ch) < close_pair_joint_drop))
    s_cp.candidates = {k: v[keep_cp] for k, v in s_cp.candidates.items()}

    idx_nom = EventClusterIndexer(heldout_nom, w_heldout)
    idx_ref = EventClusterIndexer(ref_mc, w_ref)
    obs_nom0 = _eval_inclusive_observables(heldout_nom, w_heldout)
    core_nom0 = _eval_realized_core_observables(heldout_nom, w_heldout)
    obs_ref0 = _eval_inclusive_observables(ref_mc, w_ref)
    min_req = max(10, int(np.ceil(0.80 * n_bootstrap)))

    results: list[InjectionCheckResult] = []
    for isc, ((tname, stage_desc, key_target, exp_val), s_inj) in enumerate(zip(spec_defs, [s_ret, s_vtx, s_cp])):
        idx_inj = EventClusterIndexer(s_inj, w_heldout)
        obs_inj0 = _eval_inclusive_observables(s_inj, w_heldout)
        core_inj0 = _eval_realized_core_observables(s_inj, w_heldout)
        realized_c = (
            float(core_inj0[key_target] / core_nom0[key_target])
            if (np.isfinite(core_nom0[key_target]) and core_nom0[key_target] > 0)
            else np.nan
        )

        paired_c = (obs_inj0[key_target] / obs_nom0[key_target]) if (np.isfinite(obs_nom0[key_target]) and obs_nom0[key_target] > 0) else np.nan
        unp_b_c = (obs_inj0["f_b"] / obs_ref0["f_b"]) if (np.isfinite(obs_ref0["f_b"]) and obs_ref0["f_b"] > 0) else np.nan
        unp_a_c = (obs_inj0["hir_over_ref"] / obs_ref0["hir_over_ref"]) if (np.isfinite(obs_ref0["hir_over_ref"]) and obs_ref0["hir_over_ref"] > 0) else np.nan
        unp_cp_c = (obs_inj0["close_over_iso"] / obs_ref0["close_over_iso"]) if (np.isfinite(obs_ref0["close_over_iso"]) and obs_ref0["close_over_iso"] > 0) else np.nan

        rep_paired = np.full(n_bootstrap, np.nan)
        rep_unp_b = np.full(n_bootstrap, np.nan)
        rep_unp_a = np.full(n_bootstrap, np.nan)
        rep_unp_cp = np.full(n_bootstrap, np.nan)

        rng_sc = np.random.default_rng(seed + 100 * (isc + 1))
        for irep in range(n_bootstrap):
            drawn_h = rng_sc.integers(0, idx_nom.n_events, size=idx_nom.n_events, endpoint=False)
            drawn_r = rng_sc.integers(0, idx_ref.n_events, size=idx_ref.n_events, endpoint=False)

            sn_r, wn_r = idx_nom.resample_with_indices(drawn_h)
            si_r, wi_r = idx_inj.resample_with_indices(drawn_h)
            sr_r, wr_r = idx_ref.resample_with_indices(drawn_r)

            on = _eval_inclusive_observables(sn_r, wn_r)
            oi = _eval_inclusive_observables(si_r, wi_r)
            orf = _eval_inclusive_observables(sr_r, wr_r)

            if np.isfinite(oi[key_target]) and np.isfinite(on[key_target]) and on[key_target] > 0:
                rep_paired[irep] = oi[key_target] / on[key_target]
            if np.isfinite(oi["f_b"]) and np.isfinite(orf["f_b"]) and orf["f_b"] > 0:
                rep_unp_b[irep] = oi["f_b"] / orf["f_b"]
            if np.isfinite(oi["hir_over_ref"]) and np.isfinite(orf["hir_over_ref"]) and orf["hir_over_ref"] > 0:
                rep_unp_a[irep] = oi["hir_over_ref"] / orf["hir_over_ref"]
            if np.isfinite(oi["close_over_iso"]) and np.isfinite(orf["close_over_iso"]) and orf["close_over_iso"] > 0:
                rep_unp_cp[irep] = oi["close_over_iso"] / orf["close_over_iso"]

        def boot_sd(arr: np.ndarray) -> float:
            v = arr[np.isfinite(arr)]
            return float(np.std(v, ddof=1)) if len(v) >= min_req else np.nan

        p_err = boot_sd(rep_paired)
        ub_err = boot_sd(rep_unp_b)
        ua_err = boot_sd(rep_unp_a)
        ucp_err = boot_sd(rep_unp_cp)

        paired_pull = (
            float((paired_c - exp_val) / max(p_err, 1e-4))
            if (np.isfinite(paired_c) and np.isfinite(p_err))
            else np.nan
        )
        paired_realized_pull = (
            float((paired_c - realized_c) / max(p_err, 1e-4))
            if (np.isfinite(paired_c) and np.isfinite(realized_c) and np.isfinite(p_err))
            else np.nan
        )
        paired_ok = bool(
            np.isfinite(paired_pull)
            and np.isfinite(paired_realized_pull)
            and abs(paired_realized_pull) <= 2.0
            and abs(paired_pull) <= 3.0
        )
        unp_map = {
            "f_b": (unp_b_c, ub_err),
            "hir_over_ref": (unp_a_c, ua_err),
            "close_over_iso": (unp_cp_c, ucp_err),
        }
        unp_val, unp_err = unp_map[key_target]
        if not (np.isfinite(unp_val) and np.isfinite(unp_err) and unp_err > 0.0):
            unp_t_pull = np.nan
            unp_u_pull = np.nan
            unp_status = "unresolved_bootstrap"
        else:
            unp_t_pull = float((unp_val - exp_val) / unp_err)
            unp_u_pull = float((unp_val - 1.0) / unp_err)
            abs_t = abs(unp_t_pull)
            abs_u = abs(unp_u_pull)
            if abs_t <= 2.0 and abs_u >= 2.0:
                unp_status = "two_sample_compatible_le2sd_and_excludes_unity_ge2sd"
            elif abs_t <= 3.0 and abs_u >= 2.0:
                unp_status = "excludes_unity_ge2sd_with_moderate_target_pull_2_to_3sd"
            elif abs_t <= 2.0 and abs_u < 2.0:
                unp_status = "compatible_with_both_target_and_unity_underpowered"
            else:
                unp_status = "tension_with_target_gt2sd"

        dyn_note = (
            f"paired_ok={paired_ok} ({paired_c:.4f}+-{p_err:.4f} vs prior {exp_val:.3f} [{paired_pull:+.2f} SD], "
            f"realized_core={realized_c:.4f} [{paired_realized_pull:+.2f} SD]); "
            f"two_sample={unp_status} (target_pull={unp_t_pull:+.2f} SD, unity_pull={unp_u_pull:+.2f} SD); "
            "post-reco thinning tests estimator algebra only."
            if np.isfinite(paired_c) and np.isfinite(p_err)
            else f"paired_ok=False; two_sample={unp_status} (insufficient support)."
        )

        results.append(InjectionCheckResult(
            test_name=tname,
            injected_stage=stage_desc,
            primary_observable=key_target,
            expected_target_ratio=exp_val,
            realized_core_thinning_ratio=realized_c,
            paired_target_ratio=paired_c,
            paired_target_boot_err=p_err,
            paired_target_pull_sd=paired_pull,
            paired_realized_pull_sd=paired_realized_pull,
            unpaired_b_ratio=unp_b_c,
            unpaired_b_boot_err=ub_err,
            unpaired_a_high_r=unp_a_c,
            unpaired_a_high_r_boot_err=ua_err,
            unpaired_close_pair=unp_cp_c,
            unpaired_close_pair_boot_err=ucp_err,
            unpaired_target_pull_sd=unp_t_pull,
            unpaired_unity_pull_sd=unp_u_pull,
            paired_recovery_ok=paired_ok,
            unpaired_power_status=unp_status,
            interpretation_note=dyn_note,
        ))

    return results


@dataclass
class SignalSelectionShareRow:
    selection_label: str
    track_count: int
    denominator_count: int
    track_share: float
    zb_numerator_share: float
    xb_numerator_share: float
    observable_caveat: str


def _coverage_from_verified_summary_json(
    summary_path: Path,
    measured_pt_max: float,
    has_control_support: bool,
    control_status: str,
    control_missing_third_frac: float,
) -> dict[str, Any]:
    spec = json.loads(summary_path.read_text(encoding="utf-8"))
    n_den = int(spec["denominator_charged_b_descendants"])
    den_zb = float(spec["denominator_zb_sum"])
    den_xb = float(spec["denominator_xb_sum"])
    fixed = spec["fixed_categories"]

    if has_control_support:
        sup_cnt = 0
        sup_zb = 0.0
        sup_xb = 0.0
        for b in spec["matched_pion_abs_dxy_lt_1cm_by_pt_bin"]:
            if float(b["pt_low_gev"]) >= 1.0 - 1e-6 and float(b["pt_high_gev"]) <= measured_pt_max + 1e-6:
                sup_cnt += int(b["track_count"])
                sup_zb += float(b["zb_sum"])
                sup_xb += float(b["xb_sum"])
        meas_caveat = (
            f"Candidate 1D-supported target domain up to {measured_pt_max:g} GeV (uses truth pT & unexcluded-partner "
            "nearest_pf_dr; requires jointly populated 4D real-control cells before claiming 4D coverage)"
        )
    else:
        sup_cnt, sup_zb, sup_xb = 0, 0.0, 0.0
        meas_caveat = "INSUFFICIENT CONTROL SUPPORT: first control pT bin [1, 2) GeV is invalid -> zero measured coverage!"

    def row_from_fixed(label: str, caveat: str) -> SignalSelectionShareRow:
        d = fixed[label]
        return SignalSelectionShareRow(
            selection_label=label,
            track_count=int(d["track_count"]),
            denominator_count=n_den,
            track_share=int(d["track_count"]) / n_den,
            zb_numerator_share=float(d["zb_sum"]) / den_zb,
            xb_numerator_share=float(d["xb_sum"]) / den_xb,
            observable_caveat=caveat,
        )

    meas_row = SignalSelectionShareRow(
        selection_label="measured_control_supported_1d_pt_slice",
        track_count=sup_cnt,
        denominator_count=n_den,
        track_share=sup_cnt / n_den,
        zb_numerator_share=sup_zb / den_zb,
        xb_numerator_share=sup_xb / den_xb,
        observable_caveat=meas_caveat,
    )
    sel_rows = [
        row_from_fixed("all_charged_B_descendants_truth_pt_gt_1", "Full signal denominator"),
        row_from_fixed("benchmark_target_only_pions_abs_eta_lt_2p4", "Target reference only: species + |eta|<2.4 ceiling"),
        row_from_fixed("benchmark_target_only_pions_truth_pt_1_to_10", "Target reference only: truth 1 < pT < 10 GeV"),
        row_from_fixed(
            "benchmark_target_only_pions_1_to_10_pf_matched_abs_dxy_lt_1cm",
            "Target reference only (fixed 1-10 GeV benchmark, independent of whether control sample succeeded)",
        ),
        row_from_fixed("benchmark_target_only_pions_1_to_10_missing_measured_dxy", "Target reference only: missing IP in 1-10 GeV"),
        row_from_fixed("benchmark_target_only_pions_truth_pt_ge_10", "Target reference only: truth pT >= 10 GeV"),
        meas_row,
        row_from_fixed("non_pion_or_eta_ge_2p4_descendants", "Intrinsically uncovered by K0s -> pi+pi-"),
        row_from_fixed("signal_tracks_in_2024_bpix_or_fpix_windows", "2024 CMS-DP-2025-026 affected pixel footprint"),
        row_from_fixed("signal_tracks_missing_nearest_pf_dr", "Missing reconstructed PF neighbour in signal table"),
    ]
    return {
        "status": "exact_preaggregated_verified_summary",
        "target_tracks_summary_json": str(summary_path),
        "target_tracks_source_sha256": spec.get("source_sha256"),
        "denominator_charged_b_descendants": n_den,
        "measured_control_status": control_status,
        "measured_supported_pt_upper_gev": measured_pt_max,
        "measured_supported_matched_tracks": meas_row.track_count,
        "measured_supported_zb_share": meas_row.zb_numerator_share,
        "measured_supported_xb_share": meas_row.xb_numerator_share,
        "control_reco_third_track_missing_frac": float(control_missing_third_frac),
        "selection_rows": sel_rows,
        "nuisance_note": (
            "Retain trackingEff and trackingClosePair at their full MR !44 sizes. Measurement B tests only native "
            "host-jet PF membership among loose reconstructed K0s daughters; MR !44 friends modify JetPFCands_trackingKeep "
            "and flip BPNet03 on 994 retained links."
        ),
    }


def compute_target_signal_coverage(
    target_tracks_csv_path: str | Path | None,
    retention_by_axis: dict[str, list[Any]],
    control_missing_third_frac: float = np.nan,
    verified_summary_json_path: str | Path | None = None,
) -> dict[str, Any]:
    """Compute exact signal shares from target_tracks.csv or SHA256-verified embedded summary with strict B4 gating."""
    pt_recs = retention_by_axis.get("pt_raw", [])
    measured_pt_max = 0.0
    for r in pt_recs:
        if r.valid and measured_pt_max == 0.0 and abs(float(r.low_edge) - 1.0) < 1e-6:
            measured_pt_max = float(r.high_edge)
        elif r.valid and measured_pt_max > 0.0 and abs(float(r.low_edge) - measured_pt_max) < 1e-6:
            measured_pt_max = float(r.high_edge)
        else:
            break

    has_control_support = measured_pt_max > 1.0
    control_status = (
        f"partial_1d_pt_supported_1_to_{measured_pt_max:g}_gev_awaits_4d_mask"
        if has_control_support
        else "insufficient_control_support"
    )

    if target_tracks_csv_path is None or str(target_tracks_csv_path).strip() == "":
        if verified_summary_json_path is not None and str(verified_summary_json_path).strip() != "":
            sp = Path(verified_summary_json_path)
            if sp.exists():
                return _coverage_from_verified_summary_json(
                    sp, measured_pt_max, has_control_support, control_status, control_missing_third_frac
                )
        return {
            "status": "skipped_no_target_tracks_csv_configured",
            "measured_control_status": control_status,
            "measured_supported_pt_upper_gev": measured_pt_max,
            "measured_supported_matched_tracks": 0,
            "measured_supported_zb_share": 0.0,
            "selection_rows": [],
        }

    p = Path(target_tracks_csv_path)
    if not p.exists():
        return {
            "status": "skipped_target_tracks_csv_not_present",
            "path_checked": str(p),
            "measured_control_status": control_status,
            "measured_supported_pt_upper_gev": measured_pt_max,
            "measured_supported_matched_tracks": 0,
            "measured_supported_zb_share": 0.0,
            "selection_rows": [],
        }

    b_tracks: list[dict[str, Any]] = []
    with p.open("r", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            if row["b"] == "1" and float(row["pt"]) > 1.0:
                b_tracks.append(row)

    n_den = len(b_tracks)
    if n_den == 0:
        return {
            "status": "empty_target_tracks_csv",
            "path_checked": str(p),
            "measured_control_status": control_status,
            "measured_supported_pt_upper_gev": measured_pt_max,
            "measured_supported_matched_tracks": 0,
            "measured_supported_zb_share": 0.0,
            "selection_rows": [],
        }

    gw = np.array([float(r["gen_weight"]) for r in b_tracks], dtype=np.float64)
    zb_w = gw * np.array([float(r["zb_contribution"]) for r in b_tracks], dtype=np.float64)
    xb_w = gw * np.array([float(r["xb_contribution"]) for r in b_tracks], dtype=np.float64)
    pdg_abs = np.array([abs(int(r["pdg"])) for r in b_tracks], dtype=np.int32)
    pt = np.array([float(r["pt"]) for r in b_tracks], dtype=np.float64)
    eta = np.array([float(r["eta"]) for r in b_tracks], dtype=np.float64)
    phi = np.array([float(r["phi"]) for r in b_tracks], dtype=np.float64)
    pf_m = np.array([int(r["pf_matches"]) > 0 for r in b_tracks], dtype=bool)
    has_dxy = np.array([bool(r["dxy"].strip()) for r in b_tracks], dtype=bool)
    abs_dxy = np.array([abs(float(r["dxy"])) if r["dxy"].strip() else np.nan for r in b_tracks], dtype=np.float64)
    has_npf_dr = np.array([bool(r["nearest_pf_dr"].strip()) for r in b_tracks], dtype=bool)

    den_zb = float(np.sum(zb_w))
    den_xb = float(np.sum(xb_w))

    is_pi_fid = (pdg_abs == 211) & (np.abs(eta) < 2.4)
    is_bench_1_10 = is_pi_fid & (pt < 10.0)
    is_bench_matched_dxy1 = is_bench_1_10 & pf_m & has_dxy & (abs_dxy < 1.0)
    is_bench_missing_dxy = is_bench_1_10 & (~has_dxy)
    is_bench_ge_10 = is_pi_fid & (pt >= 10.0)
    in_bpix, in_fpix = in_2024_affected_pixel_windows(eta, phi)

    if has_control_support:
        is_meas_sup = is_pi_fid & (pt < measured_pt_max) & pf_m & has_dxy & (abs_dxy < 1.0)
        meas_caveat = (
            f"Candidate 1D-supported target domain up to {measured_pt_max:g} GeV (uses truth pT & unexcluded-partner "
            "nearest_pf_dr; requires jointly populated 4D real-control cells before claiming 4D coverage)"
        )
    else:
        is_meas_sup = np.zeros(n_den, dtype=bool)
        meas_caveat = "INSUFFICIENT CONTROL SUPPORT: first control pT bin [1, 2) GeV is invalid -> zero measured coverage!"

    def make_row(label: str, mask: np.ndarray, caveat: str) -> SignalSelectionShareRow:
        cnt = int(np.sum(mask))
        return SignalSelectionShareRow(
            selection_label=label,
            track_count=cnt,
            denominator_count=n_den,
            track_share=cnt / n_den,
            zb_numerator_share=float(np.sum(zb_w[mask]) / den_zb),
            xb_numerator_share=float(np.sum(xb_w[mask]) / den_xb),
            observable_caveat=caveat,
        )

    meas_row = make_row("measured_control_supported_1d_pt_slice", is_meas_sup, meas_caveat)
    sel_rows = [
        make_row("all_charged_B_descendants_truth_pt_gt_1", np.ones(n_den, dtype=bool), "Full signal denominator"),
        make_row("benchmark_target_only_pions_abs_eta_lt_2p4", is_pi_fid, "Target reference only: species + |eta|<2.4 ceiling"),
        make_row("benchmark_target_only_pions_truth_pt_1_to_10", is_bench_1_10, "Target reference only: truth 1 < pT < 10 GeV"),
        make_row(
            "benchmark_target_only_pions_1_to_10_pf_matched_abs_dxy_lt_1cm",
            is_bench_matched_dxy1,
            "Target reference only (fixed 1-10 GeV benchmark, independent of whether control sample succeeded)",
        ),
        make_row("benchmark_target_only_pions_1_to_10_missing_measured_dxy", is_bench_missing_dxy, "Target reference only: missing IP in 1-10 GeV"),
        make_row("benchmark_target_only_pions_truth_pt_ge_10", is_bench_ge_10, "Target reference only: truth pT >= 10 GeV"),
        meas_row,
        make_row("non_pion_or_eta_ge_2p4_descendants", ~is_pi_fid, "Intrinsically uncovered by K0s -> pi+pi-"),
        make_row("signal_tracks_in_2024_bpix_or_fpix_windows", in_bpix | in_fpix, "2024 CMS-DP-2025-026 affected pixel footprint"),
        make_row("signal_tracks_missing_nearest_pf_dr", ~has_npf_dr, "Missing reconstructed PF neighbour in signal table"),
    ]

    return {
        "status": "exact_track_level_target_tracks_csv",
        "target_tracks_csv": str(p),
        "denominator_charged_b_descendants": n_den,
        "measured_control_status": control_status,
        "measured_supported_pt_upper_gev": measured_pt_max,
        "measured_supported_matched_tracks": meas_row.track_count,
        "measured_supported_zb_share": meas_row.zb_numerator_share,
        "measured_supported_xb_share": meas_row.xb_numerator_share,
        "control_reco_third_track_missing_frac": float(control_missing_third_frac),
        "selection_rows": sel_rows,
        "nuisance_note": (
            "Retain trackingEff and trackingClosePair at their full MR !44 sizes. Measurement B tests only native "
            "host-jet PF membership among loose reconstructed K0s daughters; MR !44 friends modify JetPFCands_trackingKeep "
            "and flip BPNet03 on 994 retained links."
        ),
    }
