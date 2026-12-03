"""Whole-event cluster bootstrap engine over unique (run, lumi, event) records (v6).

Fixes from independent v5 audit (Agent B Method #3):
  1. Never overwrites a bin's marginal bootstrap SD (`marginal_sd`) with a subset-dependent SD!
     Marginal bin errors depend strictly on that bin's own finite bootstrap replicas.
  2. Determines the final valid bin set FIRST (after marginal replica fraction AND `max_rel_err`),
     then computes the joint common-replica PSD Gram covariance block on that fixed bin set,
     exporting explicit `n_common_valid_replicas` and `joint_cov_valid` flags!
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace

import numpy as np

from src.preprocess.root_io import CAND_COLS, EVENT_COLS, PilotSampleData, cand_col_dtype, event_col_dtype
from src.unfolding.pilot_estimators import (
    RadialBinRecord,
    RetentionBinRecord,
    build_daughter_probes,
    evaluate_measurement_a_radial,
    evaluate_measurement_b_1d,
)
from src.utils.config_loader import PilotGrid


class EventClusterIndexer:
    """Pre-indexes a PilotSampleData by event_idx once for O(N_ev + N_cand) vectorized resampling."""

    def __init__(self, sample: PilotSampleData, event_weights: np.ndarray, in_jet_k0s_only: bool = True) -> None:
        self.sample = sample
        self.event_weights = np.asarray(event_weights, dtype=np.float64)
        self.n_events = len(sample.events["run"])

        cands = sample.candidates
        eidx = cands["event_idx"]
        if in_jet_k0s_only and len(eidx) > 0:
            keep = (cands["v0_type"] == 1) & (cands["v0_jetIdx"] >= 0)
            cands = {k: v[keep] for k, v in cands.items()}
            eidx = cands["event_idx"]

        if len(eidx) > 0 and self.n_events > 0:
            order = np.argsort(eidx, kind="mergesort")
            self.sorted_cands = {k: v[order] for k, v in cands.items()}
            sorted_e = self.sorted_cands["event_idx"]
            ev_range = np.arange(self.n_events, dtype=np.int64)
            self.starts = np.searchsorted(sorted_e, ev_range, side="left")
            self.counts = np.searchsorted(sorted_e, ev_range, side="right") - self.starts
        else:
            self.sorted_cands = {k: np.zeros(0, dtype=cand_col_dtype(k)) for k in CAND_COLS}
            self.starts = np.zeros(self.n_events, dtype=np.int64)
            self.counts = np.zeros(self.n_events, dtype=np.int64)

    def resample_with_indices(self, drawn_ev: np.ndarray) -> tuple[PilotSampleData, np.ndarray]:
        """Materialize a resampled PilotSampleData for a given drawn_ev integer array."""
        if len(drawn_ev) == 0 or self.n_events == 0:
            empty_ev = {k: np.zeros(0, dtype=event_col_dtype(k)) for k in EVENT_COLS}
            empty_c = {k: np.zeros(0, dtype=cand_col_dtype(k)) for k in CAND_COLS}
            return (
                PilotSampleData(
                    is_mc=self.sample.is_mc,
                    n_processed_raw=self.sample.n_processed_raw,
                    gen_sumw=self.sample.gen_sumw,
                    gen_sumw2=self.sample.gen_sumw2,
                    fast_filter_audit_all=self.sample.fast_filter_audit_all,
                    fast_filter_audit_passed=self.sample.fast_filter_audit_passed,
                    file_size_bytes=self.sample.file_size_bytes,
                    events=empty_ev,
                    candidates=empty_c,
                    pf_identity_audit=dict(self.sample.pf_identity_audit),
                    event_audit=dict(self.sample.event_audit),
                    vtx_pair_audit=dict(self.sample.vtx_pair_audit),
                    visited_lumis=self.sample.visited_lumis.copy(),
                ),
                np.zeros(0, dtype=np.float64),
            )

        new_events = {k: v[drawn_ev] for k, v in self.sample.events.items()}
        new_weights = self.event_weights[drawn_ev]

        k = self.counts[drawn_ev]
        non_empty = k > 0
        total_c = int(np.sum(k[non_empty]))
        if total_c == 0:
            new_cands = {col: np.zeros(0, dtype=cand_col_dtype(col)) for col in CAND_COLS}
        else:
            s_ne = self.starts[drawn_ev[non_empty]]
            k_ne = k[non_empty]
            new_eidx_ne = np.flatnonzero(non_empty)
            offsets = np.cumsum(k_ne) - k_ne
            within = np.arange(total_c, dtype=np.int64) - np.repeat(offsets, k_ne)
            flat_cidx = np.repeat(s_ne, k_ne) + within
            flat_new_eidx = np.repeat(new_eidx_ne, k_ne)

            new_cands = {col: v[flat_cidx] for col, v in self.sorted_cands.items()}
            new_cands["event_idx"] = flat_new_eidx.astype(np.int64, copy=False)

        resampled = PilotSampleData(
            is_mc=self.sample.is_mc,
            n_processed_raw=self.sample.n_processed_raw,
            gen_sumw=self.sample.gen_sumw,
            gen_sumw2=self.sample.gen_sumw2,
            fast_filter_audit_all=self.sample.fast_filter_audit_all,
            fast_filter_audit_passed=self.sample.fast_filter_audit_passed,
            file_size_bytes=self.sample.file_size_bytes,
            events=new_events,
            candidates=new_cands,
            pf_identity_audit=dict(self.sample.pf_identity_audit),
            event_audit=dict(self.sample.event_audit),
            vtx_pair_audit=dict(self.sample.vtx_pair_audit),
            visited_lumis=self.sample.visited_lumis.copy(),
        )
        return resampled, new_weights

    def resample(self, rng: np.random.Generator) -> tuple[PilotSampleData, np.ndarray]:
        """Draw N_events whole events with replacement, keeping each event's V0 candidates clustered."""
        if self.n_events == 0:
            return self.resample_with_indices(np.zeros(0, dtype=np.int64))
        drawn_ev = rng.integers(0, self.n_events, size=self.n_events, endpoint=False)
        return self.resample_with_indices(drawn_ev)


