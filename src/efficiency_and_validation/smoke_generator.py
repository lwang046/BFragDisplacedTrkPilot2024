"""Local synthetic pilot smoke-sample generator with exact physical track identity & per-shard audits (v6).

Fixes from independent v5 audit (Agent B Method #5, #6, #7):
  1. Shared physical tracks across combinatoric pairs copy ALL intrinsic single-track coordinates
     (`pt_raw`, `pt_trk`, `eta`, `phi`, `dxy`, `dz`, hits, `puppiW`, pixel flags) consistently!
  2. Stored `inFPixWin24` flags use purely geometric `(eta, phi)` matching C++ `DisplacedK0sBJetAnalyzer.cc`.
  3. Per-shard `event_audit`, `pf_identity_audit`, `vtx_pair_audit`, and `visited_lumis` are constructed
     directly on each shard after splitting, satisfying all conservation and `accepted <= attempted` checks!
"""

from __future__ import annotations

import numpy as np

from src.preprocess.dedup_and_weights import in_2024_affected_pixel_windows
from src.preprocess.root_io import (
    PilotSampleData,
    coerce_pilot_sample_dtypes,
    default_event_audit,
    default_pf_identity_audit,
    default_vtx_pair_audit,
    filter_pilot_sample_by_events,
)


def _populate_shard_audits(sample: PilotSampleData, n_raw_shard: float, run_number: int) -> PilotSampleData:
    """Build exact, conservation-consistent v6 audit dictionaries directly on a specific shard."""
    ev = sample.events
    c = sample.candidates
    n_ev = len(ev["run"])

    ev_aud = default_event_audit()
    ev_aud["raw_events_visited"] = float(n_raw_shard)
    ev_aud["hlt_product_missing"] = 0.0
    ev_aud["hlt_menu_missing_all_configured_paths"] = 0.0
    ev_aud["hlt_passed"] = float(max(round(n_raw_shard * 0.21), n_ev))
    ev_aud["met_product_missing"] = 0.0
    ev_aud["met_flag_missing"] = 0.0
    ev_aud["met_genuine_veto"] = float(np.sum(~ev["passMetFilters"]))
    ev_aud["tight_zmumu_passed"] = float(np.sum(ev["passTightZWindow10"] & ev["bothMuonsTight"]))
    elig_j = ev["nSelJets30"] > 0
    ev_aud["eligible_jet30_seen"] = float(np.sum(elig_j))
    ev_aud["upart_bvsall_label_missing"] = 0.0
    ev_aud["upart_bvsall_score_invalid"] = 0.0  # Documented -1 BTV sentinels mark btagUParTAvailable=False without corrupt score
    ev_aud["upart_bvsall_genuine_veto"] = float(np.sum(elig_j & ev["btagUParTAvailable"] & (~ev["passUParTBVeto"])))
    ev_aud["upart_bvsall_duplicate_label_jets"] = 0.0

    n_jet_links = float(np.sum(ev["nSelJets30"]) * 14)
    pf_aud = default_pf_identity_audit()
    pf_aud["total_seljet_daughter_links"] = n_jet_links
    pf_aud["resolved_packed_pf"] = n_jet_links
    pf_aud["resolved_lost_tracks"] = 0.0
    pf_aud["unresolved_or_other_product"] = 0.0

    acc_pp = float(np.sum((c["d1_src"] == 0) & (c["d2_src"] == 0)))
    acc_pl = float(np.sum(c["d1_src"] != c["d2_src"]))
    acc_ll = float(np.sum((c["d1_src"] == 1) & (c["d2_src"] == 1)))

    vp_aud = default_vtx_pair_audit()
    vp_aud["pool_pf_tracks"] = float(np.sum(c["d1_src"] == 0) + np.sum(c["d2_src"] == 0) + 120)
    vp_aud["pool_lost_tracks_pre_dedup"] = float(np.sum(c["d1_src"] == 1) + np.sum(c["d2_src"] == 1) + 28)
    vp_aud["pool_lost_tracks_removed_pf_clone"] = 14.0
    vp_aud["track_cov_repaired"] = 2.0
    vp_aud["pairs_pf_pf_attempted"] = float(round(1.55 * acc_pp + 40.0))
    vp_aud["pairs_pf_pf_accepted"] = acc_pp
    vp_aud["pairs_pf_lost_attempted"] = float(round(1.65 * acc_pl + 20.0))
    vp_aud["pairs_pf_lost_accepted"] = acc_pl
    vp_aud["pairs_lost_lost_attempted"] = float(round(1.75 * acc_ll + 12.0))
    vp_aud["pairs_lost_lost_accepted"] = acc_ll
    vp_aud["track_cov_irreparable_pf"] = 0.0
    vp_aud["track_cov_irreparable_lost"] = 0.0
    tot_att = vp_aud["pairs_pf_pf_attempted"] + vp_aud["pairs_pf_lost_attempted"] + vp_aud["pairs_lost_lost_attempted"]
    tot_acc = acc_pp + acc_pl + acc_ll
    vp_aud["pairs_pre_dca_evaluated"] = float(tot_att + 120.0)
    vp_aud["pairs_kalman_fit_failed"] = float(min(max(tot_att - tot_acc, 0.0), 8.0))

    ks_win = (c["v0_type"] == 1) & (c["v0_mass"] >= 0.480) & (c["v0_mass"] <= 0.515)
    if n_ev > 0:
        vis_lum = np.column_stack([ev["run"], ev["lumi"]])
    elif n_raw_shard > 0:
        vis_lum = np.array([[run_number, 1]], dtype=np.uint32)
    else:
        vis_lum = np.zeros((0, 2), dtype=np.uint32)

    sample.n_processed_raw = float(n_raw_shard)
    sample.fast_filter_audit_all = float(np.sum(ks_win))
    sample.fast_filter_audit_passed = float(np.sum(ks_win & c["v0_passFastCircle"]))
    sample.event_audit = ev_aud
    sample.pf_identity_audit = pf_aud
    sample.vtx_pair_audit = vp_aud
    sample.visited_lumis = vis_lum
    return coerce_pilot_sample_dtypes(sample)


