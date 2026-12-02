"""Stream deduplication, Golden JSON certification, strict signed MC normalization, and pixel windows (v6)."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np


def deduplicate_muon_streams(
    run: np.ndarray,
    lumi: np.ndarray,
    event: np.ndarray,
    stream_priority: np.ndarray | None = None,
) -> np.ndarray:
    """Return boolean mask keeping each unique (run, luminosityBlock, event) once across Muon0/Muon1."""
    n = len(run)
    if n == 0:
        return np.zeros(0, dtype=bool)

    order = np.arange(n) if stream_priority is None else np.argsort(stream_priority, kind="mergesort")
    keys = np.empty(n, dtype=[("r", "<u4"), ("l", "<u4"), ("e", "<u8")])
    keys["r"] = run[order].astype(np.uint32)
    keys["l"] = lumi[order].astype(np.uint32)
    keys["e"] = event[order].astype(np.uint64)

    _, first_idx = np.unique(keys, return_index=True)
    keep_sorted = np.zeros(n, dtype=bool)
    keep_sorted[first_idx] = True

    keep = np.zeros(n, dtype=bool)
    keep[order] = keep_sorted
    return keep


def apply_golden_json_mask(
    run: np.ndarray,
    lumi: np.ndarray,
    golden_json_path: str | Path,
) -> tuple[np.ndarray, int]:
    """Filter (run, lumi) arrays against a CMS Golden JSON file and count distinct certified blocks."""
    p = Path(golden_json_path)
    if not p.exists():
        raise FileNotFoundError(f"Golden JSON certification file not found: {p}")

    spec: dict[str, list[list[int]]] = json.loads(p.read_text(encoding="utf-8"))
    ranges_by_run: dict[int, list[tuple[int, int]]] = {
        int(r_str): [(int(iv[0]), int(iv[1])) for iv in intervals]
        for r_str, intervals in spec.items()
    }

    n = len(run)
    keep = np.zeros(n, dtype=bool)
    accepted_rl: set[tuple[int, int]] = set()
    for i in range(n):
        r_i = int(run[i])
        iv_list = ranges_by_run.get(r_i)
        if not iv_list:
            continue
        l_i = int(lumi[i])
        for lo, hi in iv_list:
            if lo <= l_i <= hi:
                keep[i] = True
                accepted_rl.add((r_i, l_i))
                break
    return keep, len(accepted_rl)


@dataclass
class MCWeightSummary:
    weights: np.ndarray
    gen_sumw: float
    gen_sumw2: float
    negative_weight_fraction: float
    pu_status: str
    pu_file_resolved: str | None = None
    pu_file_sha256: str | None = None
    pu_correction_key_used: str | None = None


def compute_mc_event_weights(
    gen_weight: np.ndarray,
    gen_sumw: float,
    xsec_pb: float = 1.0,
    lumi_pb: float = 1.0,
    pu_true_int: np.ndarray | None = None,
    jsonpog_pu_path: str | None = None,
    pu_correction_key: str | None = None,
    pu_variation: str = "nominal",
) -> MCWeightSummary:
    """Compute signed MC weights without clipping negative FxFx weights; record PU payload SHA256 & key."""
    if gen_sumw == 0.0:
        raise ValueError("gen_sumw is zero; pre-filter GenWeightCounter / h_genEventSumw is required.")

    gw = np.asarray(gen_weight, dtype=np.float64)
    neg_frac = float(np.mean(gw < 0.0)) if len(gw) > 0 else 0.0
    weights = (float(lumi_pb) * float(xsec_pb) / float(gen_sumw)) * gw
    pu_status = "unweighted_no_pu_file_requested"
    pu_resolved: str | None = None
    pu_sha: str | None = None
    chosen_key: str | None = None

    if jsonpog_pu_path is not None and str(jsonpog_pu_path).strip() != "":
        pu_file = Path(jsonpog_pu_path)
        if not pu_file.exists():
            raise FileNotFoundError(
                f"Explicitly requested pileup JSON does not exist: {pu_file}. "
                "Refusing to fall back silently to unit pileup weights."
            )
        if pu_true_int is None:
            raise ValueError("jsonpog_pu_path was supplied, but pu_true_int is None.")
        pu_resolved = str(pu_file.resolve())
        pu_sha = hashlib.sha256(pu_file.read_bytes()).hexdigest()

        import correctionlib  # type: ignore

        cset = correctionlib.CorrectionSet.from_file(str(pu_file))
        avail_keys = sorted(cset.keys())
        if not avail_keys:
            raise KeyError(f"No corrections found inside pileup JSON: {pu_file}")
        if pu_correction_key:
            if pu_correction_key not in cset:
                raise KeyError(f"Requested pu_correction_key '{pu_correction_key}' not in {avail_keys}")
            chosen_key = pu_correction_key
        elif len(avail_keys) == 1:
            chosen_key = avail_keys[0]
        else:
            raise ValueError(
                f"Multiple corrections {avail_keys} in {pu_file}; pass explicit --pu-key / pu_correction_key."
            )
        corr = cset[chosen_key]
        pu_w = np.asarray(corr.evaluate(pu_true_int.astype(np.float64), pu_variation), dtype=np.float64)
        if not np.all(np.isfinite(pu_w)):
            raise ValueError(f"Non-finite pileup weights returned by {chosen_key} ({pu_variation}).")
        weights = weights * pu_w
        pu_status = f"jsonpog_applied:{pu_file.name}:{chosen_key}:{pu_variation}"

    return MCWeightSummary(
        weights=weights,
        gen_sumw=float(gen_sumw),
        gen_sumw2=float(np.sum(gw * gw)),
        negative_weight_fraction=neg_frac,
        pu_status=pu_status,
        pu_file_resolved=pu_resolved,
        pu_file_sha256=pu_sha,
        pu_correction_key_used=chosen_key,
    )


def in_2024_affected_pixel_windows(
    eta: np.ndarray,
    phi: np.ndarray,
    run: np.ndarray | None = None,
    fpix_transition_run: int = 382795,
) -> tuple[np.ndarray, np.ndarray]:
    """Track-level 2024 BPix and FPix affected (eta, phi) windows from CMS-DP-2025-026."""
    in_bpix = (eta > -1.5) & (eta < -0.2) & (phi > -1.1) & (phi < -0.9)
    in_fpix = (eta < -1.4) & (phi > 2.5)
    if run is not None:
        in_fpix = in_fpix & (np.asarray(run) >= fpix_transition_run)
    return in_bpix, in_fpix