@dataclass
class BootstrapSummary:
    n_replicas: int
    min_valid_replica_fraction: float
    radial_records: list[RadialBinRecord]
    cov_radial_double_ratio: np.ndarray
    retention_by_axis: dict[str, list[RetentionBinRecord]]
    cov_retention_ratio_by_axis: dict[str, np.ndarray]
    radial_n_common_replicas: int = 0
    radial_joint_cov_valid: bool = False
    retention_n_common_by_axis: dict[str, int] = field(default_factory=dict)
    retention_joint_cov_valid_by_axis: dict[str, bool] = field(default_factory=dict)


def _marginal_sd_and_vfrac(replicas_matrix: np.ndarray, min_frac: float = 0.80) -> tuple[np.ndarray, np.ndarray]:
    """Compute strictly column-marginal bootstrap SD and valid-replica fraction (subset-invariant!)."""
    n_rep, n_bins = replicas_matrix.shape
    min_req = max(10, int(np.ceil(min_frac * max(n_rep, 1))))
    sd = np.full(n_bins, np.nan, dtype=np.float64)
    vfrac = np.zeros(n_bins, dtype=np.float64)
    if n_rep == 0 or n_bins == 0:
        return sd, vfrac
    for i in range(n_bins):
        vi = np.isfinite(replicas_matrix[:, i])
        ni = int(np.sum(vi))
        vfrac[i] = ni / n_rep
        if ni >= min_req:
            sd[i] = float(np.std(replicas_matrix[vi, i], ddof=1))
    return sd, vfrac