def _simulate_sample(
    rng: np.random.Generator,
    n_selected_z: int,
    is_mc: bool,
    run_number: int,
    event_offset: int,
    radial_data_slope: float = 0.0,
    retention_data_scale: float = 1.0,
    neg_weight_prob: float = 0.17,
) -> PilotSampleData:
    """Simulate baseline Z->mumu events + V0 candidates with consistent physical track identity."""
    n_processed_raw = float(n_selected_z * 14)

    run = np.full(n_selected_z, run_number, dtype=np.uint32)
    lumi = rng.integers(1, 450, size=n_selected_z, dtype=np.uint32)
    event = np.arange(event_offset, event_offset + n_selected_z, dtype=np.uint64)
    npv = np.clip(rng.normal(34.0 if not is_mc else 35.5, 8.5, size=n_selected_z), 5, 72).astype(np.int32)
    pu_true = np.clip(npv + rng.normal(1.0, 2.5, size=n_selected_z), 3.0, 80.0).astype(np.float32)

    if is_mc:
        signs = np.where(rng.random(n_selected_z) < neg_weight_prob, -1.0, 1.0)
        gen_w = signs.astype(np.float32)
        gen_sumw = float(n_processed_raw * (1.0 - 2.0 * neg_weight_prob))
        gen_sumw2 = float(n_processed_raw)
    else:
        gen_w = np.ones(n_selected_z, dtype=np.float32)
        gen_sumw = 1.0
        gen_sumw2 = 1.0

    hlt_mask = rng.choice([1, 2, 3], size=n_selected_z, p=[0.25, 0.15, 0.60]).astype(np.uint32)
    met_present = np.ones(n_selected_z, dtype=bool)
    pass_met = met_present & (rng.random(n_selected_z) < 0.996)
    z_mass = rng.normal(91.1876, 2.3, size=n_selected_z).astype(np.float32)
    pass_z10 = np.abs(z_mass - 91.1876) < 10.0
    both_tight = rng.random(n_selected_z) < 0.97
    upart_avail = rng.random(n_selected_z) < 0.995  # Rare -1 sentinel jet; label itself is always present!
    deepjet_avail = np.ones(n_selected_z, dtype=bool)
    pass_upart_veto = upart_avail & (rng.random(n_selected_z) < 0.92)
    pass_dj_veto = deepjet_avail & (rng.random(n_selected_z) < 0.91)
    n_jets = rng.choice([0, 1, 2, 3], size=n_selected_z, p=[0.60, 0.26, 0.11, 0.03]).astype(np.int32)
    z_pt = np.where(n_jets > 0, rng.gamma(2.4, 24.0, size=n_selected_z), rng.exponential(12.0, size=n_selected_z)).astype(np.float32)
    m_raw1 = np.clip(0.55 * np.hypot(z_mass, z_pt) + rng.normal(0.0, 5.0, size=n_selected_z), 26.5, 180.0)
    m_raw2 = np.clip(0.45 * np.hypot(z_mass, z_pt) + rng.normal(0.0, 4.5, size=n_selected_z), 15.5, 140.0)
    mu1_pt = np.maximum(m_raw1, m_raw2).astype(np.float32)
    mu2_pt = np.minimum(m_raw1, m_raw2).astype(np.float32)
    mu1_eta = rng.uniform(-2.35, 2.35, size=n_selected_z).astype(np.float32)
    mu2_eta = rng.uniform(-2.35, 2.35, size=n_selected_z).astype(np.float32)

    events = {
        "run": run, "lumi": lumi, "event": event,
        "nPV": npv, "puTrueInt": pu_true, "genWeight": gen_w, "hltMask": hlt_mask,
        "metFiltersAllPresent": met_present, "passMetFilters": pass_met,
        "passTightZWindow10": pass_z10, "bothMuonsTight": both_tight,
        "btagUParTAvailable": upart_avail, "btagDeepJetAvailable": deepjet_avail,
        "passUParTBVeto": pass_upart_veto, "passDeepJetBVeto": pass_dj_veto,
        "nSelJets30": n_jets, "diMuMass": z_mass, "diMuPt": z_pt,
        "mu1Pt": mu1_pt, "mu1Eta": mu1_eta, "mu2Pt": mu2_pt, "mu2Eta": mu2_eta,
    }

    lam_c = np.where(n_jets > 0, 0.72 * n_jets, 0.08)
    mult = rng.poisson(lam_c)
    eidx = np.repeat(np.arange(n_selected_z, dtype=np.int64), mult)
    n_c = len(eidx)

    kind_u = rng.random(n_c)
    is_sig = kind_u < 0.72
    is_lam = kind_u >= 0.96
    is_prompt_bkg = (~is_sig) & (~is_lam) & (rng.random(n_c) < 0.55)

    v0_pt = np.clip(rng.lognormal(mean=1.25, sigma=0.55, size=n_c), 1.5, 45.0).astype(np.float32)
    v0_eta = rng.uniform(-1.95, 1.95, size=n_c).astype(np.float32)
    v0_phi = rng.uniform(-np.pi, np.pi, size=n_c).astype(np.float32)

    # Realistic boosted Ks lab transverse decay length ctau * (pT / mKs), tempered only by outer-tracker acceptance (~14 cm),
    # plus a genuine prompt PV combinatoric background component (`is_prompt_bkg`) as seen in real 2024 MiniAOD!
    ctau_2d = 2.6844 * (v0_pt / 0.497611)
    sig_reco_scale = (ctau_2d * 14.0) / (ctau_2d + 14.0)
    r_sig_draw = np.clip(rng.exponential(scale=sig_reco_scale), 0.055, 29.5)
    r_bkg_draw = np.where(
        is_prompt_bkg,
        np.clip(rng.exponential(scale=0.14, size=n_c), 0.030, 1.20),
        np.clip(rng.exponential(scale=6.50, size=n_c), 0.055, 29.5),
    )
    r2d_pv = np.where(is_sig | is_lam, r_sig_draw, r_bkg_draw).astype(np.float32)

    if radial_data_slope != 0.0:
        keep_r = (~is_sig) | (rng.random(n_c) < np.exp(radial_data_slope * np.maximum(r2d_pv - 1.95, 0.0)))
        eidx = eidx[keep_r]
        is_sig, is_lam, is_prompt_bkg = is_sig[keep_r], is_lam[keep_r], is_prompt_bkg[keep_r]
        v0_pt, v0_eta, v0_phi, r2d_pv = v0_pt[keep_r], v0_eta[keep_r], v0_phi[keep_r], r2d_pv[keep_r]
        n_c = len(eidx)

    pv_x = rng.normal(0.10, 0.004, size=n_c)
    pv_y = rng.normal(-0.07, 0.004, size=n_c)
    r2d_det = np.hypot(pv_x + r2d_pv * np.cos(v0_phi), pv_y + r2d_pv * np.sin(v0_phi)).astype(np.float32)
    r2d_err = np.clip(0.012 + 0.004 * np.sqrt(r2d_pv), 0.005, 0.15).astype(np.float32)

    has_jet = events["nSelJets30"][eidx] > 0
    v0_jet_idx = np.where(has_jet & (rng.random(n_c) < 0.88), 0, -1).astype(np.int32)
    v0_jet_pt = np.where(v0_jet_idx >= 0, np.maximum(v0_pt * rng.uniform(2.2, 6.5, size=n_c), 32.0), -1.0).astype(np.float32)
    v0_jet_eta = np.where(v0_jet_idx >= 0, np.clip(v0_eta + rng.normal(0.0, 0.10, size=n_c), -1.98, 1.98), -9.0).astype(np.float32)
    dr_host = np.where(v0_jet_idx >= 0, rng.uniform(0.02, 0.36, size=n_c), -1.0).astype(np.float32)
    min_dr_j20 = np.where(v0_jet_idx >= 0, dr_host, rng.uniform(0.65, 2.2, size=n_c)).astype(np.float32)

    z_split = rng.uniform(0.18, 0.82, size=n_c)
    d1_pt_raw = np.maximum(v0_pt * z_split + rng.normal(0.0, 0.08, size=n_c), 0.52).astype(np.float32)
    d2_pt_raw = np.maximum(v0_pt * (1.0 - z_split) + rng.normal(0.0, 0.08, size=n_c), 0.52).astype(np.float32)
    d1_pt_trk = (d1_pt_raw * rng.normal(1.001, 0.008, size=n_c)).astype(np.float32)
    d2_pt_trk = (d2_pt_raw * rng.normal(1.001, 0.008, size=n_c)).astype(np.float32)
    d1_pt_ref = (d1_pt_raw * rng.normal(1.000, 0.015, size=n_c)).astype(np.float32)
    d2_pt_ref = (d2_pt_raw * rng.normal(1.000, 0.015, size=n_c)).astype(np.float32)

    dr_partner = np.clip((2.0 * 0.497611 / np.maximum(v0_pt, 1.0)) * rng.normal(0.92, 0.18, size=n_c), 0.015, 1.35).astype(np.float32)
    ang = rng.uniform(0.0, 2.0 * np.pi, size=n_c)
    d1_eta = np.clip(v0_eta + 0.5 * dr_partner * np.cos(ang), -2.38, 2.38).astype(np.float32)
    d2_eta = np.clip(v0_eta - 0.5 * dr_partner * np.cos(ang), -2.38, 2.38).astype(np.float32)
    d1_phi = ((v0_phi + 0.5 * dr_partner * np.sin(ang) + np.pi) % (2.0 * np.pi) - np.pi).astype(np.float32)
    d2_phi = ((v0_phi - 0.5 * dr_partner * np.sin(ang) + np.pi) % (2.0 * np.pi) - np.pi).astype(np.float32)

    d1_dxy_e = np.full(n_c, 0.0035, dtype=np.float32)
    d2_dxy_e = np.full(n_c, 0.0035, dtype=np.float32)
    # Physical 2-body transverse impact parameters for displaced vertices vs prompt PV combinatorics:
    # sum of transverse impact magnitudes ~ r_PV * (2 * pT* / pT_Ks), so when one leg points near PV, its partner is displaced!
    sign1 = rng.choice([-1.0, 1.0], size=n_c)
    total_open_dxy = np.clip(r2d_pv * (0.412 / np.maximum(v0_pt, 1.2)) * rng.uniform(0.65, 1.35, size=n_c), 0.016, 1.35)
    frac_dxy1 = rng.beta(1.15, 1.85, size=n_c)
    disp_d1 = sign1 * np.clip(total_open_dxy * frac_dxy1 + rng.normal(0.0, 0.0025, size=n_c), 0.0005, 0.95)
    disp_d2 = -sign1 * np.clip(total_open_dxy * (1.0 - frac_dxy1) + rng.normal(0.0, 0.0025, size=n_c), 0.0085, 0.95)
    swap_legs = rng.random(n_c) < 0.5
    disp_a = np.where(swap_legs, disp_d2, disp_d1)
    disp_b = np.where(swap_legs, disp_d1, disp_d2)
    d1_dxy = np.where(is_prompt_bkg, rng.normal(0.0, 0.0038, size=n_c), disp_a).astype(np.float32)
    d2_dxy = np.where(is_prompt_bkg, rng.normal(0.0, 0.0038, size=n_c), disp_b).astype(np.float32)
    d1_dz = rng.normal(0.0, 0.12, size=n_c).astype(np.float32)
    d2_dz = rng.normal(0.0, 0.12, size=n_c).astype(np.float32)
    d1_dz_e = np.full(n_c, 0.006, dtype=np.float32)
    d2_dz_e = np.full(n_c, 0.006, dtype=np.float32)

    has_third = (v0_jet_idx >= 0) & (rng.random(n_c) < 0.96)
    d1_st3 = has_third.astype(np.int32)
    d2_st3 = has_third.astype(np.int32)
    d1_dr3 = np.where(has_third, np.clip(rng.beta(1.35, 7.5, size=n_c) * 0.42, 0.004, 0.395), -1.0).astype(np.float32)
    d2_dr3 = np.where(has_third, np.clip(rng.beta(1.35, 7.5, size=n_c) * 0.42, 0.004, 0.395), -1.0).astype(np.float32)

    def sim_leg(pt_r: np.ndarray, eta_l: np.ndarray, dxy_l: np.ndarray, dr3_l: np.ndarray, st3_l: np.ndarray):
        base_f = 0.928 - 0.075 * np.minimum(np.abs(dxy_l), 0.8) - np.where((st3_l == 1) & (dr3_l < 0.05), 0.038, 0.0)
        eff_f = np.clip(base_f * retention_data_scale, 0.55, 0.985)
        same_jet = (v0_jet_idx >= 0) & (rng.random(n_c) < eff_f)
        is_pf = same_jet | (rng.random(n_c) < 0.35)
        src = np.where(is_pf, 0, 1).astype(np.int32)
        c_jidx = np.where(same_jet, v0_jet_idx, -1).astype(np.int32)
        puppi_w = np.where(is_pf, np.where(rng.random(n_c) < 0.88, 1.0, rng.uniform(0.45, 0.95, size=n_c)), 0.0).astype(np.float32)
        nhits = np.clip(rng.integers(8, 20, size=n_c), 6, 28).astype(np.int32)
        npix = np.clip(np.where(r2d_pv < 2.9, rng.integers(2, 5, size=n_c), rng.integers(0, 3, size=n_c)), 0, 4).astype(np.int32)
        lost_in = np.where(r2d_pv > 2.9, 1, 0).astype(np.int32)
        from_pv = np.where(np.abs(dxy_l) < 0.02, 3, 0).astype(np.int32)
        nchi2 = rng.uniform(0.5, 2.4, size=n_c).astype(np.float32)
        pass_1p0 = same_jet & (pt_r > 1.00) & (np.abs(eta_l) < 2.40)
        pass_0p5 = same_jet & (pt_r > 0.50) & (np.abs(eta_l) < 2.40)
        return src, c_jidx, puppi_w, nhits, npix, lost_in, from_pv, nchi2, is_pf, same_jet, pass_1p0, pass_0p5

    d1_src, d1_cj, d1_pw, d1_nh, d1_np, d1_li, d1_fpv, d1_nc2, d1_pf, d1_sj, d1_p1, d1_p05 = sim_leg(d1_pt_raw, d1_eta, d1_dxy, d1_dr3, d1_st3)
    d2_src, d2_cj, d2_pw, d2_nh, d2_np, d2_li, d2_fpv, d2_nc2, d2_pf, d2_sj, d2_p1, d2_p05 = sim_leg(d2_pt_raw, d2_eta, d2_dxy, d2_dr3, d2_st3)

    keys1 = np.arange(n_c, dtype=np.int32) * 2
    keys2 = keys1 + 1

    # Inject combinatoric shared-track pairs in same-event background candidates, copying ALL intrinsic track properties!
    same_ev_prev = np.r_[False, eidx[1:] == eidx[:-1]] & (~is_sig) & (rng.random(n_c) < 0.35)
    for idx_cur in np.flatnonzero(same_ev_prev):
        idx_src = idx_cur - 1
        keys1[idx_cur] = keys1[idx_src]
        d1_src[idx_cur] = d1_src[idx_src]
        d1_cj[idx_cur] = d1_cj[idx_src]
        d1_pf[idx_cur] = d1_pf[idx_src]
        d1_pt_raw[idx_cur] = d1_pt_raw[idx_src]
        d1_pt_trk[idx_cur] = d1_pt_trk[idx_src]
        d1_eta[idx_cur] = d1_eta[idx_src]
        d1_phi[idx_cur] = d1_phi[idx_src]
        d1_pw[idx_cur] = d1_pw[idx_src]
        d1_dxy[idx_cur] = d1_dxy[idx_src]
        d1_dxy_e[idx_cur] = d1_dxy_e[idx_src]
        d1_dz[idx_cur] = d1_dz[idx_src]
        d1_dz_e[idx_cur] = d1_dz_e[idx_src]
        d1_nh[idx_cur] = d1_nh[idx_src]
        d1_np[idx_cur] = d1_np[idx_src]
        d1_li[idx_cur] = d1_li[idx_src]
        d1_fpv[idx_cur] = d1_fpv[idx_src]
        d1_nc2[idx_cur] = d1_nc2[idx_src]
        # Candidate-level host-jet match recomputed from intrinsic candJetIdx vs this V0's host jet
        sj_now = bool(d1_pf[idx_cur]) and (v0_jet_idx[idx_cur] >= 0) and (d1_cj[idx_cur] == v0_jet_idx[idx_cur])
        d1_sj[idx_cur] = sj_now
        d1_p1[idx_cur] = sj_now and (d1_pt_raw[idx_cur] > 1.00) and (abs(float(d1_eta[idx_cur])) < 2.40)
        d1_p05[idx_cur] = sj_now and (d1_pt_raw[idx_cur] > 0.50) and (abs(float(d1_eta[idx_cur])) < 2.40)
        dphi_p = ((float(d1_phi[idx_cur]) - float(d2_phi[idx_cur]) + np.pi) % (2.0 * np.pi)) - np.pi
        dr_partner[idx_cur] = np.float32(np.hypot(float(d1_eta[idx_cur]) - float(d2_eta[idx_cur]), dphi_p))

    # Purely geometric BPix/FPix branch flags matching DisplacedK0sBJetAnalyzer.cc!
    d1_bp, d1_fp = in_2024_affected_pixel_windows(d1_eta, d1_phi, run=None)
    d2_bp, d2_fp = in_2024_affected_pixel_windows(d2_eta, d2_phi, run=None)

    has_lost_leg = (d1_src == 1) | (d2_src == 1)
    sigma_m = (0.0038 + 0.00012 * np.minimum(r2d_pv, 15.0)) * np.where(has_lost_leg, 1.45, 1.0)
    sig_core = rng.random(n_c) < 0.78
    m_sig = np.where(sig_core, rng.normal(0.497611, sigma_m), rng.normal(0.497611, 2.35 * sigma_m))
    u_b = rng.random(n_c)
    slope_b = -0.18
    u_lin = (-1.0 + np.sqrt(1.0 + 2.0 * slope_b * (2.0 * u_b - 1.0 + 0.5 * slope_b))) / slope_b
    m_bkg = 0.430 + 0.5 * (u_lin + 1.0) * (0.565 - 0.430)
    v0_mass = np.where(is_sig, m_sig, m_bkg).clip(0.4305, 0.5645).astype(np.float32)

    v0_type = np.where(is_lam, 2, 1).astype(np.int32)
    comp_lam = is_lam | (rng.random(n_c) < 0.03)
    m_ppi = np.where(is_lam, rng.normal(1.1157, 0.003, size=n_c), rng.uniform(1.16, 1.45, size=n_c)).astype(np.float32)
    m_pip = rng.uniform(1.16, 1.50, size=n_c).astype(np.float32)
    m_ee = rng.uniform(0.06, 0.42, size=n_c).astype(np.float32)
    dcot = rng.uniform(0.06, 0.65, size=n_c).astype(np.float32)
    pass_fc = np.where(is_sig, rng.random(n_c) < 0.9985, rng.random(n_c) < 0.96)

    chi2 = np.where(is_sig, rng.gamma(1.4, 0.85, size=n_c), rng.uniform(1.5, 4.9, size=n_c)).clip(0.05, 4.95).astype(np.float32)
    dca = np.where(is_sig, rng.exponential(0.025, size=n_c), rng.uniform(0.01, 0.18, size=n_c)).clip(0.001, 0.19).astype(np.float32)
    cos_p = np.where(is_sig, 1.0 - rng.exponential(0.00035, size=n_c), 1.0 - rng.exponential(0.0018, size=n_c)).clip(0.985, 1.0).astype(np.float32)

    candidates = {
        "event_idx": eidx, "v0_type": v0_type, "v0_passFastCircle": pass_fc, "v0_competesLambda": comp_lam,
        "v0_mass": v0_mass, "v0_m_pipi": v0_mass.copy(), "v0_m_ppi": m_ppi, "v0_m_pip": m_pip,
        "v0_m_ee": m_ee, "v0_dcot": dcot, "v0_pt": v0_pt, "v0_eta": v0_eta, "v0_phi": v0_phi,
        "v0_r2d_pv": r2d_pv, "v0_r2d_pv_err": r2d_err, "v0_r2d_det": r2d_det,
        "v0_chi2ndof": chi2, "v0_dca": dca, "v0_cosPointPV": cos_p,
        "v0_jetIdx": v0_jet_idx, "v0_jetPt": v0_jet_pt, "v0_jetEta": v0_jet_eta,
        "v0_drHostJet": dr_host, "v0_minDrJet20": min_dr_j20,
        "d1_src": d1_src, "d1_key": keys1, "d1_candJetIdx": d1_cj,
        "d1_nHits": d1_nh, "d1_nPixHits": d1_np, "d1_lostInnerHits": d1_li, "d1_fromPV": d1_fpv,
        "d1_pt_raw": d1_pt_raw, "d1_pt_trk": d1_pt_trk, "d1_pt_refit": d1_pt_ref,
        "d1_eta": d1_eta, "d1_phi": d1_phi, "d1_puppiW": d1_pw,
        "d1_dxy": d1_dxy, "d1_dxyErr": d1_dxy_e, "d1_dz": d1_dz, "d1_dzErr": d1_dz_e, "d1_normChi2": d1_nc2,
        "d1_drPartner": dr_partner, "d1_drThirdJetChg": d1_dr3, "d1_thirdStatus": d1_st3,
        "d1_isPFCand": d1_pf, "d1_isSameHostJet": d1_sj, "d1_passSameJetRaw1p0": d1_p1, "d1_passSameJetRaw0p5": d1_p05,
        "d1_inBPixWin24": d1_bp, "d1_inFPixWin24": d1_fp,
        "d2_src": d2_src, "d2_key": keys2, "d2_candJetIdx": d2_cj,
        "d2_nHits": d2_nh, "d2_nPixHits": d2_np, "d2_lostInnerHits": d2_li, "d2_fromPV": d2_fpv,
        "d2_pt_raw": d2_pt_raw, "d2_pt_trk": d2_pt_trk, "d2_pt_refit": d2_pt_ref,
        "d2_eta": d2_eta, "d2_phi": d2_phi, "d2_puppiW": d2_pw,
        "d2_dxy": d2_dxy, "d2_dxyErr": d2_dxy_e, "d2_dz": d2_dz, "d2_dzErr": d2_dz_e, "d2_normChi2": d2_nc2,
        "d2_drPartner": dr_partner, "d2_drThirdJetChg": d2_dr3, "d2_thirdStatus": d2_st3,
        "d2_isPFCand": d2_pf, "d2_isSameHostJet": d2_sj, "d2_passSameJetRaw1p0": d2_p1, "d2_passSameJetRaw0p5": d2_p05,
        "d2_inBPixWin24": d2_bp, "d2_inFPixWin24": d2_fp,
    }

    base = PilotSampleData(
        is_mc=is_mc,
        n_processed_raw=n_processed_raw,
        gen_sumw=gen_sumw,
        gen_sumw2=gen_sumw2,
        fast_filter_audit_all=0.0,
        fast_filter_audit_passed=0.0,
        file_size_bytes=0,
        events=events,
        candidates=candidates,
    )
    return _populate_shard_audits(base, n_processed_raw, run_number)


