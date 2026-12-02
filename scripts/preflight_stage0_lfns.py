#!/usr/bin/env python3
"""Stage-0 FWLite preflight check for all 3 distinct target LFNs on lxplus9 (CMSSW_15_0_6, v7).

Verifies BEFORE running cmsRun (closing all GPT v6 Blocker #2 & Minor findings):
  1. All 3 input URIs (`--muon0-uri`, `--muon1-uri`, `--dy-mc-uri`) are distinct non-empty files/LFNs.
  2. TriggerResults::HLT exists and EVERY observed HLT menu contains >=1 configured muon HLT prefix
     (evaluated per menu signature, independent of trigger accept bits!).
  3. TriggerResults::<met_process> exists and all 7 MET Flag_* names exist in every observed event.
  4. slimmedJetsPuppi, packedPFCandidates, and lostTracks handles are valid.
  5. Scans up to `--max-events` (default 200) and continues up to `--max-jet-scan-events` (default 2000)
     until >= `--min-eligible-jets` (default 1) eligible jet (pT > 30, |eta| < 2.4) with a finite [0, 1]
     `pfUnifiedParticleTransformerAK4DiscriminatorsJetTags:BvsAll` score is verified against native
     `jet.bDiscriminator()` within `1e-6` (`jets_checked == 0` fails as `inconclusive_zero_eligible_jets`!).
  6. Enforces an explicit `--duplicate-btag-policy {reject,allow_last_wins}` (default `reject`).
  7. On collision data LFNs, input LuminosityBlocks have > 0 certified overlap with `--golden-json`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
from pathlib import Path
from typing import Any, Iterable

REQ_HLT_PREFIXES = ("HLT_Mu17_TrkIsoVVL_Mu8_TrkIsoVVL_DZ_Mass3p8_v", "HLT_IsoMu24_v")
REQ_MET_FLAGS = (
    "Flag_goodVertices",
    "Flag_globalSuperTightHalo2016Filter",
    "Flag_EcalDeadCellTriggerPrimitiveFilter",
    "Flag_BadPFMuonFilter",
    "Flag_BadPFMuonDzFilter",
    "Flag_hfNoisyHitsFilter",
    "Flag_eeBadScFilter",
)
UPART_LABEL = "pfUnifiedParticleTransformerAK4DiscriminatorsJetTags:BvsAll"
PARITY_TOL = 1e-6


def _load_golden(path: str) -> dict[int, list[tuple[int, int]]]:
    spec = json.loads(Path(path).read_text(encoding="utf-8"))
    return {int(r): [(int(iv[0]), int(iv[1])) for iv in ivs] for r, ivs in spec.items()}


def _is_certified(run: int, lumi: int, golden: dict[int, list[tuple[int, int]]]) -> bool:
    for lo, hi in golden.get(int(run), []):
        if lo <= int(lumi) <= hi:
            return True
    return False


_HEX32_RE = re.compile(r"^[0-9a-fA-F]{32}$")


def _extract_valid_pset_hex32(hlt_prod: Any) -> str | None:
    """Extract a strictly validated 32-hex CMSSW ParameterSetID if available; reject cppyy reprs & raw binary."""
    if not hasattr(hlt_prod, "parameterSetID"):
        return None
    try:
        ps_obj = hlt_prod.parameterSetID()
        if ps_obj is None:
            return None
        # 1. CMSSW edm::Hash<1>::toString(std::string& out) out-parameter path in PyROOT/cppyy
        if hasattr(ps_obj, "toString"):
            try:
                import ROOT  # type: ignore

                out_s = ROOT.std.string()
                ps_obj.toString(out_s)
                cand = str(out_s).strip()
                if _HEX32_RE.fullmatch(cand):
                    return cand.lower()
            except TypeError:
                cand0 = str(ps_obj.toString()).strip()
                if _HEX32_RE.fullmatch(cand0):
                    return cand0.lower()
            except Exception:
                pass
        # 2. Direct string representation ONLY if it is an exact 32-character hexadecimal digest
        #    (rejects `<cppyy.gbl.edm.Hash<1> object at 0x...>` AND 16-byte raw binary `compactForm()`!)
        cand_str = str(ps_obj).strip()
        if _HEX32_RE.fullmatch(cand_str):
            return cand_str.lower()
        # 3. Raw 16-byte binary `compactForm()` -> convert raw bytes (never UTF-8 str!) to 32-char hex
        if hasattr(ps_obj, "compactForm"):
            cf = ps_obj.compactForm()
            if isinstance(cf, (bytes, bytearray)) and len(cf) == 16:
                return bytes(cf).hex()
    except Exception:
        return None
    return None


def _menu_identifier(hlt_prod: Any, menu_names: tuple[str, ...]) -> str:
    """Build deterministic per-menu signature anchored on length-prefixed path SHA-256 (+ optional 32-hex PSetID)."""
    hasher = hashlib.sha256()
    for nm in menu_names:
        enc = nm.encode("utf-8")
        hasher.update(f"{len(enc)}:".encode("ascii") + enc + b"\n")
    digest = hasher.hexdigest()[:16]
    pset_hex = _extract_valid_pset_hex32(hlt_prod)
    if pset_hex is not None:
        return f"pset_{pset_hex}_menu_sha256_{digest}"
    return f"menu_sha256_{digest}"


def inspect_stream_records(
    uri: str,
    is_mc: bool,
    met_process: str,
    golden: dict[int, list[tuple[int, int]]] | None,
    events_iter: Iterable[Any],
    lumis_iter: Iterable[Any] | None,
    handle_factory: Any,
    max_events: int = 200,
    max_jet_scan_events: int = 2000,
    min_eligible_jets: int = 1,
    duplicate_btag_policy: str = "reject",
    dataset_name: str = "",
    file_guid: str | None = None,
    process_history: list[str] | None = None,
) -> dict[str, Any]:
    """Core Stage-0 verifier over FWLite-shaped events and lumis (directly unit-testable with mocks)."""
    if duplicate_btag_policy not in ("reject", "allow_last_wins"):
        raise ValueError(f"Unsupported duplicate_btag_policy: {duplicate_btag_policy}")
    if max_events <= 0 or max_jet_scan_events < max_events or min_eligible_jets <= 0:
        raise ValueError("Require max_events > 0, max_jet_scan_events >= max_events, and min_eligible_jets >= 1.")

    lumi_total = 0
    lumi_certified = 0
    if not is_mc and lumis_iter is not None:
        for lm in lumis_iter:
            aux = lm.luminosityBlockAuxiliary()
            lumi_total += 1
            if golden and _is_certified(int(aux.run()), int(aux.luminosityBlock()), golden):
                lumi_certified += 1

    h_hlt, l_hlt = handle_factory("edm::TriggerResults"), ("TriggerResults", "", "HLT")
    h_met, l_met = handle_factory("edm::TriggerResults"), ("TriggerResults", "", met_process)
    h_jet, l_jet = handle_factory("std::vector<pat::Jet>"), ("slimmedJetsPuppi",)
    h_pf, l_pf = handle_factory("std::vector<pat::PackedCandidate>"), ("packedPFCandidates",)
    h_lt, l_lt = handle_factory("std::vector<pat::PackedCandidate>"), ("lostTracks",)

    n_visited = 0
    menus_observed: dict[str, dict[str, Any]] = {}
    hlt_union_matches: set[str] = set()
    missing_met_flags: set[str] = set()
    jets_checked = 0
    finite_bvsall_jets_checked = 0
    upart_sentinel_neg = 0
    upart_missing = 0
    upart_invalid = 0
    upart_duplicates = 0
    native_mismatch = 0
    failures: list[str] = []

    for ev in events_iter:
        if n_visited >= max_events and finite_bvsall_jets_checked >= min_eligible_jets:
            break
        if n_visited >= max_jet_scan_events:
            break
        n_visited += 1

        ev.getByLabel(l_hlt, h_hlt)
        if not h_hlt.isValid():
            failures.append("missing_TriggerResults_HLT")
            break
        hlt_prod = h_hlt.product()
        names_h = ev.object().triggerNames(hlt_prod)
        menu_tuple = tuple(str(names_h.triggerName(idx)) for idx in range(hlt_prod.size()))
        menu_id = _menu_identifier(hlt_prod, menu_tuple)
        if menu_id not in menus_observed:
            matched_here = sorted(
                nm for nm in menu_tuple if any(nm.startswith(pref) for pref in REQ_HLT_PREFIXES)
            )
            menus_observed[menu_id] = {
                "events": 0,
                "n_paths_in_menu": len(menu_tuple),
                "matched_hlt_paths": matched_here,
            }
            hlt_union_matches.update(matched_here)
        menus_observed[menu_id]["events"] += 1

        ev.getByLabel(l_met, h_met)
        if not h_met.isValid():
            failures.append(f"missing_TriggerResults_{met_process}")
            break
        names_m = ev.object().triggerNames(h_met.product())
        for flg in REQ_MET_FLAGS:
            if names_m.triggerIndex(flg) >= h_met.product().size():
                missing_met_flags.add(flg)

        ev.getByLabel(l_pf, h_pf)
        ev.getByLabel(l_lt, h_lt)
        ev.getByLabel(l_jet, h_jet)
        if not (h_pf.isValid() and h_lt.isValid() and h_jet.isValid()):
            failures.append("missing_slimmedJetsPuppi_or_packedPF_or_lostTracks")
            break

        for jet in h_jet.product():
            if jet.pt() <= 30.0 or abs(jet.eta()) >= 2.4:
                continue
            jets_checked += 1
            pairs = jet.getPairDiscri()
            matches = [float(kv.second) for kv in pairs if str(kv.first) == UPART_LABEL]
            if not matches:
                upart_missing += 1
                continue
            if len(matches) > 1:
                upart_duplicates += 1
            rev_val = matches[-1]
            nat_val = float(jet.bDiscriminator(UPART_LABEL))
            if (not math.isfinite(rev_val)) or (not math.isfinite(nat_val)):
                upart_invalid += 1
                continue
            if abs(rev_val - nat_val) > PARITY_TOL:
                native_mismatch += 1
            if 0.0 <= rev_val <= 1.0:
                finite_bvsall_jets_checked += 1
            elif rev_val in (-1.0, -10.0, -999.0, -1000.0):
                upart_sentinel_neg += 1
            else:
                upart_invalid += 1

    if n_visited == 0:
        failures.append("zero_events_in_file")
    if not menus_observed:
        failures.append("no_hlt_menus_observed")
    else:
        empty_menus = [mid for mid, info in menus_observed.items() if len(info["matched_hlt_paths"]) == 0]
        if empty_menus:
            failures.append(f"hlt_menu_missing_configured_paths:{empty_menus}")
    if missing_met_flags:
        failures.append(f"missing_MET_flags:{sorted(missing_met_flags)}")

    if upart_missing > 0 or upart_invalid > 0 or native_mismatch > 0:
        btag_status = "failed_btag_integrity_or_parity"
        failures.append(
            f"btag_error:missing={upart_missing},invalid={upart_invalid},native_mismatch={native_mismatch}"
        )
    elif upart_duplicates > 0 and duplicate_btag_policy == "reject":
        btag_status = "failed_duplicate_btag_labels_rejected"
        failures.append(f"duplicate_upart_labels_rejected:{upart_duplicates}")
    elif finite_bvsall_jets_checked < min_eligible_jets:
        btag_status = "inconclusive_zero_eligible_jets"
        failures.append(
            f"inconclusive_btag_evidence:finite_jets={finite_bvsall_jets_checked}<{min_eligible_jets}"
            f"(eligible_jets30={jets_checked},events_scanned={n_visited})"
        )
    else:
        btag_status = "verified"

    if (not is_mc) and golden is not None:
        if lumi_total <= 0:
            failures.append("zero_input_lumis_in_data_file")
        elif lumi_certified == 0:
            failures.append(f"zero_certified_lumis_out_of_{lumi_total}")

    return {
        "uri": uri,
        "dataset": dataset_name or None,
        "file_guid": file_guid,
        "process_history": process_history,
        "is_mc": is_mc,
        "ok": len(failures) == 0,
        "failures": failures,
        "events_inspected": n_visited,
        "input_lumis_total": lumi_total if not is_mc else None,
        "input_lumis_certified": lumi_certified if not is_mc else None,
        "observed_hlt_menus": menus_observed,
        "matched_hlt_paths": sorted(hlt_union_matches),
        "met_process": met_process,
        "btag_status": btag_status,
        "duplicate_btag_policy": duplicate_btag_policy,
        "parity_tolerance": PARITY_TOL,
        "jets30_inspected": jets_checked,
        "finite_bvsall_jets30_verified": finite_bvsall_jets_checked,
        "upart_sentinel_negative_jets": upart_sentinel_neg,
        "upart_duplicate_jets": upart_duplicates,
        "upart_native_mismatches": native_mismatch,
    }


def _extract_root_provenance(uri: str) -> tuple[str | None, list[str] | None]:
    """Best-effort extraction of EDM FileFormat/MetaData GUID and ProcessHistory names via PyROOT."""
    try:
        import ROOT  # type: ignore

        tf = ROOT.TFile.Open(uri)
        if not tf or tf.IsZombie():
            return None, None
        try:
            guid = str(tf.GetUUID().AsString()) if hasattr(tf, "GetUUID") else None
            procs: list[str] = []
            meta = tf.Get("MetaData")
            if meta and meta.GetBranch("ProcessHistory"):
                for row in meta:
                    try:
                        for ph in row.ProcessHistory:
                            if hasattr(ph, "processName"):
                                pname = str(ph.processName())
                                if pname and pname not in procs:
                                    procs.append(pname)
                            elif hasattr(ph, "second"):
                                for pconf in ph.second:
                                    pname = str(pconf.processName())
                                    if pname and pname not in procs:
                                        procs.append(pname)
                    except Exception:
                        break
                    break
            return guid, (procs if procs else None)
        finally:
            tf.Close()
    except Exception:
        return None, None


def inspect_lfn(
    uri: str,
    is_mc: bool,
    met_process: str,
    golden: dict[int, list[tuple[int, int]]] | None,
    max_events: int = 200,
    max_jet_scan_events: int = 2000,
    min_eligible_jets: int = 1,
    duplicate_btag_policy: str = "reject",
    dataset_name: str = "",
) -> dict[str, Any]:
    import ROOT  # type: ignore
    from DataFormats.FWLite import Events, Handle, Lumis  # type: ignore

    ROOT.gSystem.Load("libFWCoreFWLite.so")
    ROOT.FWLiteEnabler.enable()

    guid, proc_hist = _extract_root_provenance(uri)
    lumis = Lumis(uri) if not is_mc else None
    evs = Events(uri)
    return inspect_stream_records(
        uri=uri,
        is_mc=is_mc,
        met_process=met_process,
        golden=golden,
        events_iter=evs,
        lumis_iter=lumis,
        handle_factory=Handle,
        max_events=max_events,
        max_jet_scan_events=max_jet_scan_events,
        min_eligible_jets=min_eligible_jets,
        duplicate_btag_policy=duplicate_btag_policy,
        dataset_name=dataset_name,
        file_guid=guid,
        process_history=proc_hist,
    )


def validate_distinct_role_uris(muon0_uri: str, muon1_uri: str, dy_mc_uri: str) -> list[str]:
    uris = [("muon0", muon0_uri.strip()), ("muon1", muon1_uri.strip()), ("dy_mc", dy_mc_uri.strip())]
    errs: list[str] = []
    for role, u in uris:
        if not u or "<" in u or "VERIFY" in u:
            errs.append(f"invalid_or_placeholder_uri:{role}={u!r}")
    norm = [u for _, u in uris if u]
    if len(set(norm)) < 3:
        errs.append(f"non_distinct_role_uris:{dict(uris)}")
    return errs


def main() -> None:
    ap = argparse.ArgumentParser(description="Stage-0 FWLite LFN preflight validator (v7)")
    ap.add_argument("--muon0-uri", required=True)
    ap.add_argument("--muon1-uri", required=True)
    ap.add_argument("--dy-mc-uri", required=True)
    ap.add_argument("--muon0-dataset", default="")
    ap.add_argument("--muon1-dataset", default="")
    ap.add_argument("--dy-mc-dataset", default="")
    ap.add_argument("--golden-json", required=True)
    ap.add_argument("--met-process", default="RECO", help="Data MET-filter TriggerResults process (RECO for 2024 data)")
    ap.add_argument("--met-process-mc", default="PAT", help="MC MET-filter TriggerResults process (PAT for Summer24 MC)")
    ap.add_argument("--max-events", type=int, default=200)
    ap.add_argument("--max-jet-scan-events", type=int, default=2000)
    ap.add_argument("--min-eligible-jets", type=int, default=1)
    ap.add_argument(
        "--duplicate-btag-policy",
        choices=["reject", "allow_last_wins"],
        default="reject",
        help="Reject duplicate BvsAll labels by default until provenance confirms updated-tag appending",
    )
    ap.add_argument("--out-json", required=True)
    args = ap.parse_args()

    global_failures = validate_distinct_role_uris(args.muon0_uri, args.muon1_uri, args.dy_mc_uri)
    golden = _load_golden(args.golden_json)
    met_mc = args.met_process_mc.strip() or args.met_process

    if global_failures:
        payload: dict[str, Any] = {
            "stage0_all_ok": False,
            "global_failures": global_failures,
            "files": {},
        }
    else:
        reports = {
            "muon0": inspect_lfn(
                args.muon0_uri, False, args.met_process, golden,
                args.max_events, args.max_jet_scan_events, args.min_eligible_jets,
                args.duplicate_btag_policy, args.muon0_dataset,
            ),
            "muon1": inspect_lfn(
                args.muon1_uri, False, args.met_process, golden,
                args.max_events, args.max_jet_scan_events, args.min_eligible_jets,
                args.duplicate_btag_policy, args.muon1_dataset,
            ),
            "dy_mc": inspect_lfn(
                args.dy_mc_uri, True, met_mc, None,
                args.max_events, args.max_jet_scan_events, args.min_eligible_jets,
                args.duplicate_btag_policy, args.dy_mc_dataset,
            ),
        }
        guids = [r["file_guid"] for r in reports.values() if r.get("file_guid")]
        if len(guids) >= 2 and len(set(guids)) < len(guids):
            global_failures.append(f"duplicate_edm_file_guids:{guids}")
        all_ok = (len(global_failures) == 0) and all(r["ok"] for r in reports.values())
        payload = {
            "stage0_all_ok": all_ok,
            "global_failures": global_failures,
            "duplicate_btag_policy": args.duplicate_btag_policy,
            "parity_tolerance": PARITY_TOL,
            "files": reports,
        }

    out_p = Path(args.out_json)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps(payload, indent=2))
    if not payload["stage0_all_ok"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
