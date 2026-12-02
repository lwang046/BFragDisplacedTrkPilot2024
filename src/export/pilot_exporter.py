"""Structured exporter for Pilot Measurements A & B, joint-covariance flags, per-shard metrics, and coverage (v6)."""

from __future__ import annotations

import csv
import json
import math
from dataclasses import asdict
from pathlib import Path
from typing import Any

import numpy as np


def _clean_json_val(obj: Any) -> Any:
    if isinstance(obj, float):
        return None if (math.isnan(obj) or math.isinf(obj)) else round(obj, 7)
    if isinstance(obj, (np.floating,)):
        v = float(obj)
        return None if (math.isnan(v) or math.isinf(v)) else round(v, 7)
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.bool_,)):
        return bool(obj)
    if isinstance(obj, np.ndarray):
        return [_clean_json_val(x) for x in obj.tolist()]
    if isinstance(obj, dict):
        return {str(k): _clean_json_val(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_clean_json_val(x) for x in obj]
    return obj


def _fmt_num(val: float | None) -> str:
    return "" if (val is None or not np.isfinite(val)) else f"{val:.6f}"


def write_pilot_outputs(
    out_dir: str | Path,
    cutflow_rows: list[dict[str, Any]],
    radial_nominal: list[Any],
    radial_variations: dict[str, list[Any]],
    cov_radial: np.ndarray,
    retention_by_axis: dict[str, list[Any]],
    retention_variations_dxy: dict[str, list[Any]],
    cov_retention_by_axis: dict[str, np.ndarray],
    injection_results: list[Any],
    coverage_summary: dict[str, Any],
    momentum_migrations: dict[str, Any],
    disk_metrics: dict[str, Any],
    run_metadata: dict[str, Any],
    covariance_diagnostics: dict[str, Any] | None = None,
) -> dict[str, Path]:
    """Write all required CSV and JSON tables into out_dir."""
    od = Path(out_dir)
    od.mkdir(parents=True, exist_ok=True)
    written: dict[str, Path] = {}

    p_cf = od / "pilot_cutflow_summary.csv"
    if cutflow_rows:
        with p_cf.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=list(cutflow_rows[0].keys()))
            writer.writeheader()
            writer.writerows(cutflow_rows)
    written["cutflow_csv"] = p_cf

    p_ra = od / "pilot_measurement_a_radial.csv"
    with p_ra.open("w", newline="", encoding="utf-8") as fh:
        fields = [
            "bin_index", "r_min_cm", "r_max_cm", "valid", "status", "valid_boot_fraction",
            "raw_data", "raw_mc", "y_data", "y_mc",
            "double_ratio", "double_ratio_analytic_err", "double_ratio_boot_err",
            "double_ratio_paired_sideband", "double_ratio_alt_pointing_0p990",
            "double_ratio_parent_reweighted", "double_ratio_alt_ref_0p40_1p00",
        ]
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        for i, r in enumerate(radial_nominal):
            sb = radial_variations.get("paired_sideband", [])
            ap = radial_variations.get("alt_pointing_0p990", [])
            pr = radial_variations.get("parent_reweighted", [])
            ar = radial_variations.get("alt_ref_0p40_1p00", [])
            w.writerow({
                "bin_index": r.bin_index,
                "r_min_cm": f"{r.r_min_cm:.3f}",
                "r_max_cm": f"{r.r_max_cm:.3f}",
                "valid": r.valid,
                "status": r.status,
                "valid_boot_fraction": _fmt_num(r.valid_boot_fraction),
                "raw_data": r.raw_data,
                "raw_mc": r.raw_mc,
                "y_data": _fmt_num(r.y_data),
                "y_mc": _fmt_num(r.y_mc),
                "double_ratio": _fmt_num(r.double_ratio),
                "double_ratio_analytic_err": _fmt_num(r.double_ratio_analytic_err),
                "double_ratio_boot_err": _fmt_num(r.double_ratio_boot_err),
                "double_ratio_paired_sideband": _fmt_num(sb[i].double_ratio) if i < len(sb) else "",
                "double_ratio_alt_pointing_0p990": _fmt_num(ap[i].double_ratio) if i < len(ap) else "",
                "double_ratio_parent_reweighted": _fmt_num(pr[i].double_ratio) if i < len(pr) else "",
                "double_ratio_alt_ref_0p40_1p00": _fmt_num(ar[i].double_ratio) if i < len(ar) else "",
            })
    written["measurement_a_csv"] = p_ra

    p_rb = od / "pilot_measurement_b_retention.csv"
    with p_rb.open("w", newline="", encoding="utf-8") as fh:
        fields = [
            "axis_name", "bin_index", "low_edge", "high_edge", "valid", "status", "valid_boot_fraction",
            "raw_data_pass", "raw_data_fail", "raw_mc_pass", "raw_mc_fail",
            "y_data_pass", "y_data_fail", "sigma_data_pass", "sigma_data_fail", "hit_data_fail_sigma_bound",
            "f_data", "f_data_analytic_err", "f_data_boot_err", "f_data_diag_lb", "est_gate_truncation_bias_f_data",
            "y_mc_pass", "y_mc_fail", "sigma_mc_pass", "sigma_mc_fail", "hit_mc_fail_sigma_bound",
            "f_mc", "f_mc_analytic_err", "f_mc_boot_err", "f_mc_diag_lb", "est_gate_truncation_bias_f_mc",
            "gate_bias_warning",
            "ratio_data_mc", "ratio_analytic_err", "ratio_boot_err",
            "ratio_partner_tagged", "ratio_paired_sideband", "ratio_excl_2024_pixel_win",
            "ratio_unarbitrated_all_pairs", "ratio_pos_leg_only", "ratio_alt_tail_shape", "ratio_frozen_equal_sigma",
        ]
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        v_pt = retention_variations_dxy.get("partner_tagged", [])
        v_sb = retention_variations_dxy.get("paired_sideband", [])
        v_px = retention_variations_dxy.get("excl_2024_pixel", [])
        v_ua = retention_variations_dxy.get("unarbitrated_all_pairs", [])
        v_pl = retention_variations_dxy.get("pos_leg_only", [])
        v_at = retention_variations_dxy.get("alt_tail_shape", [])
        v_fs = retention_variations_dxy.get("frozen_equal_sigma", [])
        for ax, recs in retention_by_axis.items():
            for i, rb in enumerate(recs):
                is_dxy = ax == "abs_dxy"
                w.writerow({
                    "axis_name": rb.axis_name,
                    "bin_index": rb.bin_index,
                    "low_edge": f"{rb.low_edge:.4f}",
                    "high_edge": f"{rb.high_edge:.4f}",
                    "valid": rb.valid,
                    "status": rb.status,
                    "valid_boot_fraction": _fmt_num(rb.valid_boot_fraction),
                    "raw_data_pass": rb.raw_data_pass,
                    "raw_data_fail": rb.raw_data_fail,
                    "raw_mc_pass": rb.raw_mc_pass,
                    "raw_mc_fail": rb.raw_mc_fail,
                    "y_data_pass": _fmt_num(rb.y_data_pass),
                    "y_data_fail": _fmt_num(rb.y_data_fail),
                    "sigma_data_pass": _fmt_num(rb.sigma_data_pass),
                    "sigma_data_fail": _fmt_num(rb.sigma_data_fail),
                    "hit_data_fail_sigma_bound": bool(rb.hit_data_fail_sigma_bound),
                    "f_data": _fmt_num(rb.f_data),
                    "f_data_analytic_err": _fmt_num(rb.f_data_analytic_err),
                    "f_data_boot_err": _fmt_num(rb.f_data_boot_err),
                    "f_data_diag_lb": _fmt_num(rb.f_data_diag_lb),
                    "est_gate_truncation_bias_f_data": _fmt_num(rb.est_gate_truncation_bias_f_data),
                    "y_mc_pass": _fmt_num(rb.y_mc_pass),
                    "y_mc_fail": _fmt_num(rb.y_mc_fail),
                    "sigma_mc_pass": _fmt_num(rb.sigma_mc_pass),
                    "sigma_mc_fail": _fmt_num(rb.sigma_mc_fail),
                    "hit_mc_fail_sigma_bound": bool(rb.hit_mc_fail_sigma_bound),
                    "f_mc": _fmt_num(rb.f_mc),
                    "f_mc_analytic_err": _fmt_num(rb.f_mc_analytic_err),
                    "f_mc_boot_err": _fmt_num(rb.f_mc_boot_err),
                    "f_mc_diag_lb": _fmt_num(rb.f_mc_diag_lb),
                    "est_gate_truncation_bias_f_mc": _fmt_num(rb.est_gate_truncation_bias_f_mc),
                    "gate_bias_warning": bool(rb.gate_bias_warning),
                    "ratio_data_mc": _fmt_num(rb.ratio_data_mc),
                    "ratio_analytic_err": _fmt_num(rb.ratio_analytic_err),
                    "ratio_boot_err": _fmt_num(rb.ratio_boot_err),
                    "ratio_partner_tagged": _fmt_num(v_pt[i].ratio_data_mc) if (is_dxy and i < len(v_pt)) else "",
                    "ratio_paired_sideband": _fmt_num(v_sb[i].ratio_data_mc) if (is_dxy and i < len(v_sb)) else "",
                    "ratio_excl_2024_pixel_win": _fmt_num(v_px[i].ratio_data_mc) if (is_dxy and i < len(v_px)) else "",
                    "ratio_unarbitrated_all_pairs": _fmt_num(v_ua[i].ratio_data_mc) if (is_dxy and i < len(v_ua)) else "",
                    "ratio_pos_leg_only": _fmt_num(v_pl[i].ratio_data_mc) if (is_dxy and i < len(v_pl)) else "",
                    "ratio_alt_tail_shape": _fmt_num(v_at[i].ratio_data_mc) if (is_dxy and i < len(v_at)) else "",
                    "ratio_frozen_equal_sigma": _fmt_num(v_fs[i].ratio_data_mc) if (is_dxy and i < len(v_fs)) else "",
                })
    written["measurement_b_csv"] = p_rb

    p_inj = od / "pilot_mc_injection_checks.csv"
    with p_inj.open("w", newline="", encoding="utf-8") as fh:
        rows_inj = [asdict(x) for x in injection_results]
        if rows_inj:
            w = csv.DictWriter(fh, fieldnames=list(rows_inj[0].keys()))
            w.writeheader()
            for r in rows_inj:
                w.writerow({k: (_fmt_num(v) if isinstance(v, float) else v) for k, v in r.items()})
    written["injection_csv"] = p_inj

    p_cov = od / "pilot_signal_coverage.csv"
    with p_cov.open("w", newline="", encoding="utf-8") as fh:
        sel_rows = [asdict(x) for x in coverage_summary.get("selection_rows", [])]
        fields_cov = [
            "selection_label", "track_count", "denominator_count",
            "track_share", "zb_numerator_share", "xb_numerator_share", "observable_caveat",
        ]
        w = csv.DictWriter(fh, fieldnames=fields_cov)
        w.writeheader()
        for r in sel_rows:
            w.writerow({k: (_fmt_num(v) if isinstance(v, float) else v) for k, v in r.items()})
    written["coverage_csv"] = p_cov

    cov_ser = dict(coverage_summary)
    cov_ser["selection_rows"] = [asdict(x) for x in coverage_summary.get("selection_rows", [])]
    cov_diag = covariance_diagnostics or {}
    payload = {
        "run_metadata": run_metadata,
        "cutflow": cutflow_rows,
        "measurement_a_radial": {
            "records": [asdict(r) for r in radial_nominal],
            "bootstrap_covariance_matrix": cov_radial,
            "joint_covariance_valid": cov_diag.get("radial_joint_cov_valid", False),
            "n_common_valid_replicas": cov_diag.get("radial_n_common_replicas", 0),
            "covariance_subset_note": (
                "Each bin's double_ratio_boot_err is computed strictly on that bin's own valid bootstrap replicas "
                "(subset-invariant marginal SD), whereas bootstrap_covariance_matrix uses the common intersection of "
                "replicas valid across all accepted radial bins; sqrt(diag(joint_cov)) can therefore differ slightly "
                "from marginal boot_err whenever valid_boot_fraction < 1.0."
            ),
            "variations": {k: [asdict(x) for x in v] for k, v in radial_variations.items()},
        },
        "measurement_b_hostjet_retention": {
            "by_axis": {k: [asdict(x) for x in v] for k, v in retention_by_axis.items()},
            "variations_abs_dxy": {k: [asdict(x) for x in v] for k, v in retention_variations_dxy.items()},
            "bootstrap_covariance_by_axis": cov_retention_by_axis,
            "joint_covariance_valid_by_axis": cov_diag.get("retention_joint_cov_valid_by_axis", {}),
            "n_common_valid_replicas_by_axis": cov_diag.get("retention_n_common_by_axis", {}),
            "covariance_subset_note": (
                "Each bin's ratio_boot_err / f_*_boot_err uses that bin's own valid replicas (subset-invariant marginal SD), "
                "whereas bootstrap_covariance_by_axis[axis] uses common replicas across accepted bins of that 1D projection "
                "(and does NOT define a cross-axis covariance across overlapping 1D projections)."
            ),
            "momentum_and_multiplicity_audit": momentum_migrations,
        },
        "mc_injection_suite": [asdict(x) for x in injection_results],
        "signal_coverage_and_leverage": cov_ser,
        "disk_and_storage_metrics": disk_metrics,
    }
    p_json = od / "pilot_full_summary.json"
    p_json.write_text(json.dumps(_clean_json_val(payload), indent=2), encoding="utf-8")
    written["summary_json"] = p_json
    return written
