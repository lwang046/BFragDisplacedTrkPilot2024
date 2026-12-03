"""Compact pilot ntuple I/O with strict empty-array dtypes, per-shard v7 audit validation, and VisitedLumis (v7)."""

from __future__ import annotations

import array
from dataclasses import dataclass, field
import math
from pathlib import Path
from typing import Any

import numpy as np


EVENT_COLS = (
    "run", "lumi", "event", "nPV", "puTrueInt", "genWeight", "hltMask",
    "metFiltersAllPresent", "passMetFilters", "passTightZWindow10", "bothMuonsTight",
    "btagUParTAvailable", "btagDeepJetAvailable", "passUParTBVeto", "passDeepJetBVeto",
    "nSelJets30", "diMuMass", "diMuPt", "mu1Pt", "mu1Eta", "mu2Pt", "mu2Eta",
)

CAND_COLS = (
    "event_idx", "v0_type", "v0_passFastCircle", "v0_competesLambda",
    "v0_mass", "v0_m_pipi", "v0_m_ppi", "v0_m_pip", "v0_m_ee", "v0_dcot",
    "v0_pt", "v0_eta", "v0_phi", "v0_r2d_pv", "v0_r2d_pv_err", "v0_r2d_det",
    "v0_chi2ndof", "v0_dca", "v0_cosPointPV", "v0_jetIdx", "v0_jetPt", "v0_jetEta",
    "v0_drHostJet", "v0_minDrJet20",
    "d1_src", "d1_key", "d1_candJetIdx", "d1_nHits", "d1_nPixHits", "d1_lostInnerHits", "d1_fromPV",
    "d1_pt_raw", "d1_pt_trk", "d1_pt_refit", "d1_eta", "d1_phi",
    "d1_puppiW", "d1_dxy", "d1_dxyErr", "d1_dz", "d1_dzErr", "d1_normChi2",
    "d1_drPartner", "d1_drThirdJetChg", "d1_thirdStatus",
    "d1_isPFCand", "d1_isSameHostJet", "d1_passSameJetRaw1p0", "d1_passSameJetRaw0p5",
    "d1_inBPixWin24", "d1_inFPixWin24",
    "d2_src", "d2_key", "d2_candJetIdx", "d2_nHits", "d2_nPixHits", "d2_lostInnerHits", "d2_fromPV",
    "d2_pt_raw", "d2_pt_trk", "d2_pt_refit", "d2_eta", "d2_phi",
    "d2_puppiW", "d2_dxy", "d2_dxyErr", "d2_dz", "d2_dzErr", "d2_normChi2",
    "d2_drPartner", "d2_drThirdJetChg", "d2_thirdStatus",
    "d2_isPFCand", "d2_isSameHostJet", "d2_passSameJetRaw1p0", "d2_passSameJetRaw0p5",
    "d2_inBPixWin24", "d2_inFPixWin24",
)

_BOOL_EVENT_COLS = {
    "metFiltersAllPresent", "passMetFilters", "passTightZWindow10", "bothMuonsTight",
    "btagUParTAvailable", "btagDeepJetAvailable", "passUParTBVeto", "passDeepJetBVeto",
}
_UINT32_EVENT_COLS = {"run", "lumi", "hltMask"}
_UINT64_EVENT_COLS = {"event"}
_INT32_EVENT_COLS = {"nPV", "nSelJets30"}

_BOOL_CAND_PREFIXES = ("v0_pass", "v0_comp", "d1_is", "d1_pass", "d1_in", "d2_is", "d2_pass", "d2_in")
_INT_CAND_COLS = {
    "v0_type", "v0_jetIdx",
    "d1_src", "d1_key", "d1_candJetIdx", "d1_nHits", "d1_nPixHits", "d1_lostInnerHits", "d1_fromPV", "d1_thirdStatus",
    "d2_src", "d2_key", "d2_candJetIdx", "d2_nHits", "d2_nPixHits", "d2_lostInnerHits", "d2_fromPV", "d2_thirdStatus",
}


def event_col_dtype(col: str) -> Any:
    if col in _BOOL_EVENT_COLS:
        return np.bool_
    if col in _UINT32_EVENT_COLS:
        return np.uint32
    if col in _UINT64_EVENT_COLS:
        return np.uint64
    if col in _INT32_EVENT_COLS:
        return np.int32
    return np.float32


def cand_col_dtype(col: str) -> Any:
    if col == "event_idx":
        return np.int64
    if col.startswith(_BOOL_CAND_PREFIXES):
        return np.bool_
    if col in _INT_CAND_COLS:
        return np.int32
    return np.float32


def default_pf_identity_audit() -> dict[str, float]:
    return {
        "total_seljet_daughter_links": 0.0,
        "resolved_packed_pf": 0.0,
        "resolved_lost_tracks": 0.0,
        "unresolved_or_other_product": 0.0,
        "ambiguous_lost_track_clones": 0.0,
        "multi_host_pf_key_overwrites": 0.0,
    }


def default_event_audit() -> dict[str, float]:
    return {
        "raw_events_visited": 0.0,
        "hlt_product_missing": 0.0,
        "hlt_menu_missing_all_configured_paths": 0.0,
        "hlt_passed": 0.0,
        "met_product_missing": 0.0,
        "met_flag_missing": 0.0,
        "met_genuine_veto": 0.0,
        "tight_zmumu_passed": 0.0,
        "eligible_jet30_seen": 0.0,
        "upart_bvsall_label_missing": 0.0,
        "upart_bvsall_score_invalid": 0.0,
        "upart_bvsall_genuine_veto": 0.0,
        "upart_bvsall_duplicate_label_jets": 0.0,
    }