def _joint_psd_cov_for_cols(
    replicas_matrix: np.ndarray,
    final_cols: list[int],
    min_frac: float = 0.80,
) -> tuple[np.ndarray, int, bool]:
    """Evaluate PSD Gram covariance on a fixed final column list, reporting n_common & availability."""
    n_rep, n_bins = replicas_matrix.shape
    min_req = max(10, int(np.ceil(min_frac * max(n_rep, 1))))
    cov = np.full((n_bins, n_bins), np.nan, dtype=np.float64)
    if n_rep == 0 or not final_cols:
        return cov, 0, False

    sub = replicas_matrix[:, final_cols]
    common_ok = np.all(np.isfinite(sub), axis=1)
    n_common = int(np.sum(common_ok))
    if n_common < min_req:
        return cov, n_common, False

    centered = sub[common_ok] - np.mean(sub[common_ok], axis=0, keepdims=True)
    c_sub = (centered.T @ centered) / max(n_common - 1, 1)
    for idx_a, col_a in enumerate(final_cols):
        for idx_b, col_b in enumerate(final_cols):
            cov[col_a, col_b] = float(c_sub[idx_a, idx_b])
    return cov, n_common, True


def _psd_common_cov(replicas_matrix: np.ndarray, min_frac: float = 0.80) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Backward-compatible wrapper returning (marginal_sd, vfrac, joint_psd_cov) without overwriting marginal_sd."""
    sd, vfrac = _marginal_sd_and_vfrac(replicas_matrix, min_frac=min_frac)
    sup_cols = [i for i in range(len(sd)) if np.isfinite(sd[i])]
    cov, _, _ = _joint_psd_cov_for_cols(replicas_matrix, sup_cols, min_frac=min_frac)
    return sd, vfrac, cov


def bootstrap_pilot_measurements(
    data_sample: PilotSampleData,
    mc_sample: PilotSampleData,
    mc_event_weights: np.ndarray,
    grid: PilotGrid,
    axes_specs: dict[str, np.ndarray],
    n_replicas: int = 120,
    seed: int = 20241127,
    min_valid_replica_fraction: float = 0.80,
    require_partner_pass: bool = False,
    deduplicate_shared_tracks: bool = True,
    fit_method_a: str = "nominal",
    fit_method_b: str = "joint_fit",
    allow_independent_sigma: bool = True,
    reweight_parent_kinematics: bool = False,
    data_event_weights: np.ndarray | None = None,
) -> BootstrapSummary:
    """Run central fits + whole-event bootstrap replicas independently in Data and signed-weight MC."""
    w_data = np.ones(len(data_sample.events["run"]), dtype=np.float64) if data_event_weights is None else np.asarray(data_event_weights, dtype=np.float64)
    w_mc = np.asarray(mc_event_weights, dtype=np.float64)

    central_a = evaluate_measurement_a_radial(
        data_sample, mc_sample, w_mc, grid,
        fit_method=fit_method_a,
        reweight_parent_kinematics=reweight_parent_kinematics,
        data_event_weights=w_data,
    )
    probes_d0 = build_daughter_probes(
        data_sample, w_data, require_partner_pass=require_partner_pass,
        deduplicate_shared_tracks=deduplicate_shared_tracks,
        min_lxy_sig=grid.min_lxy_sig,
        min_partner_dxy_sig=grid.min_partner_dxy_sig_meas_b,
    )
    probes_m0 = build_daughter_probes(
        mc_sample, w_mc, require_partner_pass=require_partner_pass,
        deduplicate_shared_tracks=deduplicate_shared_tracks,
        min_lxy_sig=grid.min_lxy_sig,
        min_partner_dxy_sig=grid.min_partner_dxy_sig_meas_b,
    )
    central_b: dict[str, list[RetentionBinRecord]] = {
        ax: evaluate_measurement_b_1d(
            probes_d0, probes_m0, ax, edges, grid,
            fit_method=fit_method_b, allow_independent_sigma=allow_independent_sigma,
        )
        for ax, edges in axes_specs.items()
    }

    n_rad = len(central_a)
    if len(data_sample.events["run"]) == 0 or len(mc_sample.events["run"]) == 0 or n_replicas <= 0:
        empty_a = [
            replace(r, valid=False, status=f"{r.status}|empty_sample", double_ratio=np.nan, double_ratio_boot_err=np.nan, valid_boot_fraction=0.0)
            for r in central_a
        ]
        empty_b = {
            ax: [
                replace(rb, valid=False, status=f"{rb.status}|empty_sample", ratio_data_mc=np.nan, ratio_boot_err=np.nan, valid_boot_fraction=0.0)
                for rb in recs
            ]
            for ax, recs in central_b.items()
        }
        return BootstrapSummary(
            n_replicas=n_replicas,
            min_valid_replica_fraction=min_valid_replica_fraction,
            radial_records=empty_a,
            cov_radial_double_ratio=np.full((n_rad, n_rad), np.nan),
            retention_by_axis=empty_b,
            cov_retention_ratio_by_axis={ax: np.full((len(recs), len(recs)), np.nan) for ax, recs in central_b.items()},
            radial_n_common_replicas=0,
            radial_joint_cov_valid=False,
            retention_n_common_by_axis={ax: 0 for ax in central_b},
            retention_joint_cov_valid_by_axis={ax: False for ax in central_b},
        )

    idx_d = EventClusterIndexer(data_sample, w_data)
    idx_m = EventClusterIndexer(mc_sample, w_mc)
    rng = np.random.default_rng(seed)

    rep_rad = np.full((n_replicas, n_rad), np.nan, dtype=np.float64)
    rep_fd: dict[str, np.ndarray] = {ax: np.full((n_replicas, len(recs)), np.nan) for ax, recs in central_b.items()}
    rep_fm: dict[str, np.ndarray] = {ax: np.full((n_replicas, len(recs)), np.nan) for ax, recs in central_b.items()}
    rep_rat: dict[str, np.ndarray] = {ax: np.full((n_replicas, len(recs)), np.nan) for ax, recs in central_b.items()}

    for irep in range(n_replicas):
        ds_r, wd_r = idx_d.resample(rng)
        ms_r, wm_r = idx_m.resample(rng)

        rec_a = evaluate_measurement_a_radial(
            ds_r, ms_r, wm_r, grid,
            fit_method=fit_method_a,
            reweight_parent_kinematics=reweight_parent_kinematics,
            data_event_weights=wd_r,
        )
        for b, r in enumerate(rec_a):
            if r.valid:
                rep_rad[irep, b] = r.double_ratio

        pd_r = build_daughter_probes(
            ds_r, wd_r, require_partner_pass=require_partner_pass,
            deduplicate_shared_tracks=deduplicate_shared_tracks,
            min_lxy_sig=grid.min_lxy_sig,
            min_partner_dxy_sig=grid.min_partner_dxy_sig_meas_b,
        )
        pm_r = build_daughter_probes(
            ms_r, wm_r, require_partner_pass=require_partner_pass,
            deduplicate_shared_tracks=deduplicate_shared_tracks,
            min_lxy_sig=grid.min_lxy_sig,
            min_partner_dxy_sig=grid.min_partner_dxy_sig_meas_b,
        )
        for ax, edges in axes_specs.items():
            rec_b = evaluate_measurement_b_1d(
                pd_r, pm_r, ax, edges, grid,
                fit_method=fit_method_b, allow_independent_sigma=allow_independent_sigma,
            )
            for b, rb in enumerate(rec_b):
                if np.isfinite(rb.f_data):
                    rep_fd[ax][irep, b] = rb.f_data
                if np.isfinite(rb.f_mc):
                    rep_fm[ax][irep, b] = rb.f_mc
                if rb.valid:
                    rep_rat[ax][irep, b] = rb.ratio_data_mc

    sd_rad, vf_rad = _marginal_sd_and_vfrac(rep_rad, min_frac=min_valid_replica_fraction)
    ref_boot_ok = (vf_rad[grid.ref_r_bin] >= min_valid_replica_fraction) if grid.ref_r_bin < n_rad else False
    updated_a: list[RadialBinRecord] = []
    final_rad_cols: list[int] = []
    for b, rec in enumerate(central_a):
        if b == grid.ref_r_bin:
            if rec.valid and ref_boot_ok:
                updated_a.append(replace(rec, double_ratio_boot_err=0.0, valid_boot_fraction=float(vf_rad[b])))
                final_rad_cols.append(b)
            else:
                updated_a.append(replace(
                    rec, valid=False, status=f"insufficient_data_ref_boot_frac={vf_rad[b]:.2f}",
                    double_ratio=np.nan, double_ratio_boot_err=np.nan, valid_boot_fraction=float(vf_rad[b]),
                ))
        elif rec.valid and ref_boot_ok and np.isfinite(sd_rad[b]):
            boot_ok = (sd_rad[b] / max(abs(rec.double_ratio), 1e-9)) <= grid.max_rel_err
            if boot_ok:
                final_rad_cols.append(b)
            updated_a.append(replace(
                rec,
                valid=boot_ok,
                status="ok" if boot_ok else "boot_rel_err_exceeds_gate",
                double_ratio=rec.double_ratio if boot_ok else np.nan,
                double_ratio_boot_err=sd_rad[b] if boot_ok else np.nan,
                valid_boot_fraction=float(vf_rad[b]),
            ))
        else:
            updated_a.append(replace(
                rec, valid=False, status=f"{rec.status}|boot_valid_frac={vf_rad[b]:.2f}",
                double_ratio=np.nan, double_ratio_boot_err=np.nan, valid_boot_fraction=float(vf_rad[b]),
            ))

    cov_rad, n_com_rad, rad_cov_ok = _joint_psd_cov_for_cols(rep_rad, final_rad_cols, min_frac=min_valid_replica_fraction)
    if rad_cov_ok and grid.ref_r_bin in final_rad_cols:
        cov_rad[grid.ref_r_bin, final_rad_cols] = 0.0
        cov_rad[final_rad_cols, grid.ref_r_bin] = 0.0

    updated_b: dict[str, list[RetentionBinRecord]] = {}
    cov_b: dict[str, np.ndarray] = {}
    n_com_b: dict[str, int] = {}
    cov_ok_b: dict[str, bool] = {}
    for ax, recs in central_b.items():
        sd_fd, _ = _marginal_sd_and_vfrac(rep_fd[ax], min_frac=min_valid_replica_fraction)
        sd_fm, _ = _marginal_sd_and_vfrac(rep_fm[ax], min_frac=min_valid_replica_fraction)
        sd_rt, vf_rt = _marginal_sd_and_vfrac(rep_rat[ax], min_frac=min_valid_replica_fraction)
        out_ax: list[RetentionBinRecord] = []
        final_ax_cols: list[int] = []
        for b, rb in enumerate(recs):
            ok = rb.valid and np.isfinite(sd_rt[b]) and (sd_rt[b] / max(abs(rb.ratio_data_mc), 1e-9) <= grid.max_rel_err)
            if ok:
                final_ax_cols.append(b)
            st = "ok" if ok else (rb.status if not rb.valid else (f"insufficient_data_boot_frac={vf_rt[b]:.2f}" if not np.isfinite(sd_rt[b]) else "boot_rel_err_exceeds_gate"))
            out_ax.append(replace(
                rb,
                valid=ok,
                status=st,
                f_data_boot_err=sd_fd[b] if np.isfinite(sd_fd[b]) else np.nan,
                f_mc_boot_err=sd_fm[b] if np.isfinite(sd_fm[b]) else np.nan,
                ratio_data_mc=rb.ratio_data_mc if ok else np.nan,
                ratio_boot_err=sd_rt[b] if ok else np.nan,
                valid_boot_fraction=float(vf_rt[b]),
            ))
        c_rt, nc_ax, ok_ax = _joint_psd_cov_for_cols(rep_rat[ax], final_ax_cols, min_frac=min_valid_replica_fraction)
        cov_b[ax] = c_rt
        n_com_b[ax] = nc_ax
        cov_ok_b[ax] = ok_ax
        updated_b[ax] = out_ax

    return BootstrapSummary(
        n_replicas=n_replicas,
        min_valid_replica_fraction=min_valid_replica_fraction,
        radial_records=updated_a,
        cov_radial_double_ratio=cov_rad,
        retention_by_axis=updated_b,
        cov_retention_ratio_by_axis=cov_b,
        radial_n_common_replicas=n_com_rad,
        radial_joint_cov_valid=rad_cov_ok,
        retention_n_common_by_axis=n_com_b,
        retention_joint_cov_valid_by_axis=cov_ok_b,
    )
