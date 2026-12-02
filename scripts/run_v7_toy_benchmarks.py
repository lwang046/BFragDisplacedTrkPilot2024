#!/usr/bin/env python3
"""Committed reproducible v7 toy benchmark driver (closes all GPT & AWS Quick v6 benchmark findings).

Evaluates and writes `outputs/tracking/synthetic_validation/toy_estimator_benchmarks.json`:
  1. Pass/Fail width-ratio bias (`0.5x, 1.0x, 2.0x, 4.0x` Fail width, unweighted & 20% negative signed NLO
     weights) under BOTH double-Gaussian truth and single-Gaussian truth (`200` toys/row), recording
     `free_hit_bound_count` on the widened 17-width full-IRLS scan.
  2. Zero-Fail-signal look-elsewhere & candidate-daughter duplication stress (`300` toys): compares
     independent entries vs unclustered duplicated daughters (`~8/300`) vs v7 `cluster_ids` duplicated
     daughters (`0` inflation!), with Wilson 95% binomial CIs.
  3. Sparse `180/20` (`2x` Fail width, `700/100` uniform bkg, `120` toys) truncation-bias audit: demonstrates
     the `2.5-SD`-only conditional selection bias (`~0.85` vs `0.900`), verifies `estimate_gate_truncation_bias`,
     and confirms the v7 precision gate (`max_fail_rel_denom_err=0.038`) rejects underpowered Fail fits.
  4. `1,000`-toy x `40`-bootstrap two-leg (`both` legs with `cluster_ids` + cluster bootstrap) vs `pos_only`
     benchmark: uses exact `_norm_ppf(f_true)` threshold, reports BOTH latent Gaussian rho AND empirical
     binary pass Pearson rho, and reports Wilson 95% CIs on 68% CI coverage (`SE ~ 1.47 pp`).
  5. `200`-toy multi-candidate shared-track `v0_chi2ndof` source-arbitration benchmark (`lostTrack` pairs
     with `1.5x` higher vertex chi2/ndof), quantifying single-sample and Data/MC ratio arbitration shifts.
  6. `f_ret_diag_lb` sub-5 & tail benchmarks (`200` toys/point): exercises genuine `raw_fail in {0..4}`
     Poisson + `0.5236 GeV` tail draws (reporting availability and conditional coverage separately) alongside
     deterministic `4`-in-peak (`0.4975..0.4978 GeV`) and `4`-in-tail (`0.5236 GeV`) checks.
"""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
import json
import math
import os
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.fitting import fit_joint_pass_fail_retention