def default_vtx_pair_audit() -> dict[str, float]:
    return {
        "pool_pf_tracks": 0.0,
        "pool_lost_tracks_pre_dedup": 0.0,
        "pool_lost_tracks_removed_pf_clone": 0.0,
        "track_cov_repaired": 0.0,
        "pairs_pf_pf_attempted": 0.0,
        "pairs_pf_pf_accepted": 0.0,
        "pairs_pf_lost_attempted": 0.0,
        "pairs_pf_lost_accepted": 0.0,
        "pairs_lost_lost_attempted": 0.0,
        "pairs_lost_lost_accepted": 0.0,
        "track_cov_irreparable_pf": 0.0,
        "track_cov_irreparable_lost": 0.0,
        "pairs_pre_dca_evaluated": 0.0,
        "pairs_kalman_fit_failed": 0.0,
    }


_CPP_LOADER_READY = False


def _ensure_cpp_bulk_loader(ROOT: Any) -> None:
    global _CPP_LOADER_READY
    if _CPP_LOADER_READY:
        return
    ROOT.gInterpreter.Declare(
        r"""
        #ifndef DISPLACED_PILOT_BULK_LOADER_H
        #define DISPLACED_PILOT_BULK_LOADER_H
        #include <cstdint>
        #include <stdexcept>
        #include <string>
        #include <vector>
        #include "TTree.h"

        namespace pilot_io {
        struct FlatCandBuffers {
          std::vector<int64_t> event_idx;
          std::vector<std::vector<int32_t>> i32_cols;
          std::vector<std::vector<uint8_t>> u8_cols;
          std::vector<std::vector<float>> f32_cols;
        };

        inline void load_cand_vectors(
            TTree* tree,
            const std::vector<std::string>& i32_names,
            const std::vector<std::string>& bool_names,
            const std::vector<std::string>& f32_names,
            FlatCandBuffers& out) {
          const Long64_t n = tree->GetEntries();
          out.event_idx.clear();
          out.i32_cols.assign(i32_names.size(), {});
          out.u8_cols.assign(bool_names.size(), {});
          out.f32_cols.assign(f32_names.size(), {});

          std::vector<std::vector<int>*> p_i32(i32_names.size(), nullptr);
          std::vector<std::vector<bool>*> p_b(bool_names.size(), nullptr);
          std::vector<std::vector<float>*> p_f(f32_names.size(), nullptr);

          tree->SetBranchStatus("*", 0);
          for (size_t j = 0; j < i32_names.size(); ++j) {
            tree->SetBranchStatus(i32_names[j].c_str(), 1);
            tree->SetBranchAddress(i32_names[j].c_str(), &p_i32[j]);
          }
          for (size_t j = 0; j < bool_names.size(); ++j) {
            tree->SetBranchStatus(bool_names[j].c_str(), 1);
            tree->SetBranchAddress(bool_names[j].c_str(), &p_b[j]);
          }
          for (size_t j = 0; j < f32_names.size(); ++j) {
            tree->SetBranchStatus(f32_names[j].c_str(), 1);
            tree->SetBranchAddress(f32_names[j].c_str(), &p_f[j]);
          }

          for (Long64_t e = 0; e < n; ++e) {
            tree->GetEntry(e);
            const size_t nc = p_i32[0]->size();
            out.event_idx.insert(out.event_idx.end(), nc, static_cast<int64_t>(e));
            for (size_t j = 0; j < i32_names.size(); ++j) {
              if (p_i32[j]->size() != nc) throw std::runtime_error("Mismatched int vector branch length: " + i32_names[j]);
              out.i32_cols[j].insert(out.i32_cols[j].end(), p_i32[j]->begin(), p_i32[j]->end());
            }
            for (size_t j = 0; j < bool_names.size(); ++j) {
              if (p_b[j]->size() != nc) throw std::runtime_error("Mismatched bool vector branch length: " + bool_names[j]);
              auto& dst = out.u8_cols[j];
              const auto& src = *p_b[j];
              const size_t old_sz = dst.size();
              dst.resize(old_sz + nc);
              for (size_t k = 0; k < nc; ++k) dst[old_sz + k] = src[k] ? 1 : 0;
            }
            for (size_t j = 0; j < f32_names.size(); ++j) {
              if (p_f[j]->size() != nc) throw std::runtime_error("Mismatched float vector branch length: " + f32_names[j]);
              out.f32_cols[j].insert(out.f32_cols[j].end(), p_f[j]->begin(), p_f[j]->end());
            }
          }
          tree->ResetBranchAddresses();
          tree->SetBranchStatus("*", 1);
        }
        }
        #endif
        """
    )
    _CPP_LOADER_READY = True


def _dedup_run_lumi_pairs(pairs: np.ndarray) -> np.ndarray:
    arr = np.asarray(pairs, dtype=np.uint32)
    if arr.size == 0:
        return np.zeros((0, 2), dtype=np.uint32)
    arr = arr.reshape(-1, 2)
    keys = (arr[:, 0].astype(np.uint64) << 32) | arr[:, 1].astype(np.uint64)
    _, idx = np.unique(keys, return_index=True)
    return arr[np.sort(idx)]


@dataclass
class PilotSampleData:
    """Two-table compact representation with strict per-column dtypes and pre-trigger VisitedLumis."""

    is_mc: bool
    n_processed_raw: float
    gen_sumw: float
    gen_sumw2: float
    fast_filter_audit_all: float
    fast_filter_audit_passed: float
    file_size_bytes: int
    events: dict[str, np.ndarray]
    candidates: dict[str, np.ndarray]
    pf_identity_audit: dict[str, float] = field(default_factory=default_pf_identity_audit)
    event_audit: dict[str, float] = field(default_factory=default_event_audit)
    vtx_pair_audit: dict[str, float] = field(default_factory=default_vtx_pair_audit)
    visited_lumis: np.ndarray = field(default_factory=lambda: np.zeros((0, 2), dtype=np.uint32))