def generate_pilot_smoke_samples(
    n_data_unique_z: int = 16000,
    n_mc_z: int = 38000,
    seed: int = 20241129,
) -> tuple[PilotSampleData, PilotSampleData, PilotSampleData]:
    """Return (muon0_shard, muon1_shard, dy_nlo_mc_sample) with exact per-shard audit conservation."""
    rng = np.random.default_rng(seed)
    full_data = _simulate_sample(
        rng, n_selected_z=n_data_unique_z, is_mc=False, run_number=380346,
        event_offset=100001, radial_data_slope=-0.0035, retention_data_scale=0.985,
    )

    u = rng.random(n_data_unique_z)
    in_m0 = u < 0.75
    in_m1 = u >= 0.50

    raw_m0 = float(round(full_data.n_processed_raw * float(np.mean(in_m0)))) if n_data_unique_z else 0.0
    raw_m1 = float(round(full_data.n_processed_raw * float(np.mean(in_m1)))) if n_data_unique_z else 0.0

    muon0 = _populate_shard_audits(filter_pilot_sample_by_events(full_data, in_m0), raw_m0, 380346)
    muon1 = _populate_shard_audits(filter_pilot_sample_by_events(full_data, in_m1), raw_m1, 380346)
    dy_mc = _simulate_sample(
        rng, n_selected_z=n_mc_z, is_mc=True, run_number=1,
        event_offset=500001, radial_data_slope=0.0, retention_data_scale=1.0, neg_weight_prob=0.17,
    )
    return muon0, muon1, dy_mc
