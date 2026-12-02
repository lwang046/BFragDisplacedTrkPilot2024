#!/usr/bin/env python3
"""Refactored 2024 Displaced-Pion Bounded Pilot Pipeline (v7 — Post-Independent v6 Audits).

Key guarantees:
  1. Unconditional per-shard engineering preflight BEFORE merging (`validate_shard_engineering_integrity`):
     missing HLT, missing configured HLT menu paths, missing MET flags, missing/corrupt BvsAll scores,
     empty `VisitedLumis`, NaN/negative counters, or stage monotonicity violations ALWAYS exit non-zero!
  2. Per-data-shard Golden JSON `VisitedLumis` certification BEFORE stream merging (closing GPT Blocker #3:
     mixed certified Muon0 + uncertified Muon1 or empty-`VisitedLumis` shards exit non-zero immediately).
  3. Consumes optional `--stage0-report` (verifying `stage0_all_ok == True`), requires distinct Muon0, Muon1,
     and DY MC inputs in `real-pilot` (unless `--single-stream-data` is explicitly passed), and uses the
     embedded SHA256-verified `configs/target_tracks_verified_summary.json` when `--target-tracks-csv` is unset.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.efficiency_and_validation import (
    bootstrap_pilot_measurements,
    compute_target_signal_coverage,
    generate_pilot_smoke_samples,
    run_heldout_mc_injection_suite,
)
from src.export import write_pilot_outputs
from src.fitting import fit_k0s_mass_spectrum
from src.plotting import (
    plot_k0s_mass_and_sidebands,
    plot_mc_injection_suite,
    plot_measurement_a_radial,
    plot_measurement_b_retention,
)
from src.preprocess import (
    compute_mc_event_weights,
    filter_pilot_sample_by_golden_json,
    load_pilot_ntuple_root,
    merge_and_deduplicate_streams,
    validate_shard_engineering_integrity,
    write_pilot_ntuple_root,
)
from src.unfolding import (
    audit_probe_momentum_migrations,
    build_daughter_probes,
    evaluate_measurement_a_radial,
    evaluate_measurement_b_1d,
    select_control_k0s_candidates,
)
from src.utils import PilotGrid, load_yaml_config


def build_cutflow_table(
    raw_shards_events: int,
    pre_golden_events: int,
    data_sample: Any,
    mc_sample: Any,
    mc_weights: np.ndarray,
) -> list[dict[str, Any]]:
    """Construct explicit event -> candidate -> daughter probe -> fitted signal cutflow table."""
    ev_d = data_sample.events
    ev_m = mc_sample.events
    n_d_uniq = len(ev_d["run"])
    n_m_uniq = len(ev_m["run"])
    n_d_zero_cand = int(n_d_uniq - len(np.unique(data_sample.candidates["event_idx"])))
    d_ctrl_ev = (
        ev_d["passMetFilters"] & ev_d["metFiltersAllPresent"]
        & ev_d["passTightZWindow10"] & ev_d["bothMuonsTight"] & ev_d["passUParTBVeto"]
    )
    m_ctrl_ev = (
        ev_m["passMetFilters"] & ev_m["metFiltersAllPresent"]
        & ev_m["passTightZWindow10"] & ev_m["bothMuonsTight"] & ev_m["passUParTBVeto"]
    )

    wd_ev = np.ones(n_d_uniq, dtype=np.float64)
    wd_c = wd_ev[data_sample.candidates["event_idx"]] if len(data_sample.candidates["event_idx"]) else np.zeros(0, dtype=np.float64)
    wm_c = mc_weights[mc_sample.candidates["event_idx"]] if len(mc_sample.candidates["event_idx"]) else np.zeros(0, dtype=np.float64)

    d_injet_mask, _ = select_control_k0s_candidates(data_sample, wd_c, region="in_jet")
    m_injet_mask, wm_injet = select_control_k0s_candidates(mc_sample, wm_c, region="in_jet")
    d_out_mask, _ = select_control_k0s_candidates(data_sample, wd_c, region="out_of_jet")
    m_out_mask, wm_out = select_control_k0s_candidates(mc_sample, wm_c, region="out_of_jet")

    fit_d_injet = fit_k0s_mass_spectrum(data_sample.candidates["v0_mass"][d_injet_mask])
    fit_m_injet = fit_k0s_mass_spectrum(mc_sample.candidates["v0_mass"][m_injet_mask], wm_injet)

    probes_d = build_daughter_probes(data_sample, wd_ev, require_partner_pass=False, deduplicate_shared_tracks=True)
    probes_m = build_daughter_probes(mc_sample, mc_weights, require_partner_pass=False, deduplicate_shared_tracks=True)

    zero_mc_idx = np.setdiff1d(np.arange(n_m_uniq), np.unique(mc_sample.candidates["event_idx"]))
    d_sig = round(float(fit_d_injet.n_sig), 2) if np.isfinite(fit_d_injet.n_sig) else None
    m_sig = round(float(fit_m_injet.n_sig), 2) if np.isfinite(fit_m_injet.n_sig) else None

    return [
        {
            "step": "0_sum_of_shard_visited_input_events_pre_dedup",
            "data_count": int(round(data_sample.n_processed_raw)),
            "mc_raw_unweighted_count": int(round(mc_sample.n_processed_raw)),
            "mc_prefilter_gen_sumw": round(float(mc_sample.gen_sumw), 2),
            "mc_shape_norm_sumw": round(float(mc_sample.gen_sumw), 2),
        },
        {
            "step": "1_selected_z_before_stream_dedup",
            "data_count": int(raw_shards_events),
            "mc_raw_unweighted_count": int(n_m_uniq),
            "mc_prefilter_gen_sumw": round(float(mc_sample.gen_sumw), 2),
            "mc_shape_norm_sumw": round(float(np.sum(mc_weights)), 2),
        },
        {
            "step": "2_unique_z_after_stream_dedup",
            "data_count": int(pre_golden_events),
            "mc_raw_unweighted_count": int(n_m_uniq),
            "mc_prefilter_gen_sumw": round(float(mc_sample.gen_sumw), 2),
            "mc_shape_norm_sumw": round(float(np.sum(mc_weights)), 2),
        },
        {
            "step": "2a_certified_unique_z_incl_0cand",
            "data_count": int(n_d_uniq),
            "mc_raw_unweighted_count": int(n_m_uniq),
            "mc_prefilter_gen_sumw": round(float(mc_sample.gen_sumw), 2),
            "mc_shape_norm_sumw": round(float(np.sum(mc_weights)), 2),
        },
        {
            "step": "2b_of_which_zero_v0_z_events",
            "data_count": int(n_d_zero_cand),
            "mc_raw_unweighted_count": int(len(zero_mc_idx)),
            "mc_prefilter_gen_sumw": round(float(mc_sample.gen_sumw), 2),
            "mc_shape_norm_sumw": round(float(np.sum(mc_weights[zero_mc_idx])) if len(zero_mc_idx) else 0.0, 2),
        },
        {
            "step": "3_tight_muons_z10_met_and_upart_bvsall_veto",
            "data_count": int(np.sum(d_ctrl_ev)),
            "mc_raw_unweighted_count": int(np.sum(m_ctrl_ev)),
            "mc_prefilter_gen_sumw": round(float(mc_sample.gen_sumw), 2),
            "mc_shape_norm_sumw": round(float(np.sum(mc_weights[m_ctrl_ev])) if len(m_ctrl_ev) else 0.0, 2),
        },
        {
            "step": "4_lambda_competing_v0_excluded",
            "data_count": int(np.sum(data_sample.candidates["v0_type"] != 1)),
            "mc_raw_unweighted_count": int(np.sum(mc_sample.candidates["v0_type"] != 1)),
            "mc_prefilter_gen_sumw": round(float(mc_sample.gen_sumw), 2),
            "mc_shape_norm_sumw": round(float(np.sum(wm_c[mc_sample.candidates["v0_type"] != 1])) if len(wm_c) else 0.0, 2),
        },
        {
            "step": "5_selected_in_jet_k0s_candidates_arbitrated",
            "data_count": int(np.sum(d_injet_mask)),
            "mc_raw_unweighted_count": int(np.sum(m_injet_mask)),
            "mc_prefilter_gen_sumw": round(float(mc_sample.gen_sumw), 2),
            "mc_shape_norm_sumw": round(float(np.sum(wm_injet)) if len(wm_injet) else 0.0, 2),
        },
        {
            "step": "5a_fitted_in_jet_k0s_signal_yield",
            "data_count": d_sig,
            "mc_raw_unweighted_count": int(np.sum(m_injet_mask)),
            "mc_prefilter_gen_sumw": round(float(mc_sample.gen_sumw), 2),
            "mc_shape_norm_sumw": m_sig,
        },
        {
            "step": "5b_selected_out_of_jet_k0s_candidates",
            "data_count": int(np.sum(d_out_mask)),
            "mc_raw_unweighted_count": int(np.sum(m_out_mask)),
            "mc_prefilter_gen_sumw": round(float(mc_sample.gen_sumw), 2),
            "mc_shape_norm_sumw": round(float(np.sum(wm_out)) if len(wm_out) else 0.0, 2),
        },
        {
            "step": "6_stage_b_arbitrated_loose_probes_pt_raw_gt_1gev_pass",
            "data_count": int(np.sum(probes_d["passed"])),
            "mc_raw_unweighted_count": int(np.sum(probes_m["passed"])),
            "mc_prefilter_gen_sumw": round(float(mc_sample.gen_sumw), 2),
            "mc_shape_norm_sumw": round(float(np.sum(probes_m["weight"][probes_m["passed"]])) if len(probes_m["weight"]) else 0.0, 2),
        },
        {
            "step": "7_stage_b_arbitrated_loose_probes_pt_raw_gt_1gev_fail",
            "data_count": int(np.sum(~probes_d["passed"])),
            "mc_raw_unweighted_count": int(np.sum(~probes_m["passed"])),
            "mc_prefilter_gen_sumw": round(float(mc_sample.gen_sumw), 2),
            "mc_shape_norm_sumw": round(float(np.sum(probes_m["weight"][~probes_m["passed"]])) if len(probes_m["weight"]) else 0.0, 2),
        },
    ]


def compute_disk_and_projection_metrics(
    per_shard_reports: list[dict[str, Any]],
    data_merged_bytes: int,
    mc_root_bytes: int,
    data_sample: Any,
    mc_sample: Any,
    elapsed_seconds: float,
) -> dict[str, Any]:
    """Report observed per-shard ROOT bytes, visited events, selected Zs, and probes directly."""
    n_ev_tot = len(data_sample.events["run"]) + len(mc_sample.events["run"])
    n_cand_tot = len(data_sample.candidates["event_idx"]) + len(mc_sample.candidates["event_idx"])
    tot_bytes = data_merged_bytes + mc_root_bytes
    tot_visited = sum(float(r["n_processed_raw"]) for r in per_shard_reports)
    bytes_per_visited = (tot_bytes / tot_visited) if tot_visited > 0 else np.nan
    bytes_per_z = (tot_bytes / n_ev_tot) if n_ev_tot > 0 else np.nan

    return {
        "observed_per_shard_pre_merge": [
            {
                "shard_label": r["shard_label"],
                "file_size_bytes": r["file_size_bytes"],
                "n_visited_source_events": r["n_processed_raw"],
                "n_visited_lumis": r["n_visited_lumis"],
                "certified_input_lumis": r.get("certified_input_lumis"),
                "certified_selected_z_lumis": r.get("certified_selected_z_lumis"),
                "n_selected_z_events": r["n_selected_z_events"],
                "n_v0_candidates": r["n_v0_candidates"],
                "n_loose_probes_pt_gt_1gev": r.get("n_loose_probes_pt_gt_1gev"),
                "engineering_ok": r["engineering_ok"],
            }
            for r in per_shard_reports
        ],
        "observed_post_dedup_totals": {
            "data_root_bytes": int(data_merged_bytes),
            "mc_root_bytes": int(mc_root_bytes),
            "total_root_bytes": int(tot_bytes),
            "total_visited_source_events_summed_shards": float(tot_visited),
            "total_unique_selected_z_events": int(n_ev_tot),
            "total_v0_candidates": int(n_cand_tot),
            "mean_candidates_per_selected_z": round(n_cand_tot / n_ev_tot, 4) if n_ev_tot > 0 else np.nan,
            "gross_bytes_per_visited_source_event": round(bytes_per_visited, 4) if np.isfinite(bytes_per_visited) else np.nan,
            "gross_bytes_per_selected_z_event": round(bytes_per_z, 2) if np.isfinite(bytes_per_z) else np.nan,
            "pipeline_wall_time_seconds": round(float(elapsed_seconds), 2),
        },
    }


def _count_loose_probes_shard(sample: Any) -> int:
    w_unit = np.ones(len(sample.events["run"]), dtype=np.float64)
    return int(len(build_daughter_probes(sample, w_unit, deduplicate_shared_tracks=True)["mass"]))


def main() -> None:
    parser = argparse.ArgumentParser(description="Run 2024 Displaced-Pion Pilot Estimators & Diagnostics (v7)")
    parser.add_argument(
        "--mode",
        choices=["local-inference-validation", "real-pilot"],
        default="local-inference-validation",
    )
    parser.add_argument("--stage0-report", type=str, default="", help="Stage-0 preflight JSON report (must have stage0_all_ok=true)")
    parser.add_argument("--muon0-root", type=str, default="")
    parser.add_argument("--muon1-root", type=str, default="")
    parser.add_argument("--single-stream-data", action="store_true", help="Explicitly allow single-stream real-pilot debug without --muon1-root")
    parser.add_argument("--dy-mc-root", type=str, default="")
    parser.add_argument("--golden-json", type=str, default="", help="Certified Golden JSON lumisection mask (required in real-pilot)")
    parser.add_argument("--allow-uncertified-data", action="store_true", help="Explicitly permit uncertified real-pilot debug run")
    parser.add_argument("--allow-empty-certified-overlap", action="store_true", help="Permit zero certified input VisitedLumis")
    parser.add_argument("--pu-json", type=str, default="", help="JSONPOG 2024 pileup weights file (required in real-pilot unless --allow-unweighted-pu)")
    parser.add_argument("--allow-unweighted-pu", action="store_true", help="Explicitly permit unit pileup weights in real-pilot engineering debug")
    parser.add_argument("--pu-key", type=str, default="", help="Optional explicit correction key inside --pu-json")
    parser.add_argument("--target-tracks-csv", type=str, default="", help="Optional path to signal target_tracks.csv")
    parser.add_argument("--n-bootstrap", type=int, default=100)
    parser.add_argument("--out-dir", type=str, default="")
    parser.add_argument("--work-dir", type=str, default="")
    args = parser.parse_args()

    t0 = time.time()
    cfg_samples = load_yaml_config(REPO_ROOT / "configs/samples_2024.yaml")
    cfg_bins = load_yaml_config(REPO_ROOT / "configs/binning_and_cuts.yaml")
    cfg_syst = load_yaml_config(REPO_ROOT / "configs/systematics.yaml")
    grid = PilotGrid.from_config(cfg_bins)

    mode_subdir = "synthetic_validation" if args.mode == "local-inference-validation" else "real_pilot"
    out_dir = Path(args.out_dir) if args.out_dir else (REPO_ROOT / "outputs/tracking" / mode_subdir)
    work_dir = Path(args.work_dir) if args.work_dir else (REPO_ROOT / ".work/tracking" / mode_subdir)
    out_dir.mkdir(parents=True, exist_ok=True)
    work_dir.mkdir(parents=True, exist_ok=True)

    certified_input_lumis: int | None = None
    certified_selected_z_lumis: int | None = None
    golden_status = "not_applicable_synthetic"
    stage0_status = "not_applicable_synthetic"
    resolved_inputs: dict[str, str] = {}
    per_shard_reports: list[dict[str, Any]] = []

    if args.mode == "local-inference-validation":
        m0_raw, m1_raw, dy_raw = generate_pilot_smoke_samples(n_data_unique_z=16000, n_mc_z=38000, seed=20241129)
        ntuple_dir = work_dir / "smoke_ntuples"
        p_m0 = ntuple_dir / "smoke_muon0.root"
        p_m1 = ntuple_dir / "smoke_muon1.root"
        p_dy = ntuple_dir / "smoke_dy_nlo.root"
        write_pilot_ntuple_root(m0_raw, p_m0)
        write_pilot_ntuple_root(m1_raw, p_m1)
        write_pilot_ntuple_root(dy_raw, p_dy)
        resolved_inputs = {"muon0": str(p_m0), "muon1": str(p_m1), "dy_mc": str(p_dy)}

        s_m0 = load_pilot_ntuple_root(p_m0, is_mc=False, require_v6_audits=True)
        s_m1 = load_pilot_ntuple_root(p_m1, is_mc=False, require_v6_audits=True)
        mc_sample = load_pilot_ntuple_root(p_dy, is_mc=True, require_v6_audits=True)
        for lbl_s, sh_s in (("muon0", s_m0), ("muon1", s_m1), ("dy_mc", mc_sample)):
            rep_s = validate_shard_engineering_integrity(sh_s, lbl_s)
            rep_s["n_loose_probes_pt_gt_1gev"] = _count_loose_probes_shard(sh_s)
            per_shard_reports.append(rep_s)
        raw_shards_ev = len(s_m0.events["run"]) + len(s_m1.events["run"])
        data_sample = merge_and_deduplicate_streams([s_m0, s_m1], stream_priorities=[1, 2])
        pre_golden_ev = len(data_sample.events["run"])
        p_merged = ntuple_dir / "smoke_data_dedup_merged.root"
        data_bytes = write_pilot_ntuple_root(data_sample, p_merged)
        mc_bytes = mc_sample.file_size_bytes
        subtitle = "Local Synthetic Validation (Signed NLO MC)"
        sample_origin = "synthetic_local_validation_harness (NOT real collision data)"
    else:
        if args.stage0_report:
            s0_path = Path(args.stage0_report).resolve()
            if not s0_path.exists():
                raise FileNotFoundError(f"--stage0-report file not found: {s0_path}")
            s0_doc = json.loads(s0_path.read_text(encoding="utf-8"))
            if not bool(s0_doc.get("stage0_all_ok", False)):
                raise RuntimeError(
                    f"Refusing to run Step C because Stage-0 preflight report '{s0_path}' has stage0_all_ok != True: "
                    f"global_failures={s0_doc.get('global_failures')}, "
                    f"file_statuses={{k: v.get('failures') for k, v in s0_doc.get('files', {{}}).items()}}"
                )
            s0_files = s0_doc.get("files", {})
            s0_uris = [str(s0_files.get(k, {}).get("uri", "")).strip() for k in ("muon0", "muon1", "dy_mc")]
            if any(not u for u in s0_uris) or len(set(s0_uris)) < 3:
                raise RuntimeError(f"Stage-0 report '{s0_path}' lacks 3 distinct verified role URIs: {s0_uris}")
            stage0_status = f"verified:{s0_path.name}"
        else:
            stage0_status = "not_supplied"

        if not args.muon0_root or not args.dy_mc_root:
            raise ValueError("--mode real-pilot requires --muon0-root and --dy-mc-root.")
        if (not args.muon1_root) and (not args.single_stream_data):
            raise ValueError(
                "--mode real-pilot requires --muon1-root alongside --muon0-root "
                "(pass --single-stream-data explicitly only for single-file engineering tests)."
            )
        if (not args.golden_json) and (not args.allow_uncertified_data):
            raise ValueError(
                "--mode real-pilot requires --golden-json <Cert_Collisions2024_..._Golden.json> "
                "(or pass --allow-uncertified-data explicitly for uncertified debugging)."
            )
        if (not args.pu_json) and (not args.allow_unweighted_pu):
            raise ValueError(
                "--mode real-pilot requires --pu-json <2024_Summer24/puWeights.json.gz> "
                "(or pass --allow-unweighted-pu explicitly for unweighted engineering checks)."
            )
        p0_res = Path(args.muon0_root).resolve()
        pdy_res = Path(args.dy_mc_root).resolve()
        resolved_inputs["muon0"] = str(p0_res)
        if args.muon1_root:
            resolved_inputs["muon1"] = str(Path(args.muon1_root).resolve())
        resolved_inputs["dy_mc"] = str(pdy_res)
        if len(set(resolved_inputs.values())) < len(resolved_inputs):
            raise ValueError(f"--mode real-pilot requires distinct input ROOT files per role, got {resolved_inputs}")

        raw_data_shards: list[tuple[str, Any, int]] = []
        s0 = load_pilot_ntuple_root(p0_res, is_mc=False, require_v6_audits=True)
        raw_data_shards.append(("muon0", s0, 1))
        if args.muon1_root:
            s1 = load_pilot_ntuple_root(Path(resolved_inputs["muon1"]), is_mc=False, require_v6_audits=True)
            raw_data_shards.append(("muon1", s1, 2))

        for lbl_d, sh_d, _ in raw_data_shards:
            rep_d = validate_shard_engineering_integrity(sh_d, lbl_d)
            rep_d["n_loose_probes_pt_gt_1gev"] = _count_loose_probes_shard(sh_d)
            per_shard_reports.append(rep_d)

        mc_sample = load_pilot_ntuple_root(pdy_res, is_mc=True, require_v6_audits=True)
        rep_mc = validate_shard_engineering_integrity(mc_sample, "dy_mc")
        rep_mc["n_loose_probes_pt_gt_1gev"] = _count_loose_probes_shard(mc_sample)
        per_shard_reports.append(rep_mc)
        print(f"[real-pilot] Resolved inputs: {json.dumps(resolved_inputs)}")

        failed_shards = [r for r in per_shard_reports if not r["engineering_ok"]]
        if failed_shards:
            fail_log = work_dir / "failed_engineering_preflight.json"
            fail_log.write_text(json.dumps({"failed_shards": failed_shards}, indent=2), encoding="utf-8")
            details = "; ".join(f"{r['shard_label']}: {r['failures']}" for r in failed_shards)
            raise RuntimeError(
                f"Engineering preflight FAILED on input shard(s) ({details}). "
                "Refusing to report missing detector inputs or broken audit histograms as 'insufficient_data'."
            )

        raw_shards_ev = sum(len(sh.events["run"]) for _, sh, _ in raw_data_shards)
        pre_golden_dedup = merge_and_deduplicate_streams(
            [sh for _, sh, _ in raw_data_shards],
            stream_priorities=[pr for _, _, pr in raw_data_shards],
        )
        pre_golden_ev = len(pre_golden_dedup.events["run"])

        # Per-data-shard Golden JSON certification BEFORE merging (GPT v6 Blocker #3)
        if args.golden_json:
            cert_shards = []
            cert_prios = []
            per_shard_cert_summary: dict[str, int] = {}
            for idx_sh, (lbl_d, sh_d, pr_d) in enumerate(raw_data_shards):
                sh_cert, n_in_c, n_z_c = filter_pilot_sample_by_golden_json(sh_d, args.golden_json)
                per_shard_reports[idx_sh]["certified_input_lumis"] = int(n_in_c)
                per_shard_reports[idx_sh]["certified_selected_z_lumis"] = int(n_z_c)
                per_shard_cert_summary[lbl_d] = int(n_in_c)
                if n_in_c == 0 and (not args.allow_empty_certified_overlap):
                    raise ValueError(
                        f"Golden JSON '{args.golden_json}' matched 0 of {len(sh_d.visited_lumis)} visited input "
                        f"lumisections on data shard '{lbl_d}'. Every data shard must have certified exposure."
                    )
                cert_shards.append(sh_cert)
                cert_prios.append(pr_d)
            data_sample = merge_and_deduplicate_streams(cert_shards, stream_priorities=cert_prios)
            certified_input_lumis = int(len(data_sample.visited_lumis))
            if len(data_sample.events["run"]) > 0:
                z_rl = np.column_stack([data_sample.events["run"], data_sample.events["lumi"]])
                z_keys = (z_rl[:, 0].astype(np.uint64) << 32) | z_rl[:, 1].astype(np.uint64)
                certified_selected_z_lumis = int(len(np.unique(z_keys)))
            else:
                certified_selected_z_lumis = 0
            golden_status = (
                f"applied_per_shard:{Path(args.golden_json).name}:"
                f"per_shard_input_lumis={per_shard_cert_summary}:"
                f"merged_certified_input_lumis={certified_input_lumis}:"
                f"merged_certified_z_lumis={certified_selected_z_lumis}"
            )
        else:
            data_sample = pre_golden_dedup
            golden_status = "UNCERTIFIED_OVERRIDE_ENABLED"
        data_bytes = sum(sh.file_size_bytes for _, sh, _ in raw_data_shards)
        mc_bytes = mc_sample.file_size_bytes
        subtitle = "Run2024D Bounded Pilot (13.6 TeV)"
        sample_origin = "real_miniaod_pilot_ntuples"

    eng_ok = all(r["engineering_ok"] for r in per_shard_reports)
    eng_status = "ok" if eng_ok else "failed_detector_or_audit_check"

    w_summary = compute_mc_event_weights(
        mc_sample.events["genWeight"],
        gen_sumw=mc_sample.gen_sumw,
        xsec_pb=1.0,
        lumi_pb=float(max(len(data_sample.events["run"]), 1)),
        pu_true_int=mc_sample.events["puTrueInt"],
        jsonpog_pu_path=args.pu_json if args.pu_json else None,
        pu_correction_key=args.pu_key if args.pu_key else None,
    )
    w_mc = w_summary.weights
    w_data = np.ones(len(data_sample.events["run"]), dtype=np.float64)

    axes_specs = {
        "abs_dxy": grid.daughter_dxy_edges,
        "dr_third": grid.third_dr_edges,
        "pt_raw": grid.daughter_pt_edges,
        "abseta": grid.daughter_abseta_edges,
        "dr_partner": grid.partner_dr_edges,
    }

    boot = bootstrap_pilot_measurements(
        data_sample, mc_sample, w_mc, grid, axes_specs,
        n_replicas=args.n_bootstrap,
        seed=int(cfg_syst["bootstrap"]["seed"]),
        deduplicate_shared_tracks=True,
    )

    rad_variations = {
        "paired_sideband": evaluate_measurement_a_radial(data_sample, mc_sample, w_mc, grid, fit_method="paired_sideband"),
        "alt_pointing_0p990": evaluate_measurement_a_radial(data_sample, mc_sample, w_mc, grid, cos_pointing_min=0.990),
        "parent_reweighted": evaluate_measurement_a_radial(data_sample, mc_sample, w_mc, grid, reweight_parent_kinematics=True),
        "alt_ref_0p40_1p00": evaluate_measurement_a_radial(data_sample, mc_sample, w_mc, grid, ref_bin_idx=2),
    }

    pd_nom = build_daughter_probes(
        data_sample, w_data, require_partner_pass=False, deduplicate_shared_tracks=True,
        min_lxy_sig=grid.min_lxy_sig, min_partner_dxy_sig=grid.min_partner_dxy_sig_meas_b,
    )
    pm_nom = build_daughter_probes(
        mc_sample, w_mc, require_partner_pass=False, deduplicate_shared_tracks=True,
        min_lxy_sig=grid.min_lxy_sig, min_partner_dxy_sig=grid.min_partner_dxy_sig_meas_b,
    )
    pd_tag = build_daughter_probes(
        data_sample, w_data, require_partner_pass=True, deduplicate_shared_tracks=True,
        min_lxy_sig=grid.min_lxy_sig, min_partner_dxy_sig=grid.min_partner_dxy_sig_meas_b,
    )
    pm_tag = build_daughter_probes(
        mc_sample, w_mc, require_partner_pass=True, deduplicate_shared_tracks=True,
        min_lxy_sig=grid.min_lxy_sig, min_partner_dxy_sig=grid.min_partner_dxy_sig_meas_b,
    )
    pd_nopix = build_daughter_probes(
        data_sample, w_data, exclude_affected_2024_pixel=True, deduplicate_shared_tracks=True,
        min_lxy_sig=grid.min_lxy_sig, min_partner_dxy_sig=grid.min_partner_dxy_sig_meas_b,
    )
    pm_nopix = build_daughter_probes(
        mc_sample, w_mc, exclude_affected_2024_pixel=True, deduplicate_shared_tracks=True,
        min_lxy_sig=grid.min_lxy_sig, min_partner_dxy_sig=grid.min_partner_dxy_sig_meas_b,
    )
    pd_unarb = build_daughter_probes(
        data_sample, w_data, deduplicate_shared_tracks=False,
        min_lxy_sig=grid.min_lxy_sig, min_partner_dxy_sig=grid.min_partner_dxy_sig_meas_b,
    )
    pm_unarb = build_daughter_probes(
        mc_sample, w_mc, deduplicate_shared_tracks=False,
        min_lxy_sig=grid.min_lxy_sig, min_partner_dxy_sig=grid.min_partner_dxy_sig_meas_b,
    )
    pd_pos = build_daughter_probes(
        data_sample, w_data, probe_leg_mode="pos_only", deduplicate_shared_tracks=True,
        min_lxy_sig=grid.min_lxy_sig, min_partner_dxy_sig=grid.min_partner_dxy_sig_meas_b,
    )
    pm_pos = build_daughter_probes(
        mc_sample, w_mc, probe_leg_mode="pos_only", deduplicate_shared_tracks=True,
        min_lxy_sig=grid.min_lxy_sig, min_partner_dxy_sig=grid.min_partner_dxy_sig_meas_b,
    )

    ret_variations_dxy = {
        "partner_tagged": evaluate_measurement_b_1d(pd_tag, pm_tag, "abs_dxy", grid.daughter_dxy_edges, grid),
        "paired_sideband": evaluate_measurement_b_1d(pd_nom, pm_nom, "abs_dxy", grid.daughter_dxy_edges, grid, fit_method="paired_sideband"),
        "excl_2024_pixel": evaluate_measurement_b_1d(pd_nopix, pm_nopix, "abs_dxy", grid.daughter_dxy_edges, grid),
        "unarbitrated_all_pairs": evaluate_measurement_b_1d(pd_unarb, pm_unarb, "abs_dxy", grid.daughter_dxy_edges, grid),
        "pos_leg_only": evaluate_measurement_b_1d(pd_pos, pm_pos, "abs_dxy", grid.daughter_dxy_edges, grid),
        "alt_tail_shape": evaluate_measurement_b_1d(pd_nom, pm_nom, "abs_dxy", grid.daughter_dxy_edges, grid, fit_method="alt_tail_shape"),
        "frozen_equal_sigma": evaluate_measurement_b_1d(
            pd_nom, pm_nom, "abs_dxy", grid.daughter_dxy_edges, grid, allow_independent_sigma=False
        ),
    }

    mig_data = audit_probe_momentum_migrations(data_sample, w_data)
    mig_mc = audit_probe_momentum_migrations(mc_sample, w_mc)
    ff_eff_data = (
        float(data_sample.fast_filter_audit_passed / data_sample.fast_filter_audit_all)
        if data_sample.fast_filter_audit_all > 0 else np.nan
    )
    ff_eff_mc = (
        float(mc_sample.fast_filter_audit_passed / mc_sample.fast_filter_audit_all)
        if mc_sample.fast_filter_audit_all > 0 else np.nan
    )

    inj_cfg = cfg_syst["mc_injection_tests"]
    injection_results = run_heldout_mc_injection_suite(
        mc_sample, w_mc, grid,
        retention_drop=float(inj_cfg["retention_drop_fraction"]),
        vertex_drop_high_r=0.14,
        close_pair_joint_drop=0.15,
        n_bootstrap=max(50, args.n_bootstrap // 2) if args.n_bootstrap > 0 else 0,
    )

    ref_bench = cfg_syst["downstream_reference_benchmark"]
    target_csv = args.target_tracks_csv or ref_bench.get("target_tracks_csv", "")
    summary_json_rel = ref_bench.get("target_tracks_summary_json", "configs/target_tracks_verified_summary.json")
    summary_json_path = (REPO_ROOT / summary_json_rel) if summary_json_rel else None
    coverage_summary = compute_target_signal_coverage(
        target_csv,
        boot.retention_by_axis,
        control_missing_third_frac=mig_data["frac_missing_third_track_among_raw_gt1"],
        verified_summary_json_path=summary_json_path,
    )

    elapsed = round(time.time() - t0, 2)
    cutflow_rows = build_cutflow_table(raw_shards_ev, pre_golden_ev, data_sample, mc_sample, w_mc)
    disk_metrics = compute_disk_and_projection_metrics(
        per_shard_reports, data_bytes, mc_bytes, data_sample, mc_sample, elapsed
    )

    n_sup_a = sum(1 for r in boot.radial_records if r.valid and r.status == "ok")
    n_sup_b_by_axis = {ax: sum(1 for r in recs if r.valid) for ax, recs in boot.retention_by_axis.items()}
    any_sup_b = any(cnt > 0 for cnt in n_sup_b_by_axis.values())
    physics_support_status = (
        "resolved_supported_bins"
        if (n_sup_a > 0 or any_sup_b)
        else "insufficient_data_no_supported_bins"
    )
    overall_outcome = eng_status if not eng_ok else physics_support_status

    cov_diagnostics = {
        "radial_joint_cov_valid": boot.radial_joint_cov_valid,
        "radial_n_common_replicas": boot.radial_n_common_replicas,
        "retention_joint_cov_valid_by_axis": boot.retention_joint_cov_valid_by_axis,
        "retention_n_common_by_axis": boot.retention_n_common_by_axis,
    }

    run_metadata = {
        "mode": args.mode,
        "engineering_status": eng_status,
        "physics_support_status": physics_support_status,
        "supported_bins_summary": {"measurement_a": n_sup_a, "measurement_b_by_axis": n_sup_b_by_axis},
        "joint_covariance_status": cov_diagnostics,
        "overall_outcome": overall_outcome,
        "resolved_input_files": resolved_inputs,
        "resolved_output_dir": str(out_dir.resolve()),
        "sample_origin": sample_origin,
        "cmssw_reference_release": cfg_samples["pilot_scope"]["cmssw_release"],
        "reference_bfrag_mr_commit": cfg_samples["pilot_scope"]["reference_bfrag_commit"],
        "stage0_preflight_status": stage0_status,
        "golden_json_certification_status": golden_status,
        "certified_input_lumisections_accepted": certified_input_lumis,
        "certified_selected_z_lumisections": certified_selected_z_lumis,
        "n_bootstrap_replicas": args.n_bootstrap,
        "mc_negative_weight_fraction": round(w_summary.negative_weight_fraction, 5),
        "mc_pu_weight_status": w_summary.pu_status,
        "mc_pu_file_resolved": w_summary.pu_file_resolved,
        "mc_pu_file_sha256": w_summary.pu_file_sha256,
        "mc_pu_correction_key": w_summary.pu_correction_key_used,
        "per_shard_engineering_audits": per_shard_reports,
        "summed_shards_event_audit_data": data_sample.event_audit,
        "event_audit_mc": mc_sample.event_audit,
        "summed_shards_pf_identity_audit_data": data_sample.pf_identity_audit,
        "pf_identity_audit_mc": mc_sample.pf_identity_audit,
        "summed_shards_vtx_pair_audit_data": data_sample.vtx_pair_audit,
        "vtx_pair_audit_mc": mc_sample.vtx_pair_audit,
        "fast_circle_same_event_retention_data": round(ff_eff_data, 6) if np.isfinite(ff_eff_data) else None,
        "fast_circle_same_event_retention_mc": round(ff_eff_mc, 6) if np.isfinite(ff_eff_mc) else None,
        "elapsed_seconds": elapsed,
    }

    written = write_pilot_outputs(
        out_dir=out_dir,
        cutflow_rows=cutflow_rows,
        radial_nominal=boot.radial_records,
        radial_variations=rad_variations,
        cov_radial=boot.cov_radial_double_ratio,
        retention_by_axis=boot.retention_by_axis,
        retention_variations_dxy=ret_variations_dxy,
        cov_retention_by_axis=boot.cov_retention_ratio_by_axis,
        injection_results=injection_results,
        coverage_summary=coverage_summary,
        momentum_migrations={"origin": sample_origin, "data": mig_data, "mc": mig_mc},
        disk_metrics=disk_metrics,
        run_metadata=run_metadata,
        covariance_diagnostics=cov_diagnostics,
    )

    d_injet_mask, _ = select_control_k0s_candidates(
        data_sample,
        w_data[data_sample.candidates["event_idx"]] if len(data_sample.candidates["event_idx"]) else np.zeros(0),
        region="in_jet",
    )
    plot_files = []
    plot_files.extend(plot_k0s_mass_and_sidebands(out_dir, data_sample.candidates["v0_mass"][d_injet_mask], pd_nom, subtitle))
    plot_files.extend(plot_measurement_a_radial(
        out_dir, grid.r_pv_edges, boot.radial_records,
        rad_variations["paired_sideband"], rad_variations["parent_reweighted"], subtitle,
    ))
    plot_files.extend(plot_measurement_b_retention(
        out_dir, grid.daughter_dxy_edges, boot.retention_by_axis["abs_dxy"],
        ret_variations_dxy["partner_tagged"],
        grid.third_dr_edges, boot.retention_by_axis["dr_third"], subtitle,
    ))
    plot_files.extend(plot_mc_injection_suite(out_dir, injection_results, subtitle))

    run_log_path = work_dir / "last_pipeline_run.json"
    run_log_path.write_text(
        json.dumps(
            {
                "metadata": run_metadata,
                "written_tables": {k: str(v) for k, v in written.items()},
                "written_plots": [str(p) for p in plot_files],
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"[{args.mode}] eng={eng_status} phys={physics_support_status} in {elapsed}s -> {out_dir}")


if __name__ == "__main__":
    main()