def coerce_pilot_sample_dtypes(sample: PilotSampleData) -> PilotSampleData:
    """Guarantee exact schema dtypes on both populated and empty arrays without fabricating VisitedLumis."""
    ev_typed = {k: np.asarray(sample.events[k], dtype=event_col_dtype(k)) for k in EVENT_COLS}
    cand_typed = {k: np.asarray(sample.candidates[k], dtype=cand_col_dtype(k)) for k in CAND_COLS}
    vis_l = _dedup_run_lumi_pairs(sample.visited_lumis)
    return PilotSampleData(
        is_mc=sample.is_mc,
        n_processed_raw=float(sample.n_processed_raw),
        gen_sumw=float(sample.gen_sumw),
        gen_sumw2=float(sample.gen_sumw2),
        fast_filter_audit_all=float(sample.fast_filter_audit_all),
        fast_filter_audit_passed=float(sample.fast_filter_audit_passed),
        file_size_bytes=int(sample.file_size_bytes),
        events=ev_typed,
        candidates=cand_typed,
        pf_identity_audit=dict(sample.pf_identity_audit),
        event_audit=dict(sample.event_audit),
        vtx_pair_audit=dict(sample.vtx_pair_audit),
        visited_lumis=vis_l,
    )


def validate_shard_engineering_integrity(sample: PilotSampleData, shard_label: str = "shard") -> dict[str, Any]:
    """Verify per-shard detector product availability, finite nonnegative counters, VisitedLumis, and monotonicity.

    Closes GPT v6 Blocker #3 & audit-consistency findings:
      - Rejects NaN, Inf, or negative values in any scalar or histogram bin (`float(NaN) > 0` loophole closed).
      - Requires populated positive `(run, lumi)` `visited_lumis` whenever `n_processed_raw > 0`, and verifies
        every selected `Events` `(run, lumi)` belongs to `visited_lumis`.
      - Enforces stage monotonicity (`hlt_passed <= raw_events_visited`, `n_selected_z <= hlt_passed`,
        `met_genuine_veto <= hlt_passed`, `eligible_jet30_seen <= n_selected_z`, `sum_attempted <= pairs_pre_dca`).
      - Rejects ANY corrupt non-sentinel BvsAll score (`upart_bvsall_score_invalid > 0`) as well as 100%-sentinel shards.
    """
    ea = sample.event_audit
    pa = sample.pf_identity_audit
    va = sample.vtx_pair_audit
    failures: list[str] = []

    scalar_checks = [
        ("n_processed_raw", float(sample.n_processed_raw)),
        ("fast_filter_audit_all", float(sample.fast_filter_audit_all)),
        ("fast_filter_audit_passed", float(sample.fast_filter_audit_passed)),
    ]
    for sc_name, sc_val in scalar_checks:
        if (not math.isfinite(sc_val)) or sc_val < -1e-9:
            failures.append(f"nonfinite_or_negative_scalar:{sc_name}={sc_val}")
    if sample.is_mc and ((not math.isfinite(float(sample.gen_sumw))) or (not math.isfinite(float(sample.gen_sumw2))) or float(sample.gen_sumw2) <= 0.0):
        failures.append(f"invalid_mc_gen_sums(sumw={sample.gen_sumw},sumw2={sample.gen_sumw2})")

    for dict_name, d_obj in (("event_audit", ea), ("pf_identity_audit", pa), ("vtx_pair_audit", va)):
        for k, raw_v in d_obj.items():
            v = float(raw_v)
            if (not math.isfinite(v)) or v < -1e-9:
                failures.append(f"nonfinite_or_negative_{dict_name}:{k}={raw_v}")

    if failures:
        return {
            "shard_label": shard_label,
            "is_mc": bool(sample.is_mc),
            "engineering_ok": False,
            "failures": failures,
            "file_size_bytes": int(sample.file_size_bytes),
            "n_processed_raw": float(sample.n_processed_raw) if math.isfinite(float(sample.n_processed_raw)) else -1.0,
            "n_visited_lumis": int(len(sample.visited_lumis)),
            "n_selected_z_events": int(len(sample.events["run"])),
            "n_v0_candidates": int(len(sample.candidates["event_idx"])),
            "event_audit": dict(ea),
            "pf_identity_audit": dict(pa),
            "vtx_pair_audit": dict(va),
        }

    raw_vis = float(ea.get("raw_events_visited", 0.0))
    n_proc = float(sample.n_processed_raw)
    if n_proc <= 0.0 or raw_vis <= 0.0:
        failures.append(f"zero_visited_events(n_processed_raw={n_proc},raw_events_visited={raw_vis})")
    elif abs(raw_vis - n_proc) > max(0.05, 1e-5 * n_proc):
        failures.append(f"raw_visit_mismatch(n_processed_raw={n_proc},raw_events_visited={raw_vis})")

    vis = _dedup_run_lumi_pairs(sample.visited_lumis)
    n_sel_z = int(len(sample.events["run"]))
    if n_proc > 0.0 and len(vis) == 0:
        failures.append("empty_visited_lumis_with_positive_raw_visits")
    if len(vis) > 0 and (np.any(vis[:, 0] == 0) or np.any(vis[:, 1] == 0)):
        failures.append("invalid_zero_run_or_lumi_in_visited_lumis")
    if n_sel_z > 0:
        ev_rl = _dedup_run_lumi_pairs(np.column_stack([sample.events["run"], sample.events["lumi"]]))
        vis_keys = (vis[:, 0].astype(np.uint64) << 32) | vis[:, 1].astype(np.uint64) if len(vis) > 0 else np.zeros(0, dtype=np.uint64)
        ev_keys = (ev_rl[:, 0].astype(np.uint64) << 32) | ev_rl[:, 1].astype(np.uint64)
        if not np.all(np.isin(ev_keys, vis_keys)):
            failures.append("selected_events_run_lumi_not_subset_of_visited_lumis")

    for miss_key in (
        "hlt_product_missing",
        "hlt_menu_missing_all_configured_paths",
        "met_product_missing",
        "met_flag_missing",
        "upart_bvsall_label_missing",
        "upart_bvsall_score_invalid",
    ):
        if float(ea.get(miss_key, 0.0)) > 0.0:
            failures.append(f"{miss_key}={ea[miss_key]:.0f}")

    hlt_pass = float(ea.get("hlt_passed", 0.0))
    met_veto = float(ea.get("met_genuine_veto", 0.0))
    tight_z = float(ea.get("tight_zmumu_passed", 0.0))
    elig_j30 = float(ea.get("eligible_jet30_seen", 0.0))
    upart_veto = float(ea.get("upart_bvsall_genuine_veto", 0.0))

    if hlt_pass > raw_vis + 1e-6:
        failures.append(f"monotonicity_violation:hlt_passed({hlt_pass:.0f})>raw_events_visited({raw_vis:.0f})")
    if float(n_sel_z) > hlt_pass + 1e-6:
        failures.append(f"monotonicity_violation:selected_z({n_sel_z})>hlt_passed({hlt_pass:.0f})")
    if met_veto > hlt_pass + 1e-6:
        failures.append(f"monotonicity_violation:met_genuine_veto({met_veto:.0f})>hlt_passed({hlt_pass:.0f})")
    if tight_z > float(n_sel_z) + 1e-6:
        failures.append(f"monotonicity_violation:tight_zmumu_passed({tight_z:.0f})>selected_z({n_sel_z})")
    if elig_j30 > float(n_sel_z) + 1e-6:
        failures.append(f"monotonicity_violation:eligible_jet30_seen({elig_j30:.0f})>selected_z({n_sel_z})")
    if upart_veto > elig_j30 + 1e-6:
        failures.append(f"monotonicity_violation:upart_bvsall_genuine_veto({upart_veto:.0f})>eligible_jet30_seen({elig_j30:.0f})")

    if elig_j30 > 0.0 and n_sel_z > 0:
        has_j30_ev = sample.events["nSelJets30"] > 0
        if np.any(has_j30_ev) and int(np.sum(sample.events["btagUParTAvailable"][has_j30_ev])) == 0:
            failures.append(f"all_eligible_jet30_events_unavailable_or_sentinel({int(np.sum(has_j30_ev))})")

    if float(sample.fast_filter_audit_passed) > float(sample.fast_filter_audit_all) + 1e-6:
        failures.append(
            f"fast_filter_passed_exceeds_all({sample.fast_filter_audit_passed:.0f}>{sample.fast_filter_audit_all:.0f})"
        )

    pf_tot = float(pa.get("total_seljet_daughter_links", 0.0))
    pf_part = (
        float(pa.get("resolved_packed_pf", 0.0))
        + float(pa.get("resolved_lost_tracks", 0.0))
        + float(pa.get("unresolved_or_other_product", 0.0))
    )
    if abs(pf_tot - pf_part) > 0.05:
        failures.append(f"pf_identity_partition_mismatch(total={pf_tot},sum_bins2_4={pf_part})")
    if pf_tot > 0.0 and float(pa.get("unresolved_or_other_product", 0.0)) > 0.0:
        failures.append(f"unresolved_daughterPtr_links={pa['unresolved_or_other_product']:.0f}")

    lost_pre = float(va.get("pool_lost_tracks_pre_dedup", 0.0))
    lost_clone = float(va.get("pool_lost_tracks_removed_pf_clone", 0.0))
    if lost_clone > lost_pre + 1e-6:
        failures.append(f"lost_clones_exceed_pre_dedup({lost_clone:.0f}>{lost_pre:.0f})")

    tot_att = 0.0
    tot_acc = 0.0
    for tag in ("pf_pf", "pf_lost", "lost_lost"):
        att = float(va.get(f"pairs_{tag}_attempted", 0.0))
        acc = float(va.get(f"pairs_{tag}_accepted", 0.0))
        tot_att += att
        tot_acc += acc
        if acc > att + 1e-6:
            failures.append(f"accepted_exceeds_attempted_{tag}({acc:.0f}>{att:.0f})")

    pre_dca = float(va.get("pairs_pre_dca_evaluated", 0.0))
    kf_fail = float(va.get("pairs_kalman_fit_failed", 0.0))
    if pre_dca > 0.0 and tot_att > pre_dca + 1e-6:
        failures.append(f"post_dca_attempted_exceeds_pre_dca({tot_att:.0f}>{pre_dca:.0f})")
    if kf_fail > (tot_att - tot_acc) + 1e-6:
        failures.append(f"kalman_failed_exceeds_rejected_attempts({kf_fail:.0f}>{(tot_att - tot_acc):.0f})")

    return {
        "shard_label": shard_label,
        "is_mc": bool(sample.is_mc),
        "engineering_ok": len(failures) == 0,
        "failures": failures,
        "file_size_bytes": int(sample.file_size_bytes),
        "n_processed_raw": n_proc,
        "n_visited_lumis": int(len(vis)),
        "n_selected_z_events": n_sel_z,
        "n_v0_candidates": int(len(sample.candidates["event_idx"])),
        "event_audit": dict(ea),
        "pf_identity_audit": dict(pa),
        "vtx_pair_audit": dict(va),
    }


