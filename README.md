# CMS Run 3 (2024) Displaced-Pion Bounded Pilot Framework (`CMSSW_15_0_6`, v8)

Standalone bounded-pilot framework for 2024 CMS displaced-pion tracking diagnostics supporting downstream $b$-jet fragmentation studies (`cms-latvia/long-ex-top-mass` MR !44, commit `67211db0cf`).

## Repository Layout

- `cmssw_ntuplizer/` — `CMSSW_15_0_6` MiniAODv6 EDAnalyzer (`DisplacedK0sBJetAnalyzer.cc`), compiled C++17/20 helpers (`AnalyzerHelpers.h`, `FastCircleFilter.h`), `BuildFile.xml`, `run2024_ntuplizer_cfg.py` (auto `RECO` for 2024 data / `PAT` for Summer24 MC), and CRAB3 config generator (`submit_crab_2024.py` with smoke-verified `FastCirclePreFilter`).
- `configs/` — Verified 2024D + Summer24 MiniAODv6 dataset/trigger definitions & CAT pileup weights (`samples_2024.yaml`), displacement significance cuts & `[1.00, 2.90) cm` reference binning (`binning_and_cuts.yaml`), systematics/injection settings (`systematics.yaml`), and SHA256-verified 42,591-track signal summary (`target_tracks_verified_summary.json`).
- `scripts/` — Stage-0 3-LFN FWLite preflight (`preflight_stage0_lfns.py`), real-pilot & synthetic validation CLI (`run_2024_pipeline.py`), and committed 1,000-toy estimator benchmark driver (`run_v7_toy_benchmarks.py`).
- `src/` — Core analysis library: ROOT I/O & per-shard audit validation (`preprocess/`), cluster-robust smooth-max IRLS mass fitter (`fitting/`), non-sculpting `Lxy/sigma` + partner-`|dxy|/sigma` Measurements A & B estimators (`unfolding/`), whole-event cluster bootstrap & MC injection/coverage suite (`efficiency_and_validation/`), CMS plotting (`plotting/`), and CSV/JSON exporter (`export/`).
- `tests/` — Standalone C++ tests (`test_fast_circle_filter.cpp`, `test_jet_and_cov_helpers.cpp`), committed CSV fixture (`fixtures/target_tracks_fixture.csv`), and Python v8 regression suite (`test_pipeline_and_math.py`, 12/12 passing).
- `.work/tracking/pilot_commands_and_manifest.md` — Reproducible local, `lxplus9`, and CRAB3 execution manifest.
- `outputs/tracking/` — Line-verified v8 decision memo (`decision_memo_and_dispositions.md`), full `56`-job CRAB `Run2024D` + `Summer24 DYto2Mu` results (`real_pilot_crab_v8/`), `3 x 10k` smoke reports (`real_pilot_smoke/`), and synthetic validation tables/plots/benchmarks (`synthetic_validation/`).

## Quick Start

### 1. Local Verification & Synthetic Validation
```bash
set -euo pipefail
clang++ -std=c++17 -O2 -Wall -Wextra -Werror tests/test_fast_circle_filter.cpp -o /tmp/test_fast_circle_filter && /tmp/test_fast_circle_filter
clang++ -std=c++20 -O2 -Wall -Wextra -Werror $(root-config --cflags --libs) tests/test_jet_and_cov_helpers.cpp -o /tmp/test_jet_and_cov_helpers && /tmp/test_jet_and_cov_helpers
PYTHONPATH=. python3 -m unittest discover -s tests -v
PYTHONPATH=. python3 scripts/run_v7_toy_benchmarks.py
PYTHONPATH=. python3 scripts/run_2024_pipeline.py --mode local-inference-validation --n-bootstrap 80
```

### 2. Gated `lxplus9` (`CMSSW_15_0_6`) Build, Stage-0 Preflight & Bounded 3-File Smoke Test
See `.work/tracking/pilot_commands_and_manifest.md` for the full `set -euo pipefail` runbook (`scram b` on local SCRAM disk, `edmPluginHelp`, `preflight_stage0_lfns.py` across 3 distinct LFNs, `3 x <= 10,000`-event `cmsRun` jobs, and `run_2024_pipeline.py --mode real-pilot --stage0-report ...`).
