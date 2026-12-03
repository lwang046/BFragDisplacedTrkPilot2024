"""Comprehensive v7 unit & regression suite incorporating all GPT and AWS Quick v6 audit checks."""

from __future__ import annotations

import copy
import json
import math
import re
import subprocess
import sys
import tempfile
import unittest
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np

from scripts.preflight_stage0_lfns import UPART_LABEL, inspect_stream_records, validate_distinct_role_uris
from src.efficiency_and_validation import (
    compute_target_signal_coverage,
    generate_pilot_smoke_samples,
    run_heldout_mc_injection_suite,
)
from src.efficiency_and_validation.event_bootstrap import _joint_psd_cov_for_cols, _marginal_sd_and_vfrac
from src.efficiency_and_validation.injection_and_coverage import _apply_physical_track_retention_drop
from src.fitting import (
    estimate_gate_truncation_bias,
    fit_joint_pass_fail_retention,
    fit_k0s_mass_spectrum,
    fit_k0s_with_roofit,
    paired_sideband_yield,
)
from src.fitting.mass_fitter import _smooth_max
from src.preprocess import (
    CAND_COLS,
    EVENT_COLS,
    cand_col_dtype,
    compute_analytic_sweights,
    compute_mc_event_weights,
    filter_pilot_sample_by_events,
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

REPO_ROOT = Path(__file__).resolve().parents[1]


class _MockHandle:
    def __init__(self, ctype: str) -> None:
        self.ctype = ctype
        self._val: Any = None
        self._ok = False

    def set_product(self, val: Any, ok: bool = True) -> None:
        self._val = val
        self._ok = ok

    def isValid(self) -> bool:
        return self._ok

    def product(self) -> Any:
        return self._val


class _MockTrigProd:
    def __init__(self, names: list[str], pset_factory: Any = None) -> None:
        self.names = names
        self._pset_factory = pset_factory

    def size(self) -> int:
        return len(self.names)

    def parameterSetID(self) -> Any:
        if self._pset_factory is None:
            raise AttributeError("parameterSetID not provided on mock")
        return self._pset_factory() if callable(self._pset_factory) else self._pset_factory


class _MockTrigNames:
    def __init__(self, names: list[str]) -> None:
        self.names = names

    def triggerName(self, idx: int) -> str:
        return self.names[idx]

    def triggerIndex(self, name: str) -> int:
        return self.names.index(name) if name in self.names else len(self.names)


class _MockPair:
    def __init__(self, first: str, second: float) -> None:
        self.first = first
        self.second = second


class _MockJet:
    def __init__(self, pt: float, eta: float, pairs: list[tuple[str, float]], native_override: float | None = None) -> None:
        self._pt = pt
        self._eta = eta
        self._pairs = [_MockPair(k, v) for k, v in pairs]
        self._native = native_override

    def pt(self) -> float:
        return self._pt

    def eta(self) -> float:
        return self._eta

    def getPairDiscri(self) -> list[_MockPair]:
        return self._pairs

    def bDiscriminator(self, label: str) -> float:
        if self._native is not None:
            return self._native
        for p in reversed(self._pairs):
            if p.first == label:
                return p.second
        return -1000.0


class _MockEventObj:
    def triggerNames(self, prod: _MockTrigProd) -> _MockTrigNames:
        return _MockTrigNames(prod.names)


class _MockEvent:
    def __init__(self, hlt_names: list[str], met_names: list[str], jets: list[_MockJet], pset_factory: Any = None) -> None:
        self._hlt = _MockTrigProd(hlt_names, pset_factory=pset_factory)
        self._met = _MockTrigProd(met_names)
        self._jets = jets
        self._obj = _MockEventObj()

    def object(self) -> _MockEventObj:
        return self._obj

    def getByLabel(self, label: tuple[str, ...], handle: _MockHandle) -> None:
        if label[0] == "TriggerResults" and label[2] == "HLT":
            handle.set_product(self._hlt, True)
        elif label[0] == "TriggerResults":
            handle.set_product(self._met, True)
        elif label[0] == "slimmedJetsPuppi":
            handle.set_product(self._jets, True)
        else:
            handle.set_product([], True)


class _MockLumiAux:
    def __init__(self, r: int, l: int) -> None:
        self._r, self._l = r, l

    def run(self) -> int:
        return self._r

    def luminosityBlock(self) -> int:
        return self._l


class _MockLumi:
    def __init__(self, r: int, l: int) -> None:
        self._aux = _MockLumiAux(r, l)

    def luminosityBlockAuxiliary(self) -> _MockLumiAux:
        return self._aux


class TestRefactoredPilotSuiteV7(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.cfg_bins = load_yaml_config(REPO_ROOT / "configs/binning_and_cuts.yaml")
        cls.cfg_syst = load_yaml_config(REPO_ROOT / "configs/systematics.yaml")
        cls.grid = PilotGrid.from_config(cls.cfg_bins)
        cls.m0, cls.m1, cls.dy_mc = generate_pilot_smoke_samples(
            n_data_unique_z=6000, n_mc_z=14000, seed=424242
        )

    def test_cpp_and_python_branch_schema_and_cmssw_cfg_v7(self) -> None:
        cc_text = (REPO_ROOT / "cmssw_ntuplizer/plugins/DisplacedK0sBJetAnalyzer.cc").read_text(encoding="utf-8")
        ah_text = (REPO_ROOT / "cmssw_ntuplizer/plugins/AnalyzerHelpers.h").read_text(encoding="utf-8")
        bf_text = (REPO_ROOT / "cmssw_ntuplizer/plugins/BuildFile.xml").read_text(encoding="utf-8")
        cfg_text = (REPO_ROOT / "cmssw_ntuplizer/python/run2024_ntuplizer_cfg.py").read_text(encoding="utf-8")
        crab_text = (REPO_ROOT / "cmssw_ntuplizer/crab/submit_crab_2024.py").read_text(encoding="utf-8")
        man_text = (REPO_ROOT / ".work/tracking/pilot_commands_and_manifest.md").read_text(encoding="utf-8")

        # GPT v6 Blocker #1: zero PairDiscriVector anywhere; exact std::vector<std::pair<std::string, float>>& signature!
        self.assertNotIn("PairDiscriVector", cc_text)
        self.assertNotIn("PairDiscriVector", ah_text)
        self.assertIn("const std::vector<std::pair<std::string, float>>& pairs", ah_text)
        self.assertIn("pairs.rbegin()", ah_text)
        self.assertIn("regularizePackedTrackCovariance", ah_text)
        self.assertIn("lookupJetBDiscriminatorReverse", cc_text)
        self.assertNotIn("jet.bDiscriminator(", cc_text)
        self.assertIn('make<TH1D>("h_eventAudit"', cc_text)
        self.assertIn("13, 0.0, 13.0", cc_text)
        self.assertIn("14, 0.0, 14.0", cc_text)
        self.assertIn('make<TTree>("VisitedLumis"', cc_text)
        self.assertIn("!covFix.valid", cc_text)
        self.assertIn("FWCore/ServiceRegistry", bf_text)

        # Public CLI outputFile= parsing, set -euo pipefail, SCRAM local build, and /eos/user/${USER:0:1}/$USER
        self.assertNotIn("options._singletons", cfg_text)
        self.assertIn('raw_arg.startswith("outputFile=")', cfg_text)
        self.assertIn("eras.Run3_2024", cfg_text)
        self.assertIn("CHANGE_USER", crab_text)
        self.assertIn("set -euo pipefail", man_text)
        self.assertIn("${USER:0:1}/$USER", man_text)
        self.assertIn("--stage0-report", man_text)
        self.assertEqual(self.cfg_syst["downstream_reference_benchmark"]["target_tracks_csv"], "")

        # Zero "Garwood" mislabeling anywhere in active Python code
        for sub_p in list((REPO_ROOT / "src").rglob("*.py")) + list((REPO_ROOT / "scripts").rglob("*.py")):
            self.assertNotIn("garwood", sub_p.read_text(encoding="utf-8").lower(), msg=f"Found Garwood in {sub_p}")

        cpp_branches = set(re.findall(r'eventTree_->Branch\("([^"]+)"', cc_text))
        py_branches = (set(EVENT_COLS) | set(CAND_COLS)) - {"lumi", "event_idx"} | {"luminosityBlock"}
        self.assertEqual(cpp_branches - py_branches, set())
        self.assertEqual(py_branches - cpp_branches, set())
        self.assertEqual(len(cpp_branches), 99)

    def test_stage0_preflight_mock_fixtures_v7(self) -> None:
        # Closes GPT v6 Blocker #2:
        #   (a) Non-distinct URIs fail immediately
        self.assertTrue(len(validate_distinct_role_uris("root://a.root", "root://a.root", "root://c.root")) > 0)
        self.assertEqual(validate_distinct_role_uris("root://a.root", "root://b.root", "root://c.root"), [])

        met_7 = [
            "Flag_goodVertices", "Flag_globalSuperTightHalo2016Filter",
            "Flag_EcalDeadCellTriggerPrimitiveFilter", "Flag_BadPFMuonFilter",
            "Flag_BadPFMuonDzFilter", "Flag_hfNoisyHitsFilter", "Flag_eeBadScFilter",
        ]
        golden = {380346: [(1, 50)]}
        lumis_ok = [_MockLumi(380346, 12)]

        #   (b) Zero eligible jets MUST fail as inconclusive_zero_eligible_jets!
        ev_no_jet = [_MockEvent(["HLT_IsoMu24_v15"], met_7, [_MockJet(22.0, 0.5, [(UPART_LABEL, 0.2)])])]
        rep_no_jet = inspect_stream_records("root://m0.root", False, "PAT", golden, ev_no_jet, lumis_ok, _MockHandle)
        self.assertFalse(rep_no_jet["ok"])
        self.assertEqual(rep_no_jet["btag_status"], "inconclusive_zero_eligible_jets")

        #   (c) Two HLT menus where Menu 2 lacks configured muon paths MUST fail!
        ev_two_menus = [
            _MockEvent(["HLT_IsoMu24_v15"], met_7, [_MockJet(45.0, 0.5, [(UPART_LABEL, 0.25)])]),
            _MockEvent(["HLT_PFJet500_v9"], met_7, [_MockJet(45.0, 0.5, [(UPART_LABEL, 0.25)])]),
        ]
        rep_menus = inspect_stream_records("root://m0.root", False, "PAT", golden, ev_two_menus, lumis_ok, _MockHandle)
        self.assertFalse(rep_menus["ok"])
        self.assertTrue(any("hlt_menu_missing_configured_paths" in f for f in rep_menus["failures"]))

        #   (d) Duplicate BvsAll label rejected by default ("reject") and allowed when "allow_last_wins"
        ev_dup = [_MockEvent(["HLT_IsoMu24_v15"], met_7, [_MockJet(50.0, 0.2, [(UPART_LABEL, 0.1), (UPART_LABEL, 0.8)])])]
        rep_dup_rej = inspect_stream_records(
            "root://m0.root", False, "PAT", golden, ev_dup, lumis_ok, _MockHandle, duplicate_btag_policy="reject"
        )
        self.assertFalse(rep_dup_rej["ok"])
        rep_dup_ok = inspect_stream_records(
            "root://m0.root", False, "PAT", golden, ev_dup, lumis_ok, _MockHandle, duplicate_btag_policy="allow_last_wins"
        )
        self.assertTrue(rep_dup_ok["ok"])
        self.assertEqual(rep_dup_ok["upart_duplicate_jets"], 1)

        #   (e) AWS Quick Stage-0 finding: exercise `parameterSetID()` across ALL cppyy/compactForm failure modes!
        class _CppyyHashStub:
            def __init__(self, addr: str, compact_mode: str = "missing") -> None:
                self._addr = addr
                self._compact_mode = compact_mode

            def __str__(self) -> str:
                return f"<cppyy.gbl.edm.Hash<1> object at {self._addr}>"

            def compactForm(self) -> Any:
                if self._compact_mode == "throw":
                    raise TypeError("unbound compactForm in lightweight FWLite dictionary")
                if self._compact_mode == "raw_ascii_no_lt":
                    # Non-'<' 16-byte raw ASCII string that previously slipped past `not ps_id.startswith('<')`!
                    return "raw16bytes_no_lt"
                if self._compact_mode == "raw_bytes16":
                    return bytes.fromhex("0123456789abcdef0123456789abcdef")
                raise AttributeError("no compactForm")

        #     (e1) Fresh cppyy proxy addresses per event on IDENTICAL menu MUST coalesce into 1 deterministic key!
        ev_fresh_addrs = [
            _MockEvent(["HLT_IsoMu24_v21"], met_7, [_MockJet(45.0, 0.5, [(UPART_LABEL, 0.25)])], pset_factory=lambda: _CppyyHashStub("0x1001", "throw")),
            _MockEvent(["HLT_IsoMu24_v21"], met_7, [_MockJet(45.0, 0.5, [(UPART_LABEL, 0.25)])], pset_factory=lambda: _CppyyHashStub("0x1002", "raw_ascii_no_lt")),
        ]
        rep_fresh = inspect_stream_records("root://m0.root", False, "RECO", golden, ev_fresh_addrs, lumis_ok, _MockHandle)
        self.assertTrue(rep_fresh["ok"])
        self.assertEqual(len(rep_fresh["observed_hlt_menus"]), 1)
        only_key = next(iter(rep_fresh["observed_hlt_menus"]))
        self.assertTrue(only_key.startswith("menu_sha256_"), msg=f"Unexpected menu key: {only_key}")
        self.assertNotIn("<cppyy", only_key)
        self.assertNotIn("raw16bytes_no_lt", only_key)
        self.assertEqual(rep_fresh["observed_hlt_menus"][only_key]["events"], 2)

        #     (e2) IDENTICAL reused Handle buffer address (`0x1acda510`) across TWO DIFFERENT menus MUST NOT coalesce!
        ev_reused_buf = [
            _MockEvent(["HLT_IsoMu24_v21"], met_7, [_MockJet(45.0, 0.5, [(UPART_LABEL, 0.25)])], pset_factory=lambda: _CppyyHashStub("0x1acda510")),
            _MockEvent(["HLT_PFJet500_v9"], met_7, [_MockJet(45.0, 0.5, [(UPART_LABEL, 0.25)])], pset_factory=lambda: _CppyyHashStub("0x1acda510")),
        ]
        rep_reused = inspect_stream_records("root://m0.root", False, "RECO", golden, ev_reused_buf, lumis_ok, _MockHandle)
        self.assertFalse(rep_reused["ok"])
        self.assertEqual(len(rep_reused["observed_hlt_menus"]), 2)
        self.assertTrue(any("hlt_menu_missing_configured_paths" in f for f in rep_reused["failures"]))

        #     (e3) Valid 32-hex PSetID / 16-byte binary compactForm produces `pset_<32hex>_menu_sha256_<16hex>`!
        ev_hex = [
            _MockEvent(["HLT_IsoMu24_v21"], met_7, [_MockJet(45.0, 0.5, [(UPART_LABEL, 0.25)])], pset_factory=lambda: _CppyyHashStub("0x9999", "raw_bytes16")),
        ]
        rep_hex = inspect_stream_records("root://m0.root", False, "RECO", golden, ev_hex, lumis_ok, _MockHandle)
        self.assertTrue(rep_hex["ok"])
        hex_key = next(iter(rep_hex["observed_hlt_menus"]))
        self.assertTrue(hex_key.startswith("pset_0123456789abcdef0123456789abcdef_menu_sha256_"))

    def test_synthetic_shard_conservation_symmetric_pixel_and_track_identity(self) -> None:
        for lbl, sh in [("muon0", self.m0), ("muon1", self.m1), ("dy_mc", self.dy_mc)]:
            rep = validate_shard_engineering_integrity(sh, lbl)
            self.assertTrue(rep["engineering_ok"], msg=f"Shard {lbl} failed conservation: {rep['failures']}")

        merged = merge_and_deduplicate_streams([self.m0, self.m1], stream_priorities=[1, 2])
        self.assertEqual(len(merged.events["run"]), 6000)

        c = merged.candidates
        occ = defaultdict(set)
        for idx_c in range(len(c["event_idx"])):
            k1 = (int(c["event_idx"][idx_c]), int(c["d1_src"][idx_c]), int(c["d1_key"][idx_c]))
            k2 = (int(c["event_idx"][idx_c]), int(c["d2_src"][idx_c]), int(c["d2_key"][idx_c]))
            occ[k1].add((float(c["d1_pt_raw"][idx_c]), float(c["d1_eta"][idx_c]), float(c["d1_phi"][idx_c]), float(c["d1_dxy"][idx_c])))
            occ[k2].add((float(c["d2_pt_raw"][idx_c]), float(c["d2_eta"][idx_c]), float(c["d2_phi"][idx_c]), float(c["d2_dxy"][idx_c])))
        self.assertEqual(len({k: v for k, v in occ.items() if len(v) > 1}), 0)

        w_ev = np.ones(len(merged.events["run"]), dtype=np.float64)
        p_nom = build_daughter_probes(merged, w_ev)
        nom_keys = np.empty(len(p_nom["event_idx"]), dtype=[("e", "<i8"), ("s", "<i4"), ("k", "<i4")])
        nom_keys["e"], nom_keys["s"], nom_keys["k"] = p_nom["event_idx"], p_nom["src"], p_nom["key"]
        self.assertEqual(len(nom_keys), len(np.unique(nom_keys)))

        as_mc = copy.deepcopy(merged)
        as_mc.is_mc = True
        self.assertEqual(
            len(build_daughter_probes(merged, w_ev, exclude_affected_2024_pixel=True)["mass"]),
            len(build_daughter_probes(as_mc, w_ev, exclude_affected_2024_pixel=True)["mass"]),
        )

    def test_per_shard_certification_empty_lumis_nan_and_monotonicity_gates_v7(self) -> None:
        # Direct validator checks for NaN, monotonicity, corrupt BvsAll, and empty VisitedLumis (GPT Blocker #3)
        bad_nan = copy.deepcopy(self.m0)
        bad_nan.event_audit["hlt_product_missing"] = float("nan")
        self.assertFalse(validate_shard_engineering_integrity(bad_nan, "nan")["engineering_ok"])

        bad_mono = copy.deepcopy(self.m0)
        bad_mono.event_audit["hlt_passed"] = bad_mono.n_processed_raw + 1.0
        self.assertFalse(validate_shard_engineering_integrity(bad_mono, "mono")["engineering_ok"])

        bad_btag = copy.deepcopy(self.m0)
        bad_btag.event_audit["upart_bvsall_score_invalid"] = 1.0
        self.assertFalse(validate_shard_engineering_integrity(bad_btag, "btag")["engineering_ok"])

        def make_zero_z_shard(vis_arr: np.ndarray) -> Any:
            sh = filter_pilot_sample_by_events(self.m0, np.zeros(len(self.m0.events["run"]), dtype=bool))
            sh.n_processed_raw = 100.0
            sh.visited_lumis = vis_arr
            for k in sh.event_audit:
                sh.event_audit[k] = 0.0
            sh.event_audit["raw_events_visited"] = 100.0
            for k in sh.pf_identity_audit:
                sh.pf_identity_audit[k] = 0.0
            for k in sh.vtx_pair_audit:
                sh.vtx_pair_audit[k] = 0.0
            return sh

        m0_cert = make_zero_z_shard(np.array([[380346, 10], [380346, 11]], dtype=np.uint32))
        m1_cert = make_zero_z_shard(np.array([[380346, 12], [380346, 13]], dtype=np.uint32))
        m1_uncert = make_zero_z_shard(np.array([[380346, 99]], dtype=np.uint32))
        m0_empty_vis = make_zero_z_shard(np.zeros((0, 2), dtype=np.uint32))
        m1_empty_vis = make_zero_z_shard(np.zeros((0, 2), dtype=np.uint32))
        broken_hlt = copy.deepcopy(m0_cert)
        broken_hlt.event_audit["hlt_product_missing"] = 100.0

        one_mc_mask = np.zeros(len(self.dy_mc.events["run"]), dtype=bool)
        one_mc_mask[0] = True
        mc_sparse = filter_pilot_sample_by_events(self.dy_mc, one_mc_mask)
        mc_sparse.candidates = {k: np.zeros(0, dtype=cand_col_dtype(k)) for k in CAND_COLS}
        mc_sparse.n_processed_raw = 100.0
        for k in mc_sparse.event_audit:
            mc_sparse.event_audit[k] = 0.0
        mc_sparse.event_audit["raw_events_visited"] = 100.0
        mc_sparse.event_audit["hlt_passed"] = 5.0
        mc_sparse.event_audit["tight_zmumu_passed"] = 1.0
        for k in mc_sparse.pf_identity_audit:
            mc_sparse.pf_identity_audit[k] = 0.0
        for k in mc_sparse.vtx_pair_audit:
            mc_sparse.vtx_pair_audit[k] = 0.0

        with tempfile.TemporaryDirectory() as tmp:
            gj = Path(tmp) / "golden.json"
            gj.write_text(json.dumps({"380346": [[1, 50]]}), encoding="utf-8")
            p_m0_ok = Path(tmp) / "m0_ok.root"
            p_m1_ok = Path(tmp) / "m1_ok.root"
            p_m1_uncert = Path(tmp) / "m1_uncert.root"
            p_m0_empty = Path(tmp) / "m0_empty.root"
            p_m1_empty = Path(tmp) / "m1_empty.root"
            p_bad_hlt = Path(tmp) / "bad_hlt.root"
            p_mc_sp = Path(tmp) / "mc_sparse.root"
            for obj, pth in [
                (m0_cert, p_m0_ok), (m1_cert, p_m1_ok), (m1_uncert, p_m1_uncert),
                (m0_empty_vis, p_m0_empty), (m1_empty_vis, p_m1_empty),
                (broken_hlt, p_bad_hlt), (mc_sparse, p_mc_sp),
            ]:
                write_pilot_ntuple_root(obj, pth)

            def run_cli(extra_args: list[str], tag: str) -> subprocess.CompletedProcess[str]:
                return subprocess.run(
                    [
                        sys.executable, str(REPO_ROOT / "scripts/run_2024_pipeline.py"),
                        "--mode", "real-pilot",
                        "--golden-json", str(gj),
                        "--allow-unweighted-pu",
                        "--n-bootstrap", "10",
                        "--out-dir", str(Path(tmp) / f"out_{tag}"),
                        "--work-dir", str(Path(tmp) / f"work_{tag}"),
                        *extra_args,
                    ],
                    cwd=str(REPO_ROOT), capture_output=True, text=True, check=False,
                )

            # 1. Broken HLT shard MUST fail non-zero!
            r_hlt = run_cli(["--muon0-root", str(p_bad_hlt), "--muon1-root", str(p_m1_ok), "--dy-mc-root", str(p_mc_sp)], "hlt")
            self.assertNotEqual(r_hlt.returncode, 0)
            self.assertIn("hlt_product_missing=100", r_hlt.stderr)

            # 2. Mixed certification (Muon0 certified + Muon1 wholly uncertified) MUST fail non-zero!
            r_mix = run_cli(["--muon0-root", str(p_m0_ok), "--muon1-root", str(p_m1_uncert), "--dy-mc-root", str(p_mc_sp)], "mix")
            self.assertNotEqual(r_mix.returncode, 0)
            self.assertIn("muon1", r_mix.stderr)

            # 3. Empty VisitedLumis on 0-Z shards MUST fail non-zero!
            r_emp = run_cli(["--muon0-root", str(p_m0_empty), "--muon1-root", str(p_m1_empty), "--dy-mc-root", str(p_mc_sp)], "emp")
            self.assertNotEqual(r_emp.returncode, 0)
            self.assertIn("empty_visited_lumis_with_positive_raw_visits", r_emp.stderr)

            # 4. Failing Stage-0 report MUST block Step C!
            s0_bad = Path(tmp) / "s0_bad.json"
            s0_bad.write_text(json.dumps({"stage0_all_ok": False, "global_failures": ["inconclusive_btag"]}), encoding="utf-8")
            r_s0 = run_cli(
                ["--stage0-report", str(s0_bad), "--muon0-root", str(p_m0_ok), "--muon1-root", str(p_m1_ok), "--dy-mc-root", str(p_mc_sp)],
                "s0bad",
            )
            self.assertNotEqual(r_s0.returncode, 0)

            # 5. Genuine 0-Z sparse shards with BOTH Muon0 & Muon1 certified MUST exit 0 cleanly!
            r_good = run_cli(["--muon0-root", str(p_m0_ok), "--muon1-root", str(p_m1_ok), "--dy-mc-root", str(p_mc_sp)], "good")
            self.assertEqual(r_good.returncode, 0, msg=f"Genuine sparse CLI failed:\n{r_good.stderr}")
            full = json.loads((Path(tmp) / "out_good/pilot_full_summary.json").read_text(encoding="utf-8"))
            self.assertEqual(full["run_metadata"]["engineering_status"], "ok")
            self.assertEqual(full["run_metadata"]["physics_support_status"], "insufficient_data_no_supported_bins")
            self.assertEqual(full["run_metadata"]["certified_input_lumisections_accepted"], 4)
            self.assertEqual(full["signal_coverage_and_leverage"]["measured_supported_matched_tracks"], 0)

    def test_missing_required_inputs_pu_and_legacy_audit_histograms_fail_clearly(self) -> None:
        import ROOT  # type: ignore

        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(FileNotFoundError):
                load_pilot_ntuple_root(Path(tmp) / "does_not_exist.root", is_mc=False)

            # Legacy 10-bin h_vtxPairAudit (missing v7 14-bin audit or VisitedLumis) must raise KeyError
            p_leg = Path(tmp) / "legacy_v6.root"
            f_leg = ROOT.TFile.Open(str(p_leg), "RECREATE")
            f_leg.mkdir("ntuplizer").cd()
            ROOT.TH1D("h_cutflow", "", 8, 0.5, 8.5).Write()
            ROOT.TH1D("h_eventAudit", "", 13, 0.0, 13.0).Write()
            ROOT.TH1D("h_pfIdentityAudit", "", 6, 0.0, 6.0).Write()
            ROOT.TH1D("h_vtxPairAudit", "", 10, 0.0, 10.0).Write()
            ROOT.TTree("VisitedLumis", "").Write()
            ROOT.TTree("Events", "").Write()
            f_leg.Close()
            with self.assertRaises(KeyError):
                load_pilot_ntuple_root(p_leg, is_mc=False, require_v6_audits=True)

            p_d0 = Path(tmp) / "d0.root"
            p_d1 = Path(tmp) / "d1.root"
            p_m = Path(tmp) / "m.root"
            gj = Path(tmp) / "g.json"
            gj.write_text(json.dumps({"380346": [[1, 500]]}), encoding="utf-8")
            write_pilot_ntuple_root(self.m0, p_d0)
            write_pilot_ntuple_root(self.m1, p_d1)
            write_pilot_ntuple_root(self.dy_mc, p_m)

            proc_nopu = subprocess.run(
                [
                    sys.executable, str(REPO_ROOT / "scripts/run_2024_pipeline.py"),
                    "--mode", "real-pilot",
                    "--muon0-root", str(p_d0),
                    "--muon1-root", str(p_d1),
                    "--dy-mc-root", str(p_m),
                    "--golden-json", str(gj),
                    "--out-dir", str(Path(tmp) / "o_nopu"),
                    "--work-dir", str(Path(tmp) / "w_nopu"),
                ],
                cwd=str(REPO_ROOT), capture_output=True, text=True, check=False,
            )
            self.assertNotEqual(proc_nopu.returncode, 0)
            self.assertIn("requires --pu-json", proc_nopu.stderr)

    def test_clustered_sumw2_sub5_tail_bound_and_sparse_gate_v7(self) -> None:
        a = np.array([1.0, 2.0, 5.0])
        b = np.array([1.0, 1.5, 5.0])
        np.testing.assert_allclose(_smooth_max(a, b, 1e-3), np.maximum(a, b), atol=1e-3)

        # 1. Exact z-score invariance when candidate daughters are duplicated in same category with cluster_ids!
        rt = np.random.default_rng(777)
        m_single = np.concatenate([rt.normal(0.497611, 0.0042, 40), rt.uniform(0.430, 0.565, 90)])
        cid_single = np.arange(len(m_single), dtype=np.int64)
        f1 = fit_k0s_mass_spectrum(m_single, None, cluster_ids=cid_single)
        f2 = fit_k0s_mass_spectrum(np.repeat(m_single, 2), None, cluster_ids=np.repeat(cid_single, 2))
        self.assertAlmostEqual(f1.n_sig / f1.n_sig_err, f2.n_sig / f2.n_sig_err, places=9)

        # 2. Sub-5 Fail counterexamples: BOTH 4-in-peak AND GPT's 4-in-tail (0.5236 GeV) MUST satisfy f_lb <= truth!
        for y_pass in (500, 35):
            rt_p = np.random.default_rng(21 + y_pass)
            mp = rt_p.normal(0.497611, 0.0040, size=y_pass)
            for mf in (np.array([0.4975, 0.4976, 0.4977, 0.4978]), np.array([0.5236, 0.5236, 0.5236, 0.5236])):
                res = fit_joint_pass_fail_retention(mp, None, mf, None)
                self.assertEqual(res.status, "insufficient_fail_probes")
                self.assertGreater(res.y_fail_diag_ub, 4.0)
                self.assertLessEqual(res.f_ret_diag_lb, y_pass / (y_pass + 4.0))

        # 3. Sparse-bin truncation-bias diagnostic flags borderline 2.8-SD high-variance Fail bin
        b_sparse = estimate_gate_truncation_bias(180.0, 29.0, 10.5, min_fail_z=2.5)
        b_dense = estimate_gate_truncation_bias(900.0, 100.0, 12.0, min_fail_z=2.5)
        self.assertLess(b_sparse, -0.035)
        self.assertGreater(b_dense, -0.001)

    def test_marginal_boot_sd_invariance_and_joint_psd_covariance_flags(self) -> None:
        arr_low_common = np.tile(np.arange(20.0)[:, None], (1, 2))
        arr_low_common[:4, 0] = np.nan
        arr_low_common[-4:, 1] = np.nan
        sd_m, _ = _marginal_sd_and_vfrac(arr_low_common, min_frac=0.80)
        cov_m, n_com, cov_ok = _joint_psd_cov_for_cols(arr_low_common, [0, 1], min_frac=0.80)
        self.assertEqual(n_com, 12)
        self.assertFalse(cov_ok)
        self.assertTrue(np.all(np.isnan(cov_m)))
        self.assertAlmostEqual(sd_m[0], float(np.std(np.arange(4.0, 20.0), ddof=1)), places=10)

        arr_hi_common = np.tile(np.arange(20.0)[:, None], (1, 2))
        arr_hi_common[:2, 0] = np.nan
        arr_hi_common[18:, 1] = np.nan
        sd_single, _ = _marginal_sd_and_vfrac(arr_hi_common[:, :1], min_frac=0.80)
        sd_pair, _ = _marginal_sd_and_vfrac(arr_hi_common, min_frac=0.80)
        self.assertAlmostEqual(sd_single[0], sd_pair[0], places=12)
        cov_hi, n_com_hi, cov_ok_hi = _joint_psd_cov_for_cols(arr_hi_common, [0, 1], min_frac=0.80)
        self.assertEqual(n_com_hi, 16)
        self.assertTrue(cov_ok_hi)
        self.assertGreaterEqual(float(np.min(np.linalg.eigvalsh(cov_hi))), -1e-10)

    def test_unequal_pass_fail_width_bias_including_0p5x_4x_and_signed_weights(self) -> None:
        # Verify 0.5x, 2.0x, and 4.0x Fail widths recover 0.900 within 1.5 pp on widened v7 grid,
        # and verify 0 boundary hits at nominal/2x double-Gaussian widths!
        for mult in (0.5, 1.0, 2.0, 4.0):
            est_free = []
            hit_cnt = 0
            for it in range(28):
                rt = np.random.default_rng(9000 + int(100 * mult) + it)
                s_f = 0.0040 * mult
                mp_s = np.where(rt.random(1800) < 0.78, rt.normal(0.497611, 0.0040, 1800), rt.normal(0.497611, 0.0040 * 2.35, 1800))
                mf_s = np.where(rt.random(200) < 0.78, rt.normal(0.497611, s_f, 200), rt.normal(0.497611, s_f * 2.35, 200))
                mp = np.concatenate([mp_s, rt.uniform(0.430, 0.565, 700)])
                mf = np.concatenate([mf_s, rt.uniform(0.430, 0.565, 500)])
                rf = fit_joint_pass_fail_retention(mp, None, mf, None, allow_independent_sigma=True)
                if rf.valid:
                    est_free.append(rf.f_ret)
                    if rf.hit_fail_sigma_bound:
                        hit_cnt += 1
            self.assertLess(abs(float(np.mean(est_free)) - 0.900), 0.015, msg=f"Bias at mult={mult}")
            if mult in (1.0, 2.0):
                self.assertEqual(hit_cnt, 0, msg=f"Unexpected boundary hits at mult={mult}: {hit_cnt}")

        rng = np.random.default_rng(101)
        masses = np.concatenate([
            rng.normal(0.497611, 0.0042, size=6500),
            rng.normal(0.497611, 0.0042, size=3000),
            rng.uniform(0.430, 0.565, size=2000),
        ])
        weights = np.concatenate([np.ones(6500), -np.ones(3000), np.ones(2000)])
        fit_res = fit_k0s_mass_spectrum(masses, weights, model="nominal")
        sb_res = paired_sideband_yield(masses, weights)
        self.assertTrue(fit_res.converged)
        self.assertLess(abs(fit_res.n_sig - 3500.0), 3.0 * fit_res.n_sig_err)
        self.assertLess(abs(sb_res.n_sig - 3500.0), 3.5 * sb_res.n_sig_err)

        m_rf = np.concatenate([rng.normal(0.497611, 0.0040, size=2200), rng.uniform(0.430, 0.565, size=500)])
        w_rf = np.ones_like(m_rf)
        rf = fit_k0s_with_roofit(m_rf, w_rf)
        self.assertTrue(rf.converged)
        sw = compute_analytic_sweights(m_rf, w_rf, rf.sig_pdf_vals, rf.bkg_pdf_vals, rf.n_sig, rf.n_bkg)
        self.assertAlmostEqual(float(np.sum(sw)), rf.n_sig, delta=max(0.03 * rf.n_sig, 5.0))

    def test_paired_mc_injections_cross_host_track_drop_and_honest_labels(self) -> None:
        s_test = filter_pilot_sample_by_events(self.dy_mc, np.arange(len(self.dy_mc.events["run"])) < 30)
        if len(s_test.candidates["event_idx"]) >= 2:
            s_test.candidates["event_idx"][1] = s_test.candidates["event_idx"][0]
            s_test.candidates["d1_src"][0] = 0
            s_test.candidates["d1_key"][0] = 777
            s_test.candidates["v0_jetIdx"][0] = 0
            s_test.candidates["d1_candJetIdx"][0] = 0
            s_test.candidates["d1_isSameHostJet"][0] = True
            s_test.candidates["d1_src"][1] = 0
            s_test.candidates["d1_key"][1] = 777
            s_test.candidates["v0_jetIdx"][1] = 1
            s_test.candidates["d1_candJetIdx"][1] = 0
            s_test.candidates["d1_isSameHostJet"][1] = False
            dropped = _apply_physical_track_retention_drop(s_test, np.random.default_rng(1), drop_prob=1.0)
            self.assertEqual(int(dropped.candidates["d1_candJetIdx"][0]), -1)
            self.assertEqual(int(dropped.candidates["d1_candJetIdx"][1]), -1)

        merged = merge_and_deduplicate_streams([self.m0, self.m1])
        mig = audit_probe_momentum_migrations(merged, np.ones(len(merged.events["run"])))
        self.assertLess(mig["frac_passing_samejet_pf_with_puppi_pt_le1"], 0.10)
        self.assertLessEqual(mig["nominal_arbitrated_probe_entries_raw_gt1"], mig["distinct_physical_tracks_raw_gt1"])

        _, _, mc_big = generate_pilot_smoke_samples(n_data_unique_z=1000, n_mc_z=32000, seed=777)
        ws_big = compute_mc_event_weights(mc_big.events["genWeight"], gen_sumw=mc_big.gen_sumw)
        inj = run_heldout_mc_injection_suite(
            mc_big, ws_big.weights, self.grid,
            retention_drop=0.06, vertex_drop_high_r=0.14, close_pair_joint_drop=0.15,
            n_bootstrap=35, seed=888,
        )
        self.assertEqual(len(inj), 3)
        for check in inj:
            self.assertTrue(check.paired_recovery_ok, msg=f"Paired injection recovery failed: {check}")
            self.assertTrue(math.isfinite(check.paired_target_pull_sd))
            self.assertNotEqual(check.unpaired_power_status, "conclusive_two_sample_recovery")

    def test_unconditional_target_coverage_fixture_and_verified_summary_v7(self) -> None:
        # Closes AWS Quick Q4-F1: ZERO `if Path(...).exists():` conditional skipping!
        merged = merge_and_deduplicate_streams([self.m0, self.m1])
        ws = compute_mc_event_weights(self.dy_mc.events["genWeight"], gen_sumw=self.dy_mc.gen_sumw)
        pd = build_daughter_probes(merged, np.ones(len(merged.events["run"])))
        pm = build_daughter_probes(self.dy_mc, ws.weights)
        rec_pt = evaluate_measurement_b_1d(pd, pm, "pt_raw", self.grid.daughter_pt_edges, self.grid)

        cov_skip = compute_target_signal_coverage("/nonexistent/lxplus/target_tracks.csv", {"pt_raw": rec_pt})
        self.assertEqual(cov_skip["status"], "skipped_target_tracks_csv_not_present")

        # 1. Committed track-level CSV fixture (unconditional!)
        fix_csv = REPO_ROOT / "tests/fixtures/target_tracks_fixture.csv"
        self.assertTrue(fix_csv.exists())
        cov_fix_zero = compute_target_signal_coverage(fix_csv, {"pt_raw": []})
        self.assertEqual(cov_fix_zero["denominator_charged_b_descendants"], 10)
        self.assertEqual(cov_fix_zero["measured_control_status"], "insufficient_control_support")
        self.assertEqual(cov_fix_zero["measured_supported_matched_tracks"], 0)

        cov_fix_sup = compute_target_signal_coverage(fix_csv, {"pt_raw": rec_pt})
        self.assertEqual(cov_fix_sup["status"], "exact_track_level_target_tracks_csv")
        self.assertGreater(cov_fix_sup["measured_supported_pt_upper_gev"], 1.0)
        self.assertGreater(cov_fix_sup["measured_supported_matched_tracks"], 0)

        # 2. Committed SHA256-verified 42,591-track preaggregated summary JSON across 0, [1,2) gap, and [1,10) support!
        sum_json = REPO_ROOT / "configs/target_tracks_verified_summary.json"
        self.assertTrue(sum_json.exists())
        cov_sum_zero = compute_target_signal_coverage("", {"pt_raw": []}, verified_summary_json_path=sum_json)
        self.assertEqual(cov_sum_zero["status"], "exact_preaggregated_verified_summary")
        self.assertEqual(cov_sum_zero["denominator_charged_b_descendants"], 42591)
        self.assertEqual(cov_sum_zero["measured_supported_matched_tracks"], 0)

        from dataclasses import replace
        rec_gap = [replace(r, valid=(i in (0, 2, 3))) for i, r in enumerate(rec_pt)]
        cov_sum_gap = compute_target_signal_coverage("", {"pt_raw": rec_gap}, verified_summary_json_path=sum_json)
        self.assertEqual(cov_sum_gap["measured_supported_pt_upper_gev"], 2.0)
        self.assertEqual(cov_sum_gap["measured_supported_matched_tracks"], 4252)

        rec_10 = [replace(r, valid=(r.high_edge <= 10.0)) for r in rec_pt]
        cov_fix_10 = compute_target_signal_coverage(fix_csv, {"pt_raw": rec_10})
        self.assertEqual(cov_fix_10["measured_supported_pt_upper_gev"], 10.0)
        self.assertEqual(cov_fix_10["measured_supported_matched_tracks"], 6)

        cov_sum_10 = compute_target_signal_coverage("", {"pt_raw": rec_10}, verified_summary_json_path=sum_json)
        self.assertEqual(cov_sum_10["measured_supported_pt_upper_gev"], 10.0)
        self.assertEqual(cov_sum_10["measured_supported_matched_tracks"], 19610)
        self.assertAlmostEqual(cov_sum_10["measured_supported_zb_share"], 0.25271079, places=6)

    def test_memo_file_line_citations_exist_and_are_in_bounds_v7(self) -> None:
        # Closes AWS Quick Q1-F3: mechanically verifies every `path:line` citation in the active memo!
        memo_p = REPO_ROOT / "outputs/tracking/decision_memo_and_dispositions.md"
        self.assertTrue(memo_p.exists())
        text = memo_p.read_text(encoding="utf-8")
        pattern = re.compile(
            r"`((?:cmssw_ntuplizer|configs|docs|scripts|src|tests|\.work)/[^`:\s]+):(\d+)(?:-(\d+))?`"
        )
        matches = pattern.findall(text)
        self.assertGreater(len(matches), 5, msg="Expected explicit repo-relative file:line citations in memo")
        for rel_path, l1_s, l2_s in matches:
            target_file = REPO_ROOT / rel_path
            self.assertTrue(target_file.exists(), msg=f"Memo cites non-existent file: {rel_path}")
            n_lines = len(target_file.read_text(encoding="utf-8").splitlines())
            l1 = int(l1_s)
            l2 = int(l2_s) if l2_s else l1
            self.assertGreaterEqual(l1, 1, msg=f"Invalid line {l1} in {rel_path}")
            self.assertLessEqual(l1, l2, msg=f"Reversed range {l1}-{l2} in {rel_path}")
            self.assertLessEqual(l2, n_lines, msg=f"Out-of-bounds line {l2} > {n_lines} in {rel_path}")

    def test_v8_displacement_cuts_non_sculpting_ref_bin_and_crab_sync(self) -> None:
        # 1. Reference bin shifted to [1.00, 2.90) cm (bin 3, pre-BPIX-Layer-1)
        self.assertEqual(self.grid.ref_r_bin, 3)
        self.assertAlmostEqual(float(self.grid.r_pv_edges[3]), 1.00)
        self.assertAlmostEqual(float(self.grid.r_pv_edges[4]), 2.90)

        merged = merge_and_deduplicate_streams([self.m0, self.m1])
        ws = compute_mc_event_weights(self.dy_mc.events["genWeight"], gen_sumw=self.dy_mc.gen_sumw)
        rad = evaluate_measurement_a_radial(merged, self.dy_mc, ws.weights, self.grid)
        self.assertTrue(rad[3].valid)
        self.assertEqual(rad[3].status, "reference_bin")
        self.assertAlmostEqual(rad[3].double_ratio, 1.0)

        # 2. Probe |dxy| non-sculpting check: a displaced Ks with probe |dxy| = 0.0004 cm (< 0.2 sigma)
        #    MUST still be accepted when vertex Lxy/sigma >= 5.0 and partner |dxy|/sigma >= 2.0!
        s_one = filter_pilot_sample_by_events(self.dy_mc, np.arange(len(self.dy_mc.events["run"])) < 5)
        for k in s_one.candidates:
            s_one.candidates[k] = s_one.candidates[k][:1].copy()
        s_one.events["passMetFilters"][0] = True
        s_one.events["metFiltersAllPresent"][0] = True
        s_one.events["passTightZWindow10"][0] = True
        s_one.events["bothMuonsTight"][0] = True
        s_one.events["passUParTBVeto"][0] = True
        s_one.candidates["event_idx"][0] = 0
        s_one.candidates["v0_type"][0] = 1
        s_one.candidates["v0_chi2ndof"][0] = 1.2
        s_one.candidates["v0_cosPointPV"][0] = 0.9995
        s_one.candidates["v0_jetIdx"][0] = 0
        s_one.candidates["v0_r2d_pv"][0] = 1.50
        s_one.candidates["v0_r2d_pv_err"][0] = 0.020
        s_one.candidates["d1_pt_raw"][0] = 2.50
        s_one.candidates["d1_eta"][0] = 0.30
        s_one.candidates["d1_dxy"][0] = 0.0004       # Probe leg right at PV (< 0.01 cm bin, 0.11 sigma)!
        s_one.candidates["d1_dxyErr"][0] = 0.0035
        s_one.candidates["d2_pt_raw"][0] = 0.80       # Partner below 1 GeV so only d1 is tested
        s_one.candidates["d2_eta"][0] = 0.35
        s_one.candidates["d2_dxy"][0] = -0.0280      # Partner displaced (8.0 sigma >= 2.0)!
        s_one.candidates["d2_dxyErr"][0] = 0.0035

        prb_keep = build_daughter_probes(s_one, np.ones(len(s_one.events["run"])))
        self.assertEqual(len(prb_keep["abs_dxy"]), 1)
        self.assertLess(float(prb_keep["abs_dxy"][0]), 0.01)

        # Prompt combinatoric candidate (Lxy/sigma < 5) MUST be rejected by both Meas A and Meas B!
        s_prompt = copy.deepcopy(s_one)
        s_prompt.candidates["v0_r2d_pv"][0] = 0.05
        s_prompt.candidates["v0_r2d_pv_err"][0] = 0.025  # Lxy/sigma = 2.0 < 5.0
        m_pr, _ = select_control_k0s_candidates(s_prompt, np.ones(1))
        self.assertFalse(bool(m_pr[0]))
        self.assertEqual(len(build_daughter_probes(s_prompt, np.ones(len(s_prompt.events["run"])))["abs_dxy"]), 0)

        # 3. Low-stat guard in audit_probe_momentum_migrations masks fractions (< 25 net signal) as NaN,
        #    while global luminosity-weight rescaling (`w * 0.01`) leaves rich-MC fractions & mask invariant!
        mig_low = audit_probe_momentum_migrations(s_one, np.ones(len(s_one.events["run"])))
        self.assertEqual(mig_low["low_stats_fractions_masked"], 1.0)
        self.assertTrue(math.isnan(mig_low["frac_third_track_gt_0p4_among_raw_gt1"]))
        mig_mc_u = audit_probe_momentum_migrations(self.dy_mc, ws.weights)
        mig_mc_s = audit_probe_momentum_migrations(self.dy_mc, ws.weights * 0.01)
        self.assertEqual(mig_mc_u["low_stats_fractions_masked"], 0.0)
        self.assertEqual(mig_mc_s["low_stats_fractions_masked"], 0.0)
        self.assertAlmostEqual(
            mig_mc_u["frac_passing_samejet_pf_with_puppi_pt_le1"],
            mig_mc_s["frac_passing_samejet_pf_with_puppi_pt_le1"],
            places=9,
        )

        # 4. Config & CRAB sync checks (RECO for data, PAT for MC, verified CAT PU JSON, FastCircle enabled in CRAB)
        cfg_s = load_yaml_config(REPO_ROOT / "configs/samples_2024.yaml")
        self.assertEqual(cfg_s["campaign"]["global_tags"]["data"], "150X_dataRun3_v4")
        self.assertEqual(cfg_s["campaign"]["global_tags"]["mc"], "150X_mcRun3_2024_realistic_v2")
        self.assertEqual(cfg_s["campaign"]["met_filter_process"]["data"], "RECO")
        self.assertEqual(cfg_s["campaign"]["met_filter_process"]["mc"], "PAT")
        self.assertIn("puWeights_D.json.gz", cfg_s["jsonpog_2024"]["pileup_json"])

        from cmssw_ntuplizer.crab.submit_crab_2024 import CANDIDATE_PILOT_DATASETS, render_crab_cfg
        for _, (ds_name, _) in CANDIDATE_PILOT_DATASETS.items():
            self.assertFalse(ds_name.startswith("VERIFY_ON_DAS:"))
        crab_d = render_crab_cfg("d0", CANDIDATE_PILOT_DATASETS["Run2024D_Muon0"][0], False, "T2_CH_CERN", "/store/user/u/p", "/tmp/g.json", "cfg.py", met_process="RECO")
        crab_m = render_crab_cfg("mc", CANDIDATE_PILOT_DATASETS["Summer24_DY_Incl"][0], True, "T2_CH_CERN", "/store/user/u/p", "/tmp/g.json", "cfg.py", met_process="PAT")
        self.assertIn('"metProcess=RECO"', crab_d)
        self.assertIn('"enableFastCirclePreFilter=True"', crab_d)
        self.assertIn('"metProcess=PAT"', crab_m)


if __name__ == "__main__":
    unittest.main()