def filter_pilot_sample_by_events(sample: PilotSampleData, ev_mask: np.ndarray) -> PilotSampleData:
    """Keep baseline Z events where ev_mask is True and remap linked candidate event_idx pointers."""
    ev_mask = np.asarray(ev_mask, dtype=bool)
    old_to_new = np.full(len(ev_mask), -1, dtype=np.int64)
    old_to_new[ev_mask] = np.arange(int(np.sum(ev_mask)), dtype=np.int64)
    new_events = {k: np.asarray(v[ev_mask], dtype=event_col_dtype(k)) for k, v in sample.events.items()}
    cand = sample.candidates
    if len(cand["event_idx"]) > 0:
        new_eidx = old_to_new[cand["event_idx"]]
        keep_c = new_eidx >= 0
        new_cands = {k: np.asarray(v[keep_c], dtype=cand_col_dtype(k)) for k, v in cand.items()}
        new_cands["event_idx"] = np.asarray(new_eidx[keep_c], dtype=np.int64)
    else:
        new_cands = {k: np.zeros(0, dtype=cand_col_dtype(k)) for k in CAND_COLS}

    return PilotSampleData(
        is_mc=sample.is_mc,
        n_processed_raw=sample.n_processed_raw,
        gen_sumw=sample.gen_sumw,
        gen_sumw2=sample.gen_sumw2,
        fast_filter_audit_all=sample.fast_filter_audit_all,
        fast_filter_audit_passed=sample.fast_filter_audit_passed,
        file_size_bytes=sample.file_size_bytes,
        events=new_events,
        candidates=new_cands,
        pf_identity_audit=dict(sample.pf_identity_audit),
        event_audit=dict(sample.event_audit),
        vtx_pair_audit=dict(sample.vtx_pair_audit),
        visited_lumis=sample.visited_lumis.copy(),
    )