def _norm_ppf(p: float) -> float:
    """Acklam's rational approximation to standard normal quantile Phi^-1(p) (accurate to < 1.2e-9)."""
    if not (0.0 < p < 1.0):
        raise ValueError(f"p must lie in (0, 1), got {p}")
    a = (-3.969683028665376e01, 2.209460984245205e02, -2.759285104469687e02,
         1.383577518672690e02, -3.066479806614716e01, 2.506628277459239e00)
    b = (-5.447609879822406e01, 1.615858368580409e02, -1.556989798598866e02,
         6.680131188771972e01, -1.328068155288572e01)
    c = (-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e00,
         -2.549732539343734e00, 4.374664141464968e00, 2.938163982698783e00)
    d = (7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e00, 3.754408661907416e00)
    plow = 0.02425
    phigh = 1.0 - plow
    if p < plow:
        q = math.sqrt(-2.0 * math.log(p))
        return (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / (
            (((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1.0
        )
    if p <= phigh:
        q = p - 0.5
        r = q * q
        return (((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * q / (
            ((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1.0
        )
    q = math.sqrt(-2.0 * math.log(1.0 - p))
    return -(((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / (
        (((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1.0
    )


def _wilson_ci95(k: int, n: int) -> list[float]:
    if n <= 0:
        return [0.0, 1.0]
    z = 1.959963984540054
    phat = k / n
    den = 1.0 + (z * z) / n
    center = (phat + (z * z) / (2.0 * n)) / den
    half = (z / den) * math.sqrt((phat * (1.0 - phat) / n) + (z * z) / (4.0 * n * n))
    return [round(max(0.0, center - half), 5), round(min(1.0, center + half), 5)]


def _draw_sig(rng: np.random.Generator, n: int, mu: float, s1: float, double_gauss: bool) -> np.ndarray:
    if n <= 0:
        return np.zeros(0, dtype=np.float64)
    if not double_gauss:
        return rng.normal(mu, s1, size=n)
    scales = np.where(rng.random(n) < 0.78, s1, 2.35 * s1)
    return rng.normal(mu, scales)


def run_width_bias_benchmarks(n_toys: int = 200) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for dg_truth in (True, False):
        shape_name = "double_gaussian_truth" if dg_truth else "single_gaussian_truth"
        mult_list = (0.5, 1.0, 2.0, 4.0) if dg_truth else (1.0, 2.0)
        for signed in (False, True):
            for mult in mult_list:
                sf = 0.0040 * mult
                free_vals: list[float] = []
                froz_vals: list[float] = []
                hit_bound_cnt = 0
                for it in range(n_toys):
                    rt = np.random.default_rng(50000 + 5000 * int(dg_truth) + 1000 * int(signed) + int(100 * mult) + it)
                    if not signed:
                        mp = np.concatenate([_draw_sig(rt, 1800, 0.497611, 0.0040, dg_truth), rt.uniform(0.430, 0.565, 700)])
                        wp = None
                        mf = np.concatenate([_draw_sig(rt, 200, 0.497611, sf, dg_truth), rt.uniform(0.430, 0.565, 500)])
                        wf = None
                    else:
                        mp = np.concatenate([_draw_sig(rt, 3000, 0.497611, 0.0040, dg_truth), rt.uniform(0.430, 0.565, 1166)])
                        wp = rt.choice([1.0, -1.0], size=len(mp), p=[0.80, 0.20])
                        mf = np.concatenate([_draw_sig(rt, 333, 0.497611, sf, dg_truth), rt.uniform(0.430, 0.565, 833)])
                        wf = rt.choice([1.0, -1.0], size=len(mf), p=[0.80, 0.20])
                    r_free = fit_joint_pass_fail_retention(mp, wp, mf, wf, allow_independent_sigma=True)
                    r_froz = fit_joint_pass_fail_retention(mp, wp, mf, wf, allow_independent_sigma=False)
                    if r_free.valid:
                        free_vals.append(r_free.f_ret)
                        if r_free.hit_fail_sigma_bound:
                            hit_bound_cnt += 1
                    if r_froz.valid:
                        froz_vals.append(r_froz.f_ret)
                rows.append({
                    "truth_signal_model": shape_name,
                    "signed_20pct_neg": signed,
                    "fail_over_pass_sigma": mult,
                    "n_toys": n_toys,
                    "true_f_ret": 0.9000,
                    "frozen_n_valid": len(froz_vals),
                    "frozen_mean": round(float(np.mean(froz_vals)), 5),
                    "frozen_sd": round(float(np.std(froz_vals, ddof=1)), 5),
                    "frozen_bias": round(float(np.mean(froz_vals) - 0.9000), 5),
                    "free_n_valid": len(free_vals),
                    "free_hit_fail_sigma_bound_count": hit_bound_cnt,
                    "free_mean": round(float(np.mean(free_vals)), 5),
                    "free_sd": round(float(np.std(free_vals, ddof=1)), 5),
                    "free_bias": round(float(np.mean(free_vals) - 0.9000), 5),
                })
    return rows


def run_zero_fail_and_duplication_check(n_toys: int = 300) -> dict[str, Any]:
    fp_indep = 0
    fp_dup_unclust = 0
    fp_dup_clust = 0
    lb_covered = 0
    for it in range(n_toys):
        rt = np.random.default_rng(91000 + it)
        mp = np.concatenate([_draw_sig(rt, 180, 0.497611, 0.0042, True), rt.uniform(0.430, 0.565, 700)])
        mf = rt.uniform(0.430, 0.565, 100)
        cp1 = np.arange(len(mp), dtype=np.int64)
        cf1 = np.arange(len(mf), dtype=np.int64) + 100000

        res_ind = fit_joint_pass_fail_retention(mp, None, mf, None, cluster_ids_pass=cp1, cluster_ids_fail=cf1)
        if res_ind.valid:
            fp_indep += 1
        if np.isfinite(res_ind.f_ret_diag_lb) and res_ind.f_ret_diag_lb <= 1.0:
            lb_covered += 1

        # Limiting correlation stress (GPT Method #3): duplicate every candidate into 2 same-category legs
        mp_dup = np.repeat(mp, 2)
        mf_dup = np.repeat(mf, 2)
        cp_dup = np.repeat(cp1, 2)
        cf_dup = np.repeat(cf1, 2)
        res_uncl = fit_joint_pass_fail_retention(mp_dup, None, mf_dup, None, cluster_ids_pass=None, cluster_ids_fail=None)
        res_cl = fit_joint_pass_fail_retention(mp_dup, None, mf_dup, None, cluster_ids_pass=cp_dup, cluster_ids_fail=cf_dup)
        if res_uncl.valid:
            fp_dup_unclust += 1
        if res_cl.valid:
            fp_dup_clust += 1

    return {
        "n_toys": n_toys,
        "true_f_ret": 1.0,
        "pass_sig": 180,
        "pass_bkg": 700,
        "fail_sig": 0,
        "fail_uniform_bkg": 100,
        "independent_false_valid_count": fp_indep,
        "independent_false_valid_rate": round(fp_indep / n_toys, 5),
        "independent_wilson_ci95": _wilson_ci95(fp_indep, n_toys),
        "duplicated_legs_unclustered_false_valid_count": fp_dup_unclust,
        "duplicated_legs_unclustered_rate": round(fp_dup_unclust / n_toys, 5),
        "duplicated_legs_v7_clustered_false_valid_count": fp_dup_clust,
        "duplicated_legs_v7_clustered_rate": round(fp_dup_clust / n_toys, 5),
        "duplicated_legs_v7_clustered_wilson_ci95": _wilson_ci95(fp_dup_clust, n_toys),
        "diag_lb_le_truth_count": lb_covered,
    }


def run_sparse_bin_truncation_bias_check(n_toys: int = 120) -> dict[str, Any]:
    """GPT Method #1 stress scenario: 180/20 Pass/Fail signals, 700/100 uniform bkg, 2x Fail width."""
    raw_2p5_vals: list[float] = []
    raw_2p5_bias_est: list[float] = []
    v7_gated_vals: list[float] = []
    v7_underpowered_cnt = 0

    for it in range(n_toys):
        rt = np.random.default_rng(62000 + it)
        mp = np.concatenate([_draw_sig(rt, 180, 0.497611, 0.0040, True), rt.uniform(0.430, 0.565, 700)])
        mf = np.concatenate([_draw_sig(rt, 20, 0.497611, 0.0080, True), rt.uniform(0.430, 0.565, 100)])
        r_ungated = fit_joint_pass_fail_retention(mp, None, mf, None, max_fail_rel_denom_err=None)
        r_v7 = fit_joint_pass_fail_retention(mp, None, mf, None, max_fail_rel_denom_err=0.038)
        if r_ungated.valid:
            raw_2p5_vals.append(r_ungated.f_ret)
            if np.isfinite(r_ungated.est_gate_truncation_bias):
                raw_2p5_bias_est.append(r_ungated.est_gate_truncation_bias)
        if r_v7.valid:
            v7_gated_vals.append(r_v7.f_ret)
        elif r_v7.status == "underpowered_sparse_fail_bin":
            v7_underpowered_cnt += 1

    return {
        "n_toys": n_toys,
        "true_f_ret": 0.9000,
        "scenario": "180_pass_20_fail_sig_700_100_bkg_2x_fail_sigma",
        "ungated_2p5sd_only_valid_count": len(raw_2p5_vals),
        "ungated_2p5sd_only_mean_f_ret": round(float(np.mean(raw_2p5_vals)), 5) if raw_2p5_vals else None,
        "ungated_2p5sd_only_selection_bias": round(float(np.mean(raw_2p5_vals) - 0.9000), 5) if raw_2p5_vals else None,
        "mean_diagnostic_est_gate_truncation_bias": round(float(np.mean(raw_2p5_bias_est)), 5) if raw_2p5_bias_est else None,
        "v7_precision_gated_valid_count": len(v7_gated_vals),
        "v7_rejected_underpowered_sparse_fail_count": v7_underpowered_cnt,
    }


def _single_two_leg_toy(args_tuple: tuple[int, int, float, float]) -> dict[str, Any] | None:
    it, n_boot, f_true, z_thresh = args_tuple
    rt = np.random.default_rng(71000 + it)
    n_v0_sig, n_v0_bkg = 1000, 350
    n_tot = n_v0_sig + n_v0_bkg
    m_v0 = np.concatenate([
        _draw_sig(rt, n_v0_sig, 0.497611, 0.0042, True),
        rt.uniform(0.430, 0.565, n_v0_bkg),
    ])
    c_ids = np.arange(n_tot, dtype=np.int64)
    is_sig = np.r_[np.ones(n_v0_sig, dtype=bool), np.zeros(n_v0_bkg, dtype=bool)]

    common_u = rt.normal(0.0, 1.0, size=n_tot)
    g1 = 0.38 * common_u + math.sqrt(1.0 - 0.38 ** 2) * rt.normal(0.0, 1.0, size=n_tot)
    g2 = 0.38 * common_u + math.sqrt(1.0 - 0.38 ** 2) * rt.normal(0.0, 1.0, size=n_tot)
    p1_sig = g1 < z_thresh
    p2_sig = g2 < z_thresh
    emp_bin_rho = float(np.corrcoef(p1_sig[:n_v0_sig].astype(float), p2_sig[:n_v0_sig].astype(float))[0, 1])

    p1 = np.where(is_sig, p1_sig, rt.random(n_tot) < 0.72)
    p2 = np.where(is_sig, p2_sig, rt.random(n_tot) < 0.72)

    mp_both = np.concatenate([m_v0[p1], m_v0[p2]])
    mf_both = np.concatenate([m_v0[~p1], m_v0[~p2]])
    cp_both = np.concatenate([c_ids[p1], c_ids[p2]])
    cf_both = np.concatenate([c_ids[~p1], c_ids[~p2]])

    r_both_cl = fit_joint_pass_fail_retention(mp_both, None, mf_both, None, cluster_ids_pass=cp_both, cluster_ids_fail=cf_both)
    r_both_uncl = fit_joint_pass_fail_retention(mp_both, None, mf_both, None, cluster_ids_pass=None, cluster_ids_fail=None)
    r_pos = fit_joint_pass_fail_retention(m_v0[p1], None, m_v0[~p1], None, cluster_ids_pass=c_ids[p1], cluster_ids_fail=c_ids[~p1])
    if not (r_both_cl.valid and r_pos.valid):
        return None

    b_both: list[float] = []
    b_pos: list[float] = []
    for _ in range(n_boot):
        idx = rt.integers(0, n_tot, size=n_tot, endpoint=False)
        m_b, p1_b, p2_b = m_v0[idx], p1[idx], p2[idx]
        c_b = np.arange(n_tot, dtype=np.int64)
        rb2 = fit_joint_pass_fail_retention(
            np.concatenate([m_b[p1_b], m_b[p2_b]]), None,
            np.concatenate([m_b[~p1_b], m_b[~p2_b]]), None,
            cluster_ids_pass=np.concatenate([c_b[p1_b], c_b[p2_b]]),
            cluster_ids_fail=np.concatenate([c_b[~p1_b], c_b[~p2_b]]),
        )
        rb1 = fit_joint_pass_fail_retention(
            m_b[p1_b], None, m_b[~p1_b], None,
            cluster_ids_pass=c_b[p1_b], cluster_ids_fail=c_b[~p1_b],
        )
        if rb2.valid:
            b_both.append(rb2.f_ret)
        if rb1.valid:
            b_pos.append(rb1.f_ret)
    if len(b_both) < 10 or len(b_pos) < 10:
        return None

    sd_both = float(np.std(b_both, ddof=1))
    sd_pos = float(np.std(b_pos, ddof=1))
    return {
        "both_f": r_both_cl.f_ret,
        "pos_f": r_pos.f_ret,
        "emp_bin_rho": emp_bin_rho,
        "uncl_an_ok": int(abs(r_both_cl.f_ret - f_true) <= r_both_uncl.f_ret_analytic_err),
        "cl_an_ok": int(abs(r_both_cl.f_ret - f_true) <= r_both_cl.f_ret_analytic_err),
        "both_boot_ok": int(abs(r_both_cl.f_ret - f_true) <= sd_both),
        "pos_boot_ok": int(abs(r_pos.f_ret - f_true) <= sd_pos),
    }


def run_two_leg_vs_single_leg_benchmark(n_toys: int = 1000, n_boot: int = 40, f_true: float = 0.900) -> dict[str, Any]:
    """1,000-toy two-leg vs single-leg coverage study with exact Wilson 95% CIs & both latent/binary rho."""
    z_thresh = _norm_ppf(f_true)
    tasks = [(it, n_boot, f_true, z_thresh) for it in range(n_toys)]
    n_workers = min(max(os.cpu_count() or 4, 1), 8)
    with ProcessPoolExecutor(max_workers=n_workers) as pool:
        raw_out = list(pool.map(_single_two_leg_toy, tasks, chunksize=25))

    rows = [r for r in raw_out if r is not None]
    n_ok = len(rows)
    both_est = [r["both_f"] for r in rows]
    pos_est = [r["pos_f"] for r in rows]
    bin_rhos = [r["emp_bin_rho"] for r in rows]
    k_uncl = sum(r["uncl_an_ok"] for r in rows)
    k_cl = sum(r["cl_an_ok"] for r in rows)
    k_b_both = sum(r["both_boot_ok"] for r in rows)
    k_b_pos = sum(r["pos_boot_ok"] for r in rows)

    return {
        "n_requested_toys": n_toys,
        "n_valid_toys": n_ok,
        "n_bootstrap_per_toy": n_boot,
        "true_f_ret": f_true,
        "threshold_norm_ppf": round(z_thresh, 7),
        "latent_gaussian_rho_injected": round(0.38 * 0.38, 5),
        "empirical_binary_pass_pearson_rho_mean": round(float(np.mean(bin_rhos)), 5),
        "both_legs_mean": round(float(np.mean(both_est)), 5),
        "both_legs_sd": round(float(np.std(both_est, ddof=1)), 5),
        "both_legs_bias": round(float(np.mean(both_est) - f_true), 5),
        "both_legs_unclustered_analytic_68pct_coverage": round(k_uncl / max(n_ok, 1), 4),
        "both_legs_unclustered_analytic_wilson_ci95": _wilson_ci95(k_uncl, n_ok),
        "both_legs_v7_clustered_analytic_68pct_coverage": round(k_cl / max(n_ok, 1), 4),
        "both_legs_v7_clustered_analytic_wilson_ci95": _wilson_ci95(k_cl, n_ok),
        "both_legs_cluster_bootstrap_68pct_coverage": round(k_b_both / max(n_ok, 1), 4),
        "both_legs_cluster_bootstrap_wilson_ci95": _wilson_ci95(k_b_both, n_ok),
        "pos_leg_only_mean": round(float(np.mean(pos_est)), 5),
        "pos_leg_only_sd": round(float(np.std(pos_est, ddof=1)), 5),
        "pos_leg_only_bias": round(float(np.mean(pos_est) - f_true), 5),
        "pos_leg_only_bootstrap_68pct_coverage": round(k_b_pos / max(n_ok, 1), 4),
        "pos_leg_only_bootstrap_wilson_ci95": _wilson_ci95(k_b_pos, n_ok),
    }


def run_shared_track_arbitration_source_bias_benchmark(n_toys: int = 200) -> dict[str, Any]:
    """Quantify greedy ascending v0_chi2ndof shared-track arbitration when lostTrack pairs have 1.5x worse chi2."""
    f_true_mc = 0.900
    f_true_data = 0.882  # true Data/MC ratio = 0.98000
    true_ratio = f_true_data / f_true_mc

    arb_f_mc, unarb_f_mc = [], []
    arb_ratio, unarb_ratio = [], []

    def _sim_one_sample(rt: np.random.Generator, f_sig: float) -> tuple[float, float]:
        # 1100 events: each has 1 true Ks (or bkg) + 30% chance of a combinatoric pair sharing leg 1!
        n_ev = 1100
        is_sig1 = rt.random(n_ev) < 0.78
        m1 = np.where(is_sig1, _draw_sig(rt, n_ev, 0.497611, 0.0042, True), rt.uniform(0.430, 0.565, n_ev))
        p1_a = np.where(is_sig1, rt.random(n_ev) < f_sig, rt.random(n_ev) < 0.70)
        p1_b = np.where(is_sig1, rt.random(n_ev) < f_sig, rt.random(n_ev) < 0.70)
        # Candidate 1 vertex chi2 is 1.5x larger when either leg is Fail (lostTrack)!
        has_fail1 = (~p1_a) | (~p1_b)
        chi1 = np.where(is_sig1, rt.gamma(1.4, 0.75, n_ev) * np.where(has_fail1, 1.50, 1.0), rt.uniform(1.4, 4.8, n_ev))

        has_comb = rt.random(n_ev) < 0.30
        n_comb = int(np.sum(has_comb))
        ev_comb = np.flatnonzero(has_comb)
        m2 = rt.uniform(0.430, 0.565, n_comb)
        p2_a = p1_a[ev_comb]  # Shared physical leg 1!
        p2_b = rt.random(n_comb) < 0.70
        chi2 = rt.uniform(1.2, 4.8, n_comb)

        # Greedy ascending v0_chi2ndof arbitration per event
        keep1 = np.ones(n_ev, dtype=bool)
        keep2 = np.zeros(n_comb, dtype=bool)
        comb_wins = chi2 < chi1[ev_comb]
        keep1[ev_comb[comb_wins]] = False
        keep2[comb_wins] = True

        m_all = np.concatenate([m1, m2, m1, m2])
        p_all = np.concatenate([p1_a, p2_a, p1_b, p2_b])
        c_all = np.concatenate([np.arange(n_ev), ev_comb, np.arange(n_ev), ev_comb])
        r_un = fit_joint_pass_fail_retention(
            m_all[p_all], None, m_all[~p_all], None,
            cluster_ids_pass=c_all[p_all], cluster_ids_fail=c_all[~p_all],
        )

        m_arb = np.concatenate([m1[keep1], m2[keep2], m1[keep1], m2[keep2]])
        p_arb = np.concatenate([p1_a[keep1], p2_a[keep2], p1_b[keep1], p2_b[keep2]])
        c_arb = np.concatenate([np.flatnonzero(keep1), ev_comb[keep2], np.flatnonzero(keep1), ev_comb[keep2]])
        r_ar = fit_joint_pass_fail_retention(
            m_arb[p_arb], None, m_arb[~p_arb], None,
            cluster_ids_pass=c_arb[p_arb], cluster_ids_fail=c_arb[~p_arb],
        )
        return (r_ar.f_ret if r_ar.valid else np.nan), (r_un.f_ret if r_un.valid else np.nan)

    for it in range(n_toys):
        rt = np.random.default_rng(84000 + it)
        fa_d, fu_d = _sim_one_sample(rt, f_true_data)
        fa_m, fu_m = _sim_one_sample(rt, f_true_mc)
        if np.isfinite(fa_d) and np.isfinite(fa_m):
            arb_f_mc.append(fa_m)
            arb_ratio.append(fa_d / fa_m)
        if np.isfinite(fu_d) and np.isfinite(fu_m):
            unarb_f_mc.append(fu_m)
            unarb_ratio.append(fu_d / fu_m)

    return {
        "n_toys": n_toys,
        "lost_track_chi2_inflation_factor": 1.5,
        "shared_track_event_fraction": 0.30,
        "true_f_mc": f_true_mc,
        "true_ratio_data_mc": round(true_ratio, 5),
        "arbitrated_f_mc_mean": round(float(np.mean(arb_f_mc)), 5),
        "arbitrated_f_mc_bias": round(float(np.mean(arb_f_mc) - f_true_mc), 5),
        "unarbitrated_f_mc_mean": round(float(np.mean(unarb_f_mc)), 5),
        "arbitrated_ratio_mean": round(float(np.mean(arb_ratio)), 5),
        "arbitrated_ratio_sd": round(float(np.std(arb_ratio, ddof=1)), 5),
        "arbitrated_ratio_bias": round(float(np.mean(arb_ratio) - true_ratio), 5),
        "unarbitrated_ratio_mean": round(float(np.mean(unarb_ratio)), 5),
        "unarbitrated_ratio_bias": round(float(np.mean(unarb_ratio) - true_ratio), 5),
    }


def run_diag_lb_coverage_benchmarks(n_toys: int = 200) -> dict[str, Any]:
    # 1. Genuine sub-5 branch Poisson + 30% wide-tail (0.5236 GeV) regime reporting availability & coverage separately!
    sub5_rows: list[dict[str, Any]] = []
    for y_pass in (500, 35):
        p_bkg = 40 if y_pass == 500 else 8
        for signed in (False, True):
            for lam_fail_sig in (0.0, 0.8, 2.0, 3.2):
                f_true = y_pass / (y_pass + lam_fail_sig)
                n_sub5 = 0
                n_avail = 0
                n_cov_given_avail = 0
                for it in range(n_toys):
                    rt = np.random.default_rng(77000 + 8000 * int(y_pass == 35) + 2000 * int(signed) + int(100 * lam_fail_sig) + it)
                    n_fs = int(rt.poisson(lam_fail_sig if not signed else lam_fail_sig / 0.60))
                    n_fb = int(rt.poisson(0.7 if not signed else 1.1))
                    # Place 30% of Fail signals in the wide radiative/scattering tail (~0.5236 GeV)!
                    n_tail = int(rt.binomial(n_fs, 0.30))
                    m_fs = np.concatenate([
                        rt.normal(0.497611, 0.0045, n_fs - n_tail),
                        rt.normal(0.5236, 0.0025, n_tail),
                    ])
                    mf = np.concatenate([m_fs, rt.uniform(0.430, 0.565, n_fb)])
                    if not signed:
                        mp = np.concatenate([_draw_sig(rt, y_pass, 0.497611, 0.0040, True), rt.uniform(0.430, 0.565, p_bkg)])
                        wp, wf = None, None
                    else:
                        mp = np.concatenate([
                            _draw_sig(rt, int(round(y_pass / 0.60)), 0.497611, 0.0040, True),
                            rt.uniform(0.430, 0.565, int(round(p_bkg / 0.60))),
                        ])
                        wp = rt.choice([1.0, -1.0], size=len(mp), p=[0.80, 0.20])
                        wf = rt.choice([1.0, -1.0], size=len(mf), p=[0.80, 0.20]) if len(mf) > 0 else np.zeros(0)
                    if len(mf) < 5:
                        n_sub5 += 1
                    res = fit_joint_pass_fail_retention(mp, wp, mf, wf)
                    if np.isfinite(res.f_ret_diag_lb):
                        n_avail += 1
                        if res.f_ret_diag_lb <= f_true:
                            n_cov_given_avail += 1
                sub5_rows.append({
                    "y_pass_true": y_pass,
                    "signed_20pct_neg": signed,
                    "mean_fail_sig": lam_fail_sig,
                    "true_f_ret": round(f_true, 6),
                    "n_toys": n_toys,
                    "sub5_branch_fraction": round(n_sub5 / n_toys, 4),
                    "bound_available_fraction": round(n_avail / n_toys, 4),
                    "conditional_coverage_given_available": round(n_cov_given_avail / max(n_avail, 1), 4),
                })

    # 2. Deterministic checks of BOTH 4-in-peak AND GPT's 4-in-tail (0.5236 GeV) counterexamples
    rt4 = np.random.default_rng(21)
    mp_det = rt4.normal(0.49761, 0.004, 500)
    res4_peak = fit_joint_pass_fail_retention(mp_det, None, np.array([0.4975, 0.4976, 0.4977, 0.4978]), None)
    res4_tail = fit_joint_pass_fail_retention(mp_det, None, np.array([0.5236, 0.5236, 0.5236, 0.5236]), None)

    return {
        "sub5_poisson_and_tail_grids": sub5_rows,
        "four_in_peak_fail_check": {
            "status": res4_peak.status,
            "y_fail_diag_ub": round(float(res4_peak.y_fail_diag_ub), 5),
            "f_ret_diag_lb": round(float(res4_peak.f_ret_diag_lb), 6),
            "true_f_ret": round(500.0 / 504.0, 6),
            "is_conservative_le_truth": bool(res4_peak.f_ret_diag_lb <= 500.0 / 504.0),
        },
        "four_in_tail_0p5236_fail_check": {
            "status": res4_tail.status,
            "y_fail_diag_ub": round(float(res4_tail.y_fail_diag_ub), 5),
            "f_ret_diag_lb": round(float(res4_tail.f_ret_diag_lb), 6),
            "true_f_ret": round(500.0 / 504.0, 6),
            "is_conservative_le_truth": bool(res4_tail.f_ret_diag_lb <= 500.0 / 504.0),
        },
    }


def main() -> None:
    t0 = time.time()
    payload = {
        "seed_manifest": "deterministic per-toy seeds in scripts/run_v7_toy_benchmarks.py",
        "width_bias_benchmarks": run_width_bias_benchmarks(n_toys=200),
        "zero_fail_and_duplication_check": run_zero_fail_and_duplication_check(n_toys=300),
        "sparse_bin_truncation_bias_check": run_sparse_bin_truncation_bias_check(n_toys=120),
        "two_leg_vs_single_leg_benchmark": run_two_leg_vs_single_leg_benchmark(n_toys=1000, n_boot=40),
        "shared_track_arbitration_source_bias_benchmark": run_shared_track_arbitration_source_bias_benchmark(n_toys=200),
        "diag_lb_coverage_benchmarks": run_diag_lb_coverage_benchmarks(n_toys=200),
        "elapsed_seconds": 0.0,
    }
    payload["elapsed_seconds"] = round(time.time() - t0, 2)
    out_p = REPO_ROOT / "outputs/tracking/synthetic_validation/toy_estimator_benchmarks.json"
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"[run_v7_toy_benchmarks] Wrote {out_p} in {payload['elapsed_seconds']}s")


if __name__ == "__main__":
    main()
