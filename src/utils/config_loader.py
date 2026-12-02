"""Configuration loading and pilot binning grids aligned with target_coverage.csv."""

from __future__ import annotations

import ast
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np


def _split_top_level(text: str, sep: str = ",") -> list[str]:
    parts: list[str] = []
    depth_sq, depth_cu = 0, 0
    in_quote: str | None = None
    buf: list[str] = []
    for ch in text:
        if in_quote:
            buf.append(ch)
            if ch == in_quote:
                in_quote = None
            continue
        if ch in ('"', "'"):
            in_quote = ch
            buf.append(ch)
        elif ch == "[":
            depth_sq += 1
            buf.append(ch)
        elif ch == "]":
            depth_sq -= 1
            buf.append(ch)
        elif ch == "{":
            depth_cu += 1
            buf.append(ch)
        elif ch == "}":
            depth_cu -= 1
            buf.append(ch)
        elif ch == sep and depth_sq == 0 and depth_cu == 0:
            parts.append("".join(buf).strip())
            buf = []
        else:
            buf.append(ch)
    if buf:
        parts.append("".join(buf).strip())
    return parts


def _parse_scalar(token: str) -> Any:
    token = token.strip()
    if not token or token in ("null", "~", "None"):
        return None
    if token in ("true", "True"):
        return True
    if token in ("false", "False"):
        return False
    if (token.startswith('"') and token.endswith('"')) or (token.startswith("'") and token.endswith("'")):
        return token[1:-1]
    if token.startswith("[") and token.endswith("]"):
        inner = token[1:-1].strip()
        return [] if not inner else [_parse_scalar(p) for p in _split_top_level(inner, ",")]
    if token.startswith("{") and token.endswith("}"):
        inner = token[1:-1].strip()
        if not inner:
            return {}
        out: dict[str, Any] = {}
        for part in _split_top_level(inner, ","):
            k, v = part.split(":", 1)
            out[str(_parse_scalar(k))] = _parse_scalar(v)
        return out
    try:
        return int(token)
    except ValueError:
        pass
    try:
        return float(token)
    except ValueError:
        pass
    try:
        return ast.literal_eval(token)
    except Exception:
        return token


def _strip_comment(line: str) -> str:
    in_quote: str | None = None
    for i, ch in enumerate(line):
        if in_quote:
            if ch == in_quote:
                in_quote = None
        elif ch in ('"', "'"):
            in_quote = ch
        elif ch == "#":
            return line[:i]
    return line


def _minimal_yaml_load(text: str) -> dict[str, Any]:
    cleaned: list[tuple[int, str]] = []
    for raw in text.splitlines():
        line = _strip_comment(raw).rstrip()
        if line.strip():
            cleaned.append((len(line) - len(line.lstrip(" ")), line.strip()))

    def parse_block(idx: int, min_indent: int) -> tuple[Any, int]:
        if idx >= len(cleaned) or cleaned[idx][0] < min_indent:
            return {}, idx
        first_indent, first_content = cleaned[idx]
        if first_content.startswith("- "):
            seq: list[Any] = []
            while idx < len(cleaned):
                ind, content = cleaned[idx]
                if ind != first_indent or not content.startswith("- "):
                    break
                item_str = content[2:].strip()
                if item_str:
                    seq.append(_parse_scalar(item_str))
                    idx += 1
                else:
                    sub, idx = parse_block(idx + 1, first_indent + 1)
                    seq.append(sub)
            return seq, idx

        mapping: dict[str, Any] = {}
        while idx < len(cleaned):
            ind, content = cleaned[idx]
            if ind != first_indent or content.startswith("- "):
                break
            key_part, val_part = content.split(":", 1)
            key = str(_parse_scalar(key_part))
            val_part = val_part.strip()
            if val_part:
                mapping[key] = _parse_scalar(val_part)
                idx += 1
            else:
                sub, idx = parse_block(idx + 1, first_indent + 1)
                mapping[key] = sub
        return mapping, idx

    result, _ = parse_block(0, 0)
    return result


def load_yaml_config(path: str | Path) -> dict[str, Any]:
    text = Path(path).read_text(encoding="utf-8")
    try:
        import yaml  # type: ignore

        return yaml.safe_load(text)
    except ImportError:
        return _minimal_yaml_load(text)


@dataclass(frozen=True)
class PilotGrid:
    """Coarse pilot binning for Measurement A (D(r)) and Measurement B (host-jet PF retention)."""

    r_pv_edges: np.ndarray
    ref_r_bin: int
    parent_pt_edges: np.ndarray
    parent_abseta_edges: np.ndarray
    daughter_pt_edges: np.ndarray
    daughter_abseta_edges: np.ndarray
    daughter_dxy_edges: np.ndarray
    third_dr_edges: np.ndarray
    partner_dr_edges: np.ndarray
    min_raw_per_bin: int
    min_fitted_sig: float
    min_fail_raw: int
    max_rel_err: float
    min_lxy_sig: float = 5.0
    min_daughter_dxy_sig_meas_a: float = 2.0
    min_partner_dxy_sig_meas_b: float = 2.0

    @classmethod
    def from_config(cls, cfg: dict[str, Any]) -> "PilotGrid":
        pb = cfg["pilot_binning"]
        vg = cfg["validity_gates"]
        kv = cfg.get("v0_reconstruction", {}).get("kalman_vertex", {})
        return cls(
            r_pv_edges=np.asarray(pb["r_pv_2d_edges_cm"], dtype=np.float64),
            ref_r_bin=int(pb["reference_r_bin_index"]),
            parent_pt_edges=np.asarray(pb["parent_pt_edges_gev"], dtype=np.float64),
            parent_abseta_edges=np.asarray(pb["parent_abseta_edges"], dtype=np.float64),
            daughter_pt_edges=np.asarray(pb["daughter_pt_edges_gev"], dtype=np.float64),
            daughter_abseta_edges=np.asarray(pb["daughter_abseta_edges"], dtype=np.float64),
            daughter_dxy_edges=np.asarray(pb["daughter_abs_dxy_edges_cm"], dtype=np.float64),
            third_dr_edges=np.asarray(pb["third_track_dr_edges"], dtype=np.float64),
            partner_dr_edges=np.asarray(pb["partner_dr_edges"], dtype=np.float64),
            min_raw_per_bin=int(vg["min_raw_candidates_per_bin"]),
            min_fitted_sig=float(vg["min_fitted_signal_per_bin"]),
            min_fail_raw=int(vg["min_fail_candidates_for_retention"]),
            max_rel_err=float(vg["max_rel_stat_error_supported"]),
            min_lxy_sig=float(kv.get("min_lxy_sig_nominal", 5.0)),
            min_daughter_dxy_sig_meas_a=float(kv.get("min_daughter_dxy_sig_meas_a", 2.0)),
            min_partner_dxy_sig_meas_b=float(kv.get("min_partner_dxy_sig_meas_b", 2.0)),
        )

    @staticmethod
    def digitize_strict(values: np.ndarray, edges: np.ndarray) -> np.ndarray:
        """Return bin index in [0 .. len(edges)-2], or -1 if outside [edges[0], edges[-1]) (never clamp!)."""
        idx = np.searchsorted(edges, values, side="right") - 1
        return np.where((idx >= 0) & (idx < len(edges) - 1), idx, -1)