def filter_pilot_sample_by_golden_json(
    sample: PilotSampleData,
    golden_json_path: str | Path,
) -> tuple[PilotSampleData, int, int]:
    """Filter data events AND VisitedLumis against CMS Golden JSON.

    Returns `(filtered_sample, certified_input_lumis, certified_selected_z_lumis)` so a genuine
    0-Z shard with valid certified input exposure is distinguished from an uncertified run/lumi!
    """
    from .dedup_and_weights import apply_golden_json_mask

    keep_ev, n_z_lumis = apply_golden_json_mask(sample.events["run"], sample.events["lumi"], golden_json_path)
    vis = _dedup_run_lumi_pairs(sample.visited_lumis)
    if len(vis) > 0:
        keep_vis, n_in_lumis = apply_golden_json_mask(vis[:, 0], vis[:, 1], golden_json_path)
        vis_cert = vis[keep_vis]
    else:
        n_in_lumis = 0
        vis_cert = np.zeros((0, 2), dtype=np.uint32)

    filtered = filter_pilot_sample_by_events(sample, keep_ev)
    filtered.visited_lumis = vis_cert
    return filtered, n_in_lumis, n_z_lumis


def deduplicate_pilot_sample(sample: PilotSampleData, stream_priority: np.ndarray | None = None) -> PilotSampleData:
    """Deduplicate baseline Z events by (run, lumi, event) first, then remap linked V0 candidates."""
    from .dedup_and_weights import deduplicate_muon_streams

    ev = sample.events
    keep_ev = deduplicate_muon_streams(ev["run"], ev["lumi"], ev["event"], stream_priority=stream_priority)
    return filter_pilot_sample_by_events(sample, keep_ev)


def _sum_audit_dicts(dicts: list[dict[str, float]], template: dict[str, float]) -> dict[str, float]:
    out = dict(template)
    for d in dicts:
        for k in out:
            out[k] += float(d.get(k, 0.0))
    return out


def merge_and_deduplicate_streams(
    samples: list[PilotSampleData],
    stream_priorities: list[int] | None = None,
) -> PilotSampleData:
    """Concatenate overlapping Muon0 / Muon1 shards preserving exact dtypes and deduplicating VisitedLumis."""
    if not samples:
        raise ValueError("samples list must be non-empty.")
    typed_samples = [coerce_pilot_sample_dtypes(s) for s in samples]
    if len(typed_samples) == 1:
        return deduplicate_pilot_sample(typed_samples[0])

    prios = stream_priorities if stream_priorities is not None else list(range(len(typed_samples)))
    ev_merged: dict[str, list[np.ndarray]] = {k: [] for k in EVENT_COLS}
    cand_merged: dict[str, list[np.ndarray]] = {k: [] for k in CAND_COLS}
    prio_chunks: list[np.ndarray] = []
    vis_chunks: list[np.ndarray] = []

    ev_offset = 0
    for s, pr in zip(typed_samples, prios):
        n_ev = len(s.events["run"])
        for k in EVENT_COLS:
            ev_merged[k].append(s.events[k])
        prio_chunks.append(np.full(n_ev, pr, dtype=np.int32))
        for k in CAND_COLS:
            arr = s.candidates[k]
            cand_merged[k].append((arr + ev_offset) if k == "event_idx" else arr)
        if len(s.visited_lumis) > 0:
            vis_chunks.append(s.visited_lumis)
        ev_offset += n_ev

    vis_all = _dedup_run_lumi_pairs(np.vstack(vis_chunks)) if vis_chunks else np.zeros((0, 2), dtype=np.uint32)
    combined = PilotSampleData(
        is_mc=typed_samples[0].is_mc,
        n_processed_raw=sum(s.n_processed_raw for s in typed_samples),
        gen_sumw=sum(s.gen_sumw for s in typed_samples) if typed_samples[0].is_mc else 1.0,
        gen_sumw2=sum(s.gen_sumw2 for s in typed_samples) if typed_samples[0].is_mc else 1.0,
        fast_filter_audit_all=sum(s.fast_filter_audit_all for s in typed_samples),
        fast_filter_audit_passed=sum(s.fast_filter_audit_passed for s in typed_samples),
        file_size_bytes=sum(s.file_size_bytes for s in typed_samples),
        events={k: np.concatenate(v).astype(event_col_dtype(k), copy=False) for k, v in ev_merged.items()},
        candidates={k: np.concatenate(v).astype(cand_col_dtype(k), copy=False) for k, v in cand_merged.items()},
        pf_identity_audit=_sum_audit_dicts([s.pf_identity_audit for s in typed_samples], default_pf_identity_audit()),
        event_audit=_sum_audit_dicts([s.event_audit for s in typed_samples], default_event_audit()),
        vtx_pair_audit=_sum_audit_dicts([s.vtx_pair_audit for s in typed_samples], default_vtx_pair_audit()),
        visited_lumis=vis_all,
    )
    return deduplicate_pilot_sample(combined, stream_priority=np.concatenate(prio_chunks))


def write_pilot_ntuple_root(sample: PilotSampleData, root_path: str | Path) -> int:
    """Write PilotSampleData to a compressed ROOT file with exact 1:1 parity to DisplacedK0sBJetAnalyzer (v6)."""
    import ROOT  # type: ignore

    sample = coerce_pilot_sample_dtypes(sample)
    p = Path(root_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    f = ROOT.TFile.Open(str(p), "RECREATE", "", 207)
    if not f or f.IsZombie():
        raise OSError(f"Failed to create ROOT file: {p}")

    d = f.mkdir("ntuplizer")
    d.cd()

    h_cf = ROOT.TH1D("h_cutflow", "Pilot Cutflow", 8, 0.5, 8.5)
    h_cf.SetBinContent(1, float(sample.gen_sumw if sample.is_mc else sample.n_processed_raw))
    h_cf.Write()

    h_sw = ROOT.TH1D("h_genEventSumw", "Pre-filter MC generator weight sums", 3, 0.0, 3.0)
    if sample.is_mc:
        h_sw.SetBinContent(1, float(sample.n_processed_raw))
        h_sw.SetBinContent(2, float(sample.gen_sumw))
        h_sw.SetBinContent(3, float(sample.gen_sumw2))
    h_sw.Write()

    ev_keys = list(default_event_audit().keys())
    h_ev = ROOT.TH1D("h_eventAudit", "Unweighted Event & Missing-Input Audit", len(ev_keys), 0.0, float(len(ev_keys)))
    for idx_b, key_b in enumerate(ev_keys, 1):
        h_ev.SetBinContent(idx_b, float(sample.event_audit.get(key_b, 0.0)))
    h_ev.Write()

    h_ff = ROOT.TH1D("h_fastFilterAudit", "FastCircle Audit", 2, 0.0, 2.0)
    h_ff.SetBinContent(1, float(sample.fast_filter_audit_all))
    h_ff.SetBinContent(2, float(sample.fast_filter_audit_passed))
    h_ff.Write()

    pf_keys = list(default_pf_identity_audit().keys())
    h_pf = ROOT.TH1D("h_pfIdentityAudit", "Jet daughterPtr EDM Identity Audit", len(pf_keys), 0.0, float(len(pf_keys)))
    for idx_b, key_b in enumerate(pf_keys, 1):
        h_pf.SetBinContent(idx_b, float(sample.pf_identity_audit.get(key_b, 0.0)))
    h_pf.Write()

    vp_keys = list(default_vtx_pair_audit().keys())
    h_vp = ROOT.TH1D("h_vtxPairAudit", "Pool Dedup, Cov Repair & V0 Fit Audit", len(vp_keys), 0.0, float(len(vp_keys)))
    for idx_b, key_b in enumerate(vp_keys, 1):
        h_vp.SetBinContent(idx_b, float(sample.vtx_pair_audit.get(key_b, 0.0)))
    h_vp.Write()

    t_lum = ROOT.TTree("VisitedLumis", "Distinct input (run, luminosityBlock) pairs visited before triggers")
    v_run = array.array("I", [0])
    v_lum = array.array("I", [0])
    t_lum.Branch("run", v_run, "run/i")
    t_lum.Branch("luminosityBlock", v_lum, "luminosityBlock/i")
    for r_val, l_val in sample.visited_lumis:
        v_run[0] = int(r_val)
        v_lum[0] = int(l_val)
        t_lum.Fill()
    t_lum.Write()

    t = ROOT.TTree("Events", "Compact Z->mumu pilot events and V0 candidates")
    ev_specs = [
        ("run", "run", "I", "run/i"),
        ("lumi", "luminosityBlock", "I", "luminosityBlock/i"),
        ("event", "event", "Q", "event/l"),
        ("nPV", "nPV", "i", "nPV/I"),
        ("puTrueInt", "puTrueInt", "f", "puTrueInt/F"),
        ("genWeight", "genWeight", "f", "genWeight/F"),
        ("hltMask", "hltMask", "I", "hltMask/i"),
        ("metFiltersAllPresent", "metFiltersAllPresent", "B", "metFiltersAllPresent/O"),
        ("passMetFilters", "passMetFilters", "B", "passMetFilters/O"),
        ("passTightZWindow10", "passTightZWindow10", "B", "passTightZWindow10/O"),
        ("bothMuonsTight", "bothMuonsTight", "B", "bothMuonsTight/O"),
        ("btagUParTAvailable", "btagUParTAvailable", "B", "btagUParTAvailable/O"),
        ("btagDeepJetAvailable", "btagDeepJetAvailable", "B", "btagDeepJetAvailable/O"),
        ("passUParTBVeto", "passUParTBVeto", "B", "passUParTBVeto/O"),
        ("passDeepJetBVeto", "passDeepJetBVeto", "B", "passDeepJetBVeto/O"),
        ("nSelJets30", "nSelJets30", "i", "nSelJets30/I"),
        ("diMuMass", "diMuMass", "f", "diMuMass/F"),
        ("diMuPt", "diMuPt", "f", "diMuPt/F"),
        ("mu1Pt", "mu1Pt", "f", "mu1Pt/F"),
        ("mu1Eta", "mu1Eta", "f", "mu1Eta/F"),
        ("mu2Pt", "mu2Pt", "f", "mu2Pt/F"),
        ("mu2Eta", "mu2Eta", "f", "mu2Eta/F"),
    ]
    ev_arrs: dict[str, tuple[str, Any]] = {}
    for py_col, br_name, tc, leaf in ev_specs:
        arr_obj = array.array(tc, [0 if tc != "f" else 0.0])
        t.Branch(br_name, arr_obj, leaf)
        ev_arrs[py_col] = (tc, arr_obj)

    vecs: dict[str, Any] = {}
    for col in CAND_COLS[1:]:
        if col.startswith(_BOOL_CAND_PREFIXES):
            vecs[col] = ROOT.std.vector("bool")()
        elif col in _INT_CAND_COLS:
            vecs[col] = ROOT.std.vector("int")()
        else:
            vecs[col] = ROOT.std.vector("float")()
        t.Branch(col, vecs[col])

    ev = sample.events
    cand = sample.candidates
    n_ev = len(ev["run"])
    eidx = cand["event_idx"]
    order_c = np.argsort(eidx, kind="mergesort") if len(eidx) else np.zeros(0, dtype=np.int64)
    sorted_eidx = eidx[order_c] if len(eidx) else np.zeros(0, dtype=np.int64)
    starts = np.searchsorted(sorted_eidx, np.arange(n_ev), side="left")
    ends = np.searchsorted(sorted_eidx, np.arange(n_ev), side="right")

    for i in range(n_ev):
        for py_col, (tc, arr_obj) in ev_arrs.items():
            v = ev[py_col][i]
            arr_obj[0] = float(v) if tc == "f" else (int(bool(v)) if tc == "B" else int(v))

        for vec in vecs.values():
            vec.clear()

        for c_pos in range(int(starts[i]), int(ends[i])):
            ic = int(order_c[c_pos])
            for col, vec in vecs.items():
                val = cand[col][ic]
                if col.startswith(_BOOL_CAND_PREFIXES):
                    vec.push_back(bool(val))
                elif col in _INT_CAND_COLS:
                    vec.push_back(int(val))
                else:
                    vec.push_back(float(val))
        t.Fill()

    t.Write()
    f.Close()
    return p.stat().st_size


def load_pilot_ntuple_root(
    root_path: str | Path,
    is_mc: bool = False,
    require_v6_audits: bool = True,
) -> PilotSampleData:
    """Read compact Z events + V0 candidates + VisitedLumis with strict v6 audit histogram validation."""
    import ROOT  # type: ignore

    p = Path(root_path)
    if not p.exists():
        raise FileNotFoundError(f"ROOT file not found: {p}")
    size_bytes = p.stat().st_size

    f = ROOT.TFile.Open(str(p), "READ")
    if not f or f.IsZombie():
        raise OSError(f"Failed to open ROOT file: {p}")

    try:
        has_dir_tree = bool(f.Get("ntuplizer/Events"))
        has_top_tree = bool(f.Get("Events"))
        if not has_dir_tree and not has_top_tree:
            raise KeyError(f"Missing required TTree 'ntuplizer/Events' (or 'Events') in {p}")
        prefix = "ntuplizer/" if has_dir_tree else ""

        h_cf = f.Get(f"{prefix}h_cutflow")
        if not h_cf:
            raise KeyError(f"Missing required histogram '{prefix}h_cutflow' in {p}")

        h_sw = f.Get(f"{prefix}h_genEventSumw")
        if is_mc:
            if not h_sw or h_sw.GetNbinsX() < 3:
                raise KeyError(f"Missing or truncated MC histogram '{prefix}h_genEventSumw' in {p}")
            n_proc = float(h_sw.GetBinContent(1))
            gen_sumw = float(h_sw.GetBinContent(2))
            gen_sumw2 = float(h_sw.GetBinContent(3))
        else:
            n_proc = float(h_cf.GetBinContent(1))
            gen_sumw = 1.0
            gen_sumw2 = 1.0

        h_ff = f.Get(f"{prefix}h_fastFilterAudit")
        ff_all = float(h_ff.GetBinContent(1)) if h_ff else 0.0
        ff_pass = float(h_ff.GetBinContent(2)) if h_ff else 0.0

        pf_audit = default_pf_identity_audit()
        h_pf = f.Get(f"{prefix}h_pfIdentityAudit")
        if require_v6_audits and (not h_pf or h_pf.GetNbinsX() < len(pf_audit)):
            raise KeyError(
                f"Missing or legacy '{prefix}h_pfIdentityAudit' in {p} "
                f"(expected >= {len(pf_audit)} bins)."
            )
        if h_pf:
            for idx_b, key_b in enumerate(pf_audit.keys(), 1):
                if idx_b <= h_pf.GetNbinsX():
                    pf_audit[key_b] = float(h_pf.GetBinContent(idx_b))

        ev_audit = default_event_audit()
        h_ev = f.Get(f"{prefix}h_eventAudit")
        if require_v6_audits and (not h_ev or h_ev.GetNbinsX() < len(ev_audit)):
            raise KeyError(
                f"Missing or legacy '{prefix}h_eventAudit' in {p} "
                f"(expected >= {len(ev_audit)} bins)."
            )
        if h_ev:
            for idx_b, key_b in enumerate(ev_audit.keys(), 1):
                if idx_b <= h_ev.GetNbinsX():
                    ev_audit[key_b] = float(h_ev.GetBinContent(idx_b))

        vp_audit = default_vtx_pair_audit()
        h_vp = f.Get(f"{prefix}h_vtxPairAudit")
        if require_v6_audits and (not h_vp or h_vp.GetNbinsX() < len(vp_audit)):
            raise KeyError(
                f"Missing or legacy '{prefix}h_vtxPairAudit' in {p} "
                f"(expected >= {len(vp_audit)} bins)."
            )
        if h_vp:
            for idx_b, key_b in enumerate(vp_audit.keys(), 1):
                if idx_b <= h_vp.GetNbinsX():
                    vp_audit[key_b] = float(h_vp.GetBinContent(idx_b))

        t_lum = f.Get(f"{prefix}VisitedLumis")
        if require_v6_audits and not t_lum:
            raise KeyError(f"Missing required pre-trigger lumi inventory TTree '{prefix}VisitedLumis' in {p}")

        tree = f.Get(f"{prefix}Events")
        ev_branch_map = {k: ("luminosityBlock" if k == "lumi" else k) for k in EVENT_COLS}
        for br_name in list(ev_branch_map.values()) + list(CAND_COLS[1:]):
            if not tree.GetBranch(br_name):
                raise KeyError(f"Missing required TTree branch '{br_name}' in {p}")

        n_entries = int(tree.GetEntries())
        used_fast_cpp = False
        if n_entries >= 500:
            _ensure_cpp_bulk_loader(ROOT)
            if t_lum and int(t_lum.GetEntries()) > 0:
                lum_raw = ROOT.RDataFrame(t_lum).AsNumpy(["run", "luminosityBlock"])
                vis_np = _dedup_run_lumi_pairs(np.column_stack([lum_raw["run"], lum_raw["luminosityBlock"]]))
            else:
                vis_np = np.zeros((0, 2), dtype=np.uint32)

            ev_raw = ROOT.RDataFrame(tree).AsNumpy(list(ev_branch_map.values()))
            events_np = {
                py_col: np.asarray(ev_raw[br_name], dtype=event_col_dtype(py_col))
                for py_col, br_name in ev_branch_map.items()
            }

            i32_cols = [c for c in CAND_COLS[1:] if (not c.startswith(_BOOL_CAND_PREFIXES)) and (c in _INT_CAND_COLS)]
            bool_cols = [c for c in CAND_COLS[1:] if c.startswith(_BOOL_CAND_PREFIXES)]
            f32_cols = [c for c in CAND_COLS[1:] if (not c.startswith(_BOOL_CAND_PREFIXES)) and (c not in _INT_CAND_COLS)]

            v_i32 = ROOT.std.vector("string")(i32_cols)
            v_b = ROOT.std.vector("string")(bool_cols)
            v_f = ROOT.std.vector("string")(f32_cols)
            cbuf = ROOT.pilot_io.FlatCandBuffers()
            try:
                ROOT.pilot_io.load_cand_vectors(tree, v_i32, v_b, v_f, cbuf)
            except Exception as exc:
                raise ValueError(str(exc)) from exc

            cands_np = {"event_idx": np.asarray(cbuf.event_idx, dtype=np.int64).copy()}
            for j, c_name in enumerate(i32_cols):
                cands_np[c_name] = np.asarray(cbuf.i32_cols[j], dtype=np.int32).copy()
            for j, c_name in enumerate(bool_cols):
                cands_np[c_name] = np.asarray(cbuf.u8_cols[j], dtype=np.uint8).astype(bool)
            for j, c_name in enumerate(f32_cols):
                cands_np[c_name] = np.asarray(cbuf.f32_cols[j], dtype=np.float32).copy()
            cands_np = {col: cands_np[col] for col in CAND_COLS}
            used_fast_cpp = True

        if not used_fast_cpp:
            vis_pairs: list[tuple[int, int]] = []
            if t_lum:
                for lrow in t_lum:
                    vis_pairs.append((int(lrow.run), int(lrow.luminosityBlock)))

            ev_buf: dict[str, list[Any]] = {k: [] for k in EVENT_COLS}
            cand_buf: dict[str, list[Any]] = {k: [] for k in CAND_COLS}

            ev_int_cols = _UINT32_EVENT_COLS | _UINT64_EVENT_COLS | _INT32_EVENT_COLS
            for eidx, row in enumerate(tree):
                for py_col, br_name in ev_branch_map.items():
                    raw_v = getattr(row, br_name)
                    if py_col in _BOOL_EVENT_COLS:
                        ev_buf[py_col].append(bool(raw_v))
                    elif py_col in ev_int_cols:
                        ev_buf[py_col].append(int(raw_v))
                    else:
                        ev_buf[py_col].append(float(raw_v))

                nc = len(row.v0_type)
                cand_vecs = {}
                for col in CAND_COLS[1:]:
                    v_obj = getattr(row, col)
                    if len(v_obj) != nc:
                        raise ValueError(
                            f"Mismatched candidate vector length for branch '{col}' at event {eidx}: "
                            f"expected {nc}, got {len(v_obj)}"
                        )
                    cand_vecs[col] = v_obj

                for ic in range(nc):
                    cand_buf["event_idx"].append(eidx)
                    for col in CAND_COLS[1:]:
                        val = cand_vecs[col][ic]
                        if col.startswith(_BOOL_CAND_PREFIXES):
                            cand_buf[col].append(bool(val))
                        elif col in _INT_CAND_COLS:
                            cand_buf[col].append(int(val))
                        else:
                            cand_buf[col].append(float(val))
            events_np = {k: np.asarray(v, dtype=event_col_dtype(k)) for k, v in ev_buf.items()}
            cands_np = {k: np.asarray(v, dtype=cand_col_dtype(k)) for k, v in cand_buf.items()}
            vis_np = _dedup_run_lumi_pairs(np.array(vis_pairs, dtype=np.uint32)) if vis_pairs else np.zeros((0, 2), dtype=np.uint32)
    finally:
        if f and f.IsOpen():
            f.Close()

    return PilotSampleData(
        is_mc=is_mc,
        n_processed_raw=n_proc,
        gen_sumw=gen_sumw,
        gen_sumw2=gen_sumw2,
        fast_filter_audit_all=ff_all,
        fast_filter_audit_passed=ff_pass,
        file_size_bytes=size_bytes,
        events=events_np,
        candidates=cands_np,
        pf_identity_audit=pf_audit,
        event_audit=ev_audit,
        vtx_pair_audit=vp_audit,
        visited_lumis=vis_np,
    )
