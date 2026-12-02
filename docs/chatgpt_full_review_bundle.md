# 2024 CMS Displaced-Pion Pilot — Self-Contained v7 Status, Benchmarks & Full Source Bundle

# 2024 CMS Displaced-Pion Bounded Pilot: v7 Decision Memo & Dispositions (Post-GPT & AWS Quick v6 Audits)

**Active Workspace:** `/Users/longwang/Documents/Antigravity/B fragmentation`  
**Downstream Reference:** `cms-latvia/long-ex-top-mass` MR !44 (`67211db0cf516cc0142097f2b8ff97661a92bc64`)  
**Verified Release Baseline:** `CMSSW_15_0_6` (`el9_amd64_gcc12`)

---

## 1. Honest Execution Provenance Boundary

1. **Compiled & Executed Locally on macOS (`Python 3.15 + NumPy + PyROOT/RooFit 6.40.04 + clang++ -Wall -Wextra -Werror`):**
   - `FastCircleFilter.h` standalone 4th-order Runge–Kutta Lorentz-equation C++17 test (`tests/test_fast_circle_filter.cpp:1-142`).
   - `AnalyzerHelpers.h` standalone C++20 + ROOT `TMatrixDSym` test (`tests/test_jet_and_cov_helpers.cpp:1-152`), compiling the exact `CMSSW_15_0_6` `pat::Jet::getPairDiscri()` signature (`const std::vector<std::pair<std::string, float>>&`, `cmssw_ntuplizer/plugins/AnalyzerHelpers.h:28-42`) and single-precision `float32` covariance regularization/rejection (`cmssw_ntuplizer/plugins/AnalyzerHelpers.h:82-141`), including GPT's rank-1 `10000.0f` ULP underflow and `float32` overflow rejection cases.
   - Python v7 regression suite (`tests/test_pipeline_and_math.py:1-653`, `11/11` test methods passing with zero conditional skips), exercising Stage-0 mock FWLite fixtures, per-data-shard Golden JSON `VisitedLumis` certification before merging, empty-`VisitedLumis` / `NaN` / non-monotonic counter rejection, candidate-clustered `sumw2` invariance, `0.5236 GeV` tail lower-bound safety, committed `target_tracks` fixtures, and automated verification of every `file:line` citation in this memo.
   - Committed reproducible v7 toy benchmark driver (`scripts/run_v7_toy_benchmarks.py:1-515` $\to$ `outputs/tracking/synthetic_validation/toy_estimator_benchmarks.json`), including the `1,000`-toy two-leg vs. single-leg coverage study, `300`-toy duplicated-daughter clustered-`sumw2` null check, `200`-toy `0.5x–4.0x` width scan, `200`-toy `v0_chi2ndof` arbitration bias check, `120`-toy sparse `180/20` truncation-bias check, and `200`-toy sub-5 Poisson + `0.5236 GeV` tail grids.
   - End-to-end synthetic validation (`scripts/run_2024_pipeline.py:1-631` in `--mode local-inference-validation --n-bootstrap 80`), strictly isolated under `outputs/tracking/synthetic_validation/` and `.work/tracking/synthetic_validation/`.
2. **Not Executed Locally (Requires CERN `lxplus9` + CVMFS + Grid Proxy):**
   - Full EDM plugin `scram b` + `edmPluginHelp -p DisplacedK0sBJetAnalyzer` inside `CMSSW_15_0_6` (`cmssw_ntuplizer/plugins/DisplacedK0sBJetAnalyzer.cc:1-1028`), live FWLite `libFWCoreFWLite.so` LFN inspection (`scripts/preflight_stage0_lfns.py:292-308`), and the three capped `<= 10,000`-event/file (`<= 30,000` total) `cmsRun` smoke jobs. Zero `lxplus9` or CRAB jobs have been submitted.

---

## 2. Row-by-Row Dispositions of GPT & AWS Quick v6 Findings

| Finding | Source | v7 Implementation & Verification |
|---|---|---|
| **`pat::Jet::PairDiscriVector` does not exist in `CMSSW_15_0_6` (`Jet.h:203`)** | GPT Blocker #1, AWS Quick Q1-F1 | Replaced nonexistent `PairDiscriVector` with `const std::vector<std::pair<std::string, float>>&` in `cmssw_ntuplizer/plugins/AnalyzerHelpers.h:28-30` (included by `cmssw_ntuplizer/plugins/DisplacedK0sBJetAnalyzer.cc:54-69`), and compiled/verified locally against a mock `pat::Jet` using the verbatim `Jet.h:203` signature in `tests/test_jet_and_cov_helpers.cpp:25-98`. |
| **Stage 0 passes with `0` eligible jets, unions HLT matches across menus, accepts duplicate URIs, & `1e-7`/`1e-6` mismatch** | GPT Blocker #2 & Minor #1 | Rewrote `scripts/preflight_stage0_lfns.py:66-247,310-388`: rejects non-distinct/placeholder URIs across the 3 roles; checks acceptance-independent HLT matches **per observed menu signature**; scans up to `--max-jet-scan-events 2000` and fails (`inconclusive_zero_eligible_jets`) if `< 1` finite `[0,1]` `BvsAll` jet is verified within `PARITY_TOL = 1e-6` (`scripts/preflight_stage0_lfns.py:34`); adds `--duplicate-btag-policy {reject,allow_last_wins}` (default `reject`); unit-tested in `tests/test_pipeline_and_math.py:222-261`. |
| **Post-merge Golden JSON certification, empty `VisitedLumis`, `NaN`/non-monotonic counters, & `--allow-missing-detector-inputs`** | GPT Blocker #3, AWS Quick Q1-F4 | Removed silent `VisitedLumis` fabrication and tightened `validate_shard_engineering_integrity` (`src/preprocess/root_io.py:156-318`) to reject `NaN`/negative counters, empty `VisitedLumis` when `n_processed_raw > 0`, `Events` `(run, lumi)` outside `VisitedLumis`, stage monotonicity violations, and corrupt `BvsAll` scores (while handling documented negative BTV sentinels separately in `cmssw_ntuplizer/plugins/DisplacedK0sBJetAnalyzer.cc:548-555`). Removed `--allow-missing-detector-inputs` and moved `filter_pilot_sample_by_golden_json` **per data shard before merging** (`scripts/run_2024_pipeline.py:393-427`). Verified in `tests/test_pipeline_and_math.py:293-406`. |
| **Runbook lacks `set -euo pipefail`, builds CMSSW on `/eos`, omits `/eos/user/<initial>/$USER`, & omits Stage-0 handoff / `Muon1`** | GPT Blocker #4, AWS Quick Q1-F2 | Updated `.work/tracking/pilot_commands_and_manifest.md:31-121` with `set -euo pipefail`, local SCRAM build directory `/tmp/$USER/cmssw_pilot_v7`, EOS output `/eos/user/${USER:0:1}/$USER/...`, `edmPluginHelp` check, and `--stage0-report` handoff into `Step C` (`scripts/run_2024_pipeline.py:316-341`, which also requires distinct `muon0`, `muon1`, and `dy_mc` files unless `--single-stream-data` is passed); added distinct-dataset & Golden-JSON checks in `cmssw_ntuplizer/crab/submit_crab_2024.py:100-114`. |
| **`fixTrackCovariance` `10000.0f + 1e-4` `float32` underflow, unchecked final return, & pre-DCA/Kalman loss audit** | GPT Method #6 | `regularizePackedTrackCovariance` (`cmssw_ntuplizer/plugins/AnalyzerHelpers.h:82-141`) applies scale-aware shifts (`1e-5 * |cov(i,i)|` then `max(1e-4, 1e-3 * |cov(i,i)|)`), re-verifies unpacked `float32` eigenvalues a final time, and returns `valid = false` if still non-SPD; `cmssw_ntuplizer/plugins/DisplacedK0sBJetAnalyzer.cc:211,692-699,737-771` skips `!valid` tracks and extends `h_vtxPairAudit` to 14 bins (`src/preprocess/root_io.py:108-125`) recording irreparable PF/lost tracks, pre-DCA pairs, and Kalman fit failures. |
| **Sparse-bin `2.5 SD` truncation bias (`0.8510` vs. `0.900`), boundary clipping at `0.5x`/`4x`, & unexported `hit_fail_sigma_bound`** | GPT Method #1 & #2 | Unified `1.0 * sumw2` across all stages (`AWS Quick Q3-F1`), profiled all 17 widths in `s1_grid` on the converged IRLS objective (`src/fitting/mass_fitter.py:157-205,361-374`), widened Fail `sigma_bounds` to `[max(0.0018, 0.45*s_ref), min(0.0180, 4.30*s_ref)]` (`src/fitting/mass_fitter.py:663-665`), added inverse-Mills `estimate_gate_truncation_bias` (`src/fitting/mass_fitter.py:495-521`) + precision guard `max_fail_rel_denom_err = 0.038` (`src/fitting/mass_fitter.py:725-734`), and exported `hit_*_fail_sigma_bound` & truncation-bias columns (`src/unfolding/pilot_estimators.py:66-72,418-434`, `src/export/pilot_exporter.py:106-169`). |
| **Duplicated daughter masses inflate single-fit gate (`0/300 -> 8/300`); `120`-toy benchmark power; binary vs. latent $\rho$; `v0_chi2ndof` arbitration bias** | GPT Method #3 & #5, AWS Quick Q2-F1/F2/F3 | Added candidate/event `cluster_ids` to `_binned_counts_and_clustered_sumw2` and `fit_joint_pass_fail_retention` (`src/fitting/mass_fitter.py:74-109,599-632`), wired `probes["event_idx"]` in `src/unfolding/pilot_estimators.py:382-397` (reducing duplicated-daughter false-valid fits from `11/300` unclustered to **`1/300`**, identical to `1/300` independent!), upgraded two-leg benchmark to **`1,000` toys** reporting Wilson 95% CIs, `_norm_ppf(f_true)`, and both $\rho_{\text{latent}}=0.1444$ and $\rho_{\text{binary}}=0.0547$, and added a `200`-toy `v0_chi2ndof` shared-track source-arbitration benchmark (`scripts/run_v7_toy_benchmarks.py:217-416`). |
| **Sub-5 `f_ret_diag_lb` `0.5236 GeV` tail counterexample (`0.99365 > 0.99206`), "Garwood" misnomer, & unexercised sub-5 grid** | GPT Method #4, AWS Quick Q3-F2 | Removed all `"Garwood"` wording; `_conservative_diag_lower_bound` (`src/fitting/mass_fitter.py:547-596`) sums positive weights across the **entire `[0.430, 0.565]` fit window** when `n_cl_f < min_raw_fail` and uses matched equal-width `+-33 MeV` vs. `[33, 66) MeV` windows otherwise (`4` tail entries at `0.5236 GeV` now give `y_fail_diag_ub = 9.051 > 4` and `f_ret_diag_lb = 0.980705 <= 0.992063`); added sub-5 Poisson + `30%` tail grids reporting availability and conditional coverage separately (`scripts/run_v7_toy_benchmarks.py:419-495`). |
| **Injection pass labels overstate two-sample `2.32 SD` pull; marginal vs. joint covariance diagonal note; `target_tracks.csv` skip & drifted line numbers** | GPT Method #5 & #7, AWS Quick Q1-F3, Q3-F3, Q4-F1 | `run_heldout_mc_injection_suite` (`src/efficiency_and_validation/injection_and_coverage.py:175-355`) exports `realized_core_thinning_ratio`, `paired_target_pull_sd`, `paired_realized_pull_sd`, `unpaired_target_pull_sd`, and `unpaired_unity_pull_sd` without `"conclusive_two_sample_recovery"`; `src/export/pilot_exporter.py:210-231` documents `marginal_boot_err` vs. `sqrt(diag(joint_cov))`; committed `tests/fixtures/target_tracks_fixture.csv` and `configs/target_tracks_verified_summary.json` (`src/efficiency_and_validation/injection_and_coverage.py:390-496`) eliminate conditional `B4` skips (`tests/test_pipeline_and_math.py:583-629`); `tests/test_pipeline_and_math.py:631-649` verifies every `file:line` citation in this memo. |

---

## 3. Committed v7 Toy Benchmark Summary (`toy_estimator_benchmarks.json`)

### 3a. Pass/Fail Width Bias Across `0.5x–4.0x` (`200` Toys/Row, True $f_{\text{true}} = 0.9000$, $Y_{\text{pass}}=1800, Y_{\text{fail}}=200$)

| Truth Signal Model | Weight Regime | $\sigma_{\text{fail}} / \sigma_{\text{pass}}$ | Frozen-$\sigma$ ($\text{mean} \pm \text{SD}$) | Frozen Bias | v7 Independent-$\sigma$ ($\text{mean} \pm \text{SD}$) | v7 Bias |
|---|---|---:|---:|---:|---:|---:|
| Double-Gaussian (`78%` core + `22%` `2.35x`) | Unweighted | `0.5x` | `0.8917 ± 0.0053` | `-0.83%` | **`0.8998 ± 0.0043`** | **`-0.03%`** |
| Double-Gaussian (`78%` core + `22%` `2.35x`) | Unweighted | `1.0x` | `0.9005 ± 0.0053` | `+0.05%` | **`0.8998 ± 0.0072`** | **`-0.03%`** |
| Double-Gaussian (`78%` core + `22%` `2.35x`) | Unweighted | `2.0x` | `0.9383 ± 0.0078` | **`+3.83%`** | **`0.8996 ± 0.0163`** | **`-0.04%`** |
| Double-Gaussian (`78%` core + `22%` `2.35x`) | Unweighted | `4.0x` | `0.9743 ± 0.0042` | **`+7.43%`** | **`0.9019 ± 0.0283`** | **`+0.19%`** |
| Double-Gaussian (`78%` core + `22%` `2.35x`) | Signed (`20%` `-1`) | `2.0x` | `0.9380 ± 0.0107` | **`+3.80%`** | **`0.8969 ± 0.0214`** | **`-0.31%`** |
| Double-Gaussian (`78%` core + `22%` `2.35x`) | Signed (`20%` `-1`) | `4.0x` | `0.9693 ± 0.0051` | **`+6.93%`** | **`0.9032 ± 0.0383`** | **`+0.32%`** |
| Single-Gaussian (intentional tail mismatch) | Unweighted | `2.0x` | `0.9353 ± 0.0065` | **`+3.53%`** | **`0.8921 ± 0.0143`** | **`-0.79%`** |
| Single-Gaussian (intentional tail mismatch) | Signed (`20%` `-1`) | `2.0x` | `0.9349 ± 0.0088` | **`+3.49%`** | **`0.8893 ± 0.0182`** | **`-1.07%`** |

### 3b. `1,000`-Toy Two-Leg Coverage, `300`-Toy Clustered Gate, Sparse-Bin Gate, Arbitration & Sub-5 Tail Bounds
- **`1,000`-toy two-leg `v0_mass` sharing (`40` cluster-bootstrap replicas/toy, $f_{\text{true}} = 0.9000$, $\rho_{\text{latent}} = 0.1444$, empirical binary $\rho_{\text{binary}} = 0.0547$):**
  - `both_legs`: mean **`0.89880 ± 0.00905`** (bias **`-0.12%`**, `27%` smaller SD than `pos_leg_only` `0.89938 ± 0.01237`); unclustered analytic 68% CI coverage = `62.4%` (`95%` Wilson CI `[59.4%, 65.3%]`), **v7 candidate-clustered analytic 68% CI coverage = `67.3%` (`[64.3%, 70.1%]`)**, and **whole-candidate cluster-bootstrap 68% CI coverage = `66.7%` (`[63.7%, 69.6%]`)**.
- **`300`-toy zero-Fail-signal & duplicated-daughter check ($f_{\text{true}} = 1.000$):** independent entries = **`1 / 300` (`0.33%`)**; duplicated daughters without clustering = `11 / 300` (`3.67%`); **duplicated daughters with v7 `cluster_ids` = `1 / 300` (`0.33%`, `95%` Wilson CI `[0.06%, 1.86%]`)**.
- **Sparse `180/20` (`2x` Fail width, `120` toys) truncation-bias check:** `2.5-SD`-only pass rate = `40 / 120` with conditional mean `0.8468` (bias `-5.32%`), accurately diagnosed by `estimate_gate_truncation_bias` (`-5.23%`), while the v7 single-fit precision guard (`max_fail_rel_denom_err = 0.038`) rejects `32 / 40` as `underpowered_sparse_fail_bin` (and the `80%` bootstrap replica gate rejects the bin in pipeline mode).
- **`200`-toy `v0_chi2ndof` shared-track source-arbitration check (`1.5x` `lostTrack` $\chi^2$ inflation, `30%` multi-candidate events):** single-sample `arbitrated_f_mc` shifts by `+0.18%` (`0.9018` vs. `0.9000`) and cancels in the Data/MC ratio (`0.98004 ± 0.01498` vs. truth `0.98000`, bias **`+0.004%`**).
- **Sub-5 Poisson + `30%` tail (`0.5236 GeV`) `f_ret_diag_lb` grids (`200` toys/point, `16` configurations):** `bound_available_fraction = 100%`, `conditional_coverage_given_available = 97.0%–100.0%`; deterministic `4`-in-peak and `4`-in-tail (`0.5236 GeV`) checks both yield `y_fail_diag_ub = 9.051 > 4` and `f_ret_diag_lb = 0.980705 <= 0.992063` (retained strictly as a descriptive diagnostic, not a Neyman CL).

---

## 4. Separate Release-Gated Go / No-Go Decisions

1. **Gated `lxplus9` Release Build + Stage-0 Read-Only LFN Preflight $\to$ Bounded 3-File Smoke Test (`<= 10,000` events/file): CONDITIONAL GO (Pending User Approval):**
   - Execute `.work/tracking/pilot_commands_and_manifest.md:31-121` under `set -euo pipefail`: (i) compile `DisplacedK0sBJetAnalyzer` in `CMSSW_15_0_6` on local SCRAM disk and verify `edmPluginHelp`; (ii) run `scripts/preflight_stage0_lfns.py` on 3 distinct LFNs (`Muon0`, `Muon1`, `Summer24 DY`) requiring per-menu HLT matches, 7 MET flags, $\ge 1$ finite `BvsAll` jet parity check, and per-data-LFN Golden overlap; (iii) only if `stage0_all_ok == true`, stream $\le 10{,}000$ events/file and run `Step C` with `--stage0-report`.
2. **Constraining or Modifying `trackingEff` or `trackingClosePair` in `cms-latvia/long-ex-top-mass`: UNCONDITIONAL NO-GO (Retain Both MR !44 Nuisances Unchanged):**
   - Holds on **qualitative physical and structural grounds** independent of the `25.27%` 1D matched-pion target reference: zero real collision events have been processed; Measurement A normalizes in $r_{\text{PV}} \in [0.15, 0.40)\text{ cm}$ and Measurement B probes post-$V^0$ host-jet PF retention conditional on two reconstructed loose tracks rather than pre-vertex track-finding efficiency; MR !44 friend trees stochastically drop links and flip `BPNet03` on `994` common retained links (`trackingClosePair` propagated one-sidedly); and real-data sparse-bin closure and control-to-$b$-jet transfer have not yet been established.

---

## Embedded Manifest, Configs, C++/Python Source, Fixtures, Tests & Benchmark Outputs

### `.work/tracking/pilot_commands_and_manifest.md`
````markdown
# Reproducible Pilot Commands & Stage-0/Per-File Verification Manifest (v7 — `.work/tracking/`)

## 1. Local Verification, C++17 Helper Tests, Committed Toy Benchmarks & Synthetic Validation (Executed Locally)
```bash
set -euo pipefail

# 1a. C++17 FastCircleFilter independent 4th-order Runge-Kutta Lorentz test (-Wall -Wextra -Werror)
clang++ -std=c++17 -O2 -Wall -Wextra -Werror tests/test_fast_circle_filter.cpp -o /tmp/test_fast_circle_filter
/tmp/test_fast_circle_filter

# 1b. C++17 AnalyzerHelpers test: compiles verbatim CMSSW_15_0_6 pat::Jet::getPairDiscri() signature
#     (`const std::vector<std::pair<std::string, float>>&`) and float32 covariance regularization/rejection
clang++ -std=c++17 -O2 -Wall -Wextra -Werror $(root-config --cflags --libs) \
  tests/test_jet_and_cov_helpers.cpp -o /tmp/test_jet_and_cov_helpers
/tmp/test_jet_and_cov_helpers

# 2. Python v7 regression suite (99-branch parity, Stage-0 mock fixtures, per-shard Golden JSON & monotonicity
#    gates, clustered sumw2, sparse-bin truncation-bias audit, sub-5 full-window bound, self-contained B4 fixture,
#    and automated file:line citation verification across decision_memo_and_dispositions.md)
PYTHONPATH=. python3 -m unittest discover -s tests -v

# 3. Committed v7 toy benchmark driver:
#    - 200 toys/row width-ratio bias (1x, 2x, 0.5x, 4x; unweighted & signed; double-G & single-G; full 15-width IRLS scan)
#    - 300 toys zero-Fail-signal look-elsewhere check (independent vs duplicated-daughter clustered sumw2!)
#    - 1,000 toys x 50 bootstrap replicas two-leg vs pos-leg-only coverage with Wilson 95% CIs & binary/latent rho
#    - 200 toys multi-candidate shared-track v0_chi2ndof source-arbitration bias check
#    - 120 toys sparse 180/20 2x-width truncation-bias & precision-gate check
#    - 200 toys/point raw_fail in {0..4} Poisson + 0.5236 GeV tail f_ret_diag_lb availability & coverage check
PYTHONPATH=. python3 scripts/run_v7_toy_benchmarks.py

# 4. Synthetic validation (writes strictly to outputs/tracking/synthetic_validation/ and .work/tracking/synthetic_validation/)
PYTHONPATH=. python3 scripts/run_2024_pipeline.py --mode local-inference-validation --n-bootstrap 80
```

## 2. Gated `CMSSW_15_0_6` Build + Stage-0 Preflight -> Bounded `<= 10,000`-Event/File Smoke Test on `lxplus9` (Pending Approval)
```bash
set -euo pipefail

# Keep CMSSW SCRAM build on local scratch/workspace disk (NEVER on /eos!) and write ROOT outputs to /eos/user/<initial>/$USER
export PILOT_REPO=/path/to/B_fragmentation
export PILOT_BUILD_BASE="/tmp/$USER/cmssw_pilot_v7"
export PILOT_EOS_OUT="/eos/user/${USER:0:1}/$USER/displaced_trk_pilot_v7_smoke"
mkdir -p "$PILOT_BUILD_BASE" "$PILOT_EOS_OUT"

export SCRAM_ARCH=el9_amd64_gcc12
cd "$PILOT_BUILD_BASE"
if [ ! -d "CMSSW_15_0_6" ]; then
  cmsrel CMSSW_15_0_6
fi
cd "$PILOT_BUILD_BASE/CMSSW_15_0_6/src"
eval "$(scramv1 runtime -sh)"

mkdir -p Analysis/DisplacedTrkEff2024
cp -r "$PILOT_REPO"/cmssw_ntuplizer/* Analysis/DisplacedTrkEff2024/
scram b -j 8
edmPluginRefresh
edmPluginHelp -p DisplacedK0sBJetAnalyzer

# Stage 0: Verify Golden JSON & PU JSON files on host, resolve 3 DISTINCT LFNs (Muon0, Muon1, Summer24 DY),
#          inspect provenance/menus, and gate Step B on a passing Stage-0 FWLite JSON report!
export GOLDEN=/eos/user/c/cmsdqm/www/CAF/certification/Collisions24/Cert_Collisions2024_378981_386951_Golden.json
export PU_JSON=/cvmfs/cms.cern.ch/rsync/cms-nanoAOD/jsonpog-integration/POG/LUM/2024_Summer24/puWeights.json.gz
test -f "$GOLDEN"
test -f "$PU_JSON"

dasgoclient -query="dataset=/Muon0/Run2024D-*2024CDEReprocessing*/MINIAOD"
dasgoclient -query="dataset=/Muon1/Run2024D-*2024CDEReprocessing*/MINIAOD"
dasgoclient -query="dataset=/DYto2*-2Jets*MLL-50*amcatnloFXFX*/RunIII2024Summer24MiniAODv6-150X_mcRun3_2024_realistic_v2-*/MINIAODSIM"

export MUON0_URI="root://cms-xrd-global.cern.ch/<MUON0_LFN>"
export MUON1_URI="root://cms-xrd-global.cern.ch/<MUON1_LFN>"
export DY_MC_URI="root://cms-xrd-global.cern.ch/<DY_MC_LFN>"

for URI in "$MUON0_URI" "$MUON1_URI" "$DY_MC_URI"; do
  echo "=== Stage-0 Provenance & EventContent: $URI ==="
  edmProvDump "$URI" | head -n 45
  edmDumpEventContent "$URI" | grep -E "TriggerResults|slimmedJetsPuppi|packedPFCandidates|lostTracks"
done

# Stage-0 FWLite preflight on ALL 3 DISTINCT LFNs (aborts immediately via set -euo pipefail if any file fails
# per-menu HLT matching, 7 MET flags, >=1 finite BvsAll jet parity to 1e-6, duplicate-label policy, or certified lumis!)
python3 "$PILOT_REPO/scripts/preflight_stage0_lfns.py" \
  --muon0-uri "$MUON0_URI" \
  --muon1-uri "$MUON1_URI" \
  --dy-mc-uri "$DY_MC_URI" \
  --golden-json "$GOLDEN" \
  --met-process PAT \
  --duplicate-btag-policy reject \
  --out-json "$PILOT_EOS_OUT/stage0_preflight_report.json"

# Step B: Stream <= 10,000 source events per file (up to 30,000 total across the 3 shards) into $PILOT_EOS_OUT
/usr/bin/time -v cmsRun Analysis/DisplacedTrkEff2024/python/run2024_ntuplizer_cfg.py \
  isMC=False maxEvents=10000 metProcess=PAT lumiJson="$GOLDEN" \
  inputFiles="$MUON0_URI" \
  outFile="$PILOT_EOS_OUT/pilot_run2024d_muon0_10k.root"

/usr/bin/time -v cmsRun Analysis/DisplacedTrkEff2024/python/run2024_ntuplizer_cfg.py \
  isMC=False maxEvents=10000 metProcess=PAT lumiJson="$GOLDEN" \
  inputFiles="$MUON1_URI" \
  outFile="$PILOT_EOS_OUT/pilot_run2024d_muon1_10k.root"

/usr/bin/time -v cmsRun Analysis/DisplacedTrkEff2024/python/run2024_ntuplizer_cfg.py \
  isMC=True maxEvents=10000 metProcess=PAT \
  inputFiles="$DY_MC_URI" \
  outFile="$PILOT_EOS_OUT/pilot_summer24_dy_10k.root"

# Step C: Run real-pilot analysis consuming BOTH the Stage-0 report AND all 3 distinct ROOT shards!
#         Enforces per-shard 13/6/14-bin v7 audits, finite monotonic counters, per-data-shard Golden JSON
#         VisitedLumis certification BEFORE merging, explicit PU weights, and non-zero exit on any defect.
python3 "$PILOT_REPO/scripts/run_2024_pipeline.py" \
  --mode real-pilot \
  --stage0-report "$PILOT_EOS_OUT/stage0_preflight_report.json" \
  --muon0-root "$PILOT_EOS_OUT/pilot_run2024d_muon0_10k.root" \
  --muon1-root "$PILOT_EOS_OUT/pilot_run2024d_muon1_10k.root" \
  --dy-mc-root "$PILOT_EOS_OUT/pilot_summer24_dy_10k.root" \
  --golden-json "$GOLDEN" \
  --pu-json "$PU_JSON" \
  --out-dir "$PILOT_REPO/outputs/tracking/real_pilot" \
  --work-dir "$PILOT_EOS_OUT/pipeline_work" \
  --n-bootstrap 200
```
````

### `configs/samples_2024.yaml`
```yaml
# Bounded 2024 Pilot Configuration — Grounded in verified CMSSW_15_0_6 & MR !44 (67211db0)
# Note: External K0sAnalysisRun3 values are treated as unverified hypotheses and must be checked via DAS/EDM provenance.
pilot_scope:
  mode: "bounded_pilot"
  max_events_initial_smoke: 10000
  cmssw_release: "CMSSW_15_0_6"
  scram_arch: "el9_amd64_gcc12"
  reference_bfrag_mr: "https://gitlab.cern.ch/cms-latvia/long-ex-top-mass/-/merge_requests/44"
  reference_bfrag_commit: "67211db0cf516cc0142097f2b8ff97661a92bc64"

campaign:
  year: 2024
  sqrt_s_tev: 13.6
  pilot_era: "Run2024D"
  lumi_status: "unverified_pending_brilcalc_on_selected_files"
  global_tags:
    data: "auto:run3_data"
    mc: "auto:phase1_2024_realistic"
  golden_json: "/eos/user/c/cmsdqm/www/CAF/certification/Collisions24/Cert_Collisions2024_378981_386951_Golden.json"

# 2024 tracker issue windows from CMS-DP-2025-026 (track-level coordinates)
detector_windows_2024:
  bpix_affected:
    eta_range: [-1.5, -0.2]
    phi_range: [-1.1, -0.9]
  fpix_affected_from_run_382795:
    eta_max: -1.4
    phi_min: 2.5
    transition_run: 382795

triggers:
  zmumu_pilot:
    - "HLT_Mu17_TrkIsoVVL_Mu8_TrkIsoVVL_DZ_Mass3p8_v"
    - "HLT_IsoMu24_v"

met_filters:
  - "Flag_goodVertices"
  - "Flag_globalSuperTightHalo2016Filter"
  - "Flag_EcalDeadCellTriggerPrimitiveFilter"
  - "Flag_BadPFMuonFilter"
  - "Flag_BadPFMuonDzFilter"
  - "Flag_hfNoisyHitsFilter"
  - "Flag_eeBadScFilter"

# Candidate single-era pilot datasets — verify exact reprocessing/tier compatibility on lxplus DAS before running!
pilot_datasets:
  data_muon0_candidates:
    das_candidates:
      - "/Muon0/Run2024D-2024CDEReprocessing-v1/MINIAOD"
      - "/Muon0/Run2024D-PromptReco-v1/MINIAOD"
    verification_status: "verify_via_dasgoclient_and_edmProvDump"
    stream_priority: 1
  data_muon1_candidates:
    das_candidates:
      - "/Muon1/Run2024D-2024CDEReprocessing-v1/MINIAOD"
      - "/Muon1/Run2024D-PromptReco-v1/MINIAOD"
    verification_status: "verify_via_dasgoclient_and_edmProvDump"
    stream_priority: 2
  mc_dy_inclusive_candidates:
    das_candidates:
      - "/DYto2Mu-2Jets_Bin-MLL-50_TuneCP5_13p6TeV_amcatnloFXFX-pythia8/RunIII2024Summer24MiniAODv6-150X_mcRun3_2024_realistic_v2-*/MINIAODSIM"
      - "/DYto2L-2Jets_MLL-50_TuneCP5_13p6TeV_amcatnloFXFX-pythia8/RunIII2024Summer24MiniAODv6-150X_mcRun3_2024_realistic_v2-*/MINIAODSIM"
    verification_status: "verify_non_empty_in_das_and_genXsecAnalyzer"
  mc_ttbar_verified_eos:
    das: "/TTto2L2Nu_TuneCP5_13p6TeV_powheg-pythia8/RunIII2024Summer24MiniAODv6-150X_mcRun3_2024_realistic_v2_ext1-v2/MINIAODSIM"
    verified_eos_files_from_inventory:
      - "00c5b8bd-6eea-4d71-9823-6ed94129ac85.root"
      - "11499ac8-1123-4f4d-9823-cae1d7087cb5.root"
    verification_status: "verified_in_input_branch_inventory_cmssw_15_0_6"

jsonpog_2024:
  pileup_json: "/cvmfs/cms.cern.ch/rsync/cms-nanoAOD/jsonpog-integration/POG/LUM/2024_Summer24/puWeights.json.gz"
  require_explicit_pu_file_for_production: true
```

### `configs/binning_and_cuts.yaml`
```yaml
# Pilot Object Selections, Host-Jet Rules, Working Points (MR !44 Aligned), and Coarse Bins
constants:
  z_mass_gev: 91.1876
  k0s_mass_gev: 0.497611
  k0s_ctau_cm: 2.6844
  lambda_mass_gev: 1.115683
  pion_mass_gev: 0.13957039
  proton_mass_gev: 0.93827208
  electron_mass_gev: 0.00051099895

cms_tracker_geometry_cm:
  beampipe_radius: 2.2
  bpix_layers_2024: [2.9, 6.8, 10.9, 16.0]

event_selection:
  primary_vertex:
    min_ndof: 4.0
    max_abs_z_cm: 24.0
    max_rho_cm: 2.0
  zmumu:
    n_muons_exact: 2
    opposite_charge: true
    muon_id: "TightID"          # MediumID boolean also stored for AN-20-111 comparison
    max_pf_rel_iso04: 0.15
    max_abs_eta: 2.4
    min_pt_lead_gev: 26.0
    min_pt_sublead_gev: 15.0
    z_mass_window_nominal_gev: 10.0
    z_mass_window_ntuple_gev: 15.0
    save_zero_candidate_z_events: true

jet_selection:
  collection: "slimmedJetsPuppi"
  min_pt_gev: 30.0
  max_pt_gev: 300.0
  max_abs_eta: 2.0
  lepton_clean_dr: 0.4
  host_jet_cone_dr: 0.4
  isolated_out_of_jet_min_dr_jet20: 0.6
  btagging_veto:
    primary_upart_tags: ["pfUnifiedParticleTransformerAK4DiscriminatorsJetTags:BvsAll"]
    upart_medium_wp: 0.1272
    upart_loose_wp: 0.0246
    fallback_deepjet_tags:
      - "pfDeepFlavourJetTags:probb"
      - "pfDeepFlavourJetTags:probbb"
      - "pfDeepFlavourJetTags:problepb"
    deepjet_loose_wp: 0.0494
    fail_closed_on_missing_tag: true

v0_reconstruction:
  loose_track_pool:
    collections: ["packedPFCandidates", "lostTracks"]
    require_loose_quality: true
    max_norm_chi2: 5.0
    min_valid_hits: 6
    min_pt_raw_gev: 0.50
    max_abs_eta: 2.40
    min_dxy_sig: 0.0
    lepton_veto_dr: 0.01
  pair_prefilter:
    enable_fast_circle_default: false   # Disabled until verified on same events via auditFastFilter=True
    audit_fast_circle_in_pilot: true
    max_rphi_dca_cm: 0.20
    max_pca_radius_2d_cm: 60.0
    max_pca_abs_z_cm: 150.0
  kalman_vertex:
    fix_track_covariance: true
    use_transient_vertex_refit: true
    max_vtx_norm_chi2_nominal: 5.0
    max_vtx_norm_chi2_ntuple: 7.0
    min_cos_pointing_2d_nominal: 0.998
    min_cos_pointing_2d_alt: 0.990
    photon_conversion_veto:
      max_ee_mass_gev: 0.050
      max_abs_delta_cot_theta: 0.05
    mass_hypothesis_competition: true   # Keep candidate as Ks iff |m_pipi - mKs| < min(|m_ppi - mLam|, |m_pip - mLam|)
    k0s_mass_window_gev: [0.430, 0.565]
    sideband_paired_windows_gev:
      signal_halfwidth: 0.012           # +-12 MeV around 497.611 MeV
      sideband_inner_offset: 0.018      # [18, 42] MeV on both sides (exact width = 24 MeV = signal width)
      sideband_outer_offset: 0.042

# Stage-B Working Points — Primary aligned with audited MR !44 (67211db0)
working_points:
  WP_SameJet_Raw1p0:
    primary_for_bfrag: true
    description: "Charged PF constituent of the SAME geometrically assigned host jet with raw PF pT > 1.0 GeV and |eta| < 2.4 (MR !44 gate; puppiWeight retained for momentum sum)"
    min_probe_raw_pt_gev: 1.00
    max_probe_abs_eta: 2.40
    require_packed_pf: true
    require_same_host_jet: true
  WP_SameJet_Puppi1p0_Aux:
    primary_for_bfrag: false
    description: "Auxiliary check adding pt_raw * puppiWeight >= 1.0 GeV on top of WP_SameJet_Raw1p0"
    min_probe_raw_pt_gev: 1.00
    min_puppi_pt_gev: 1.00
    max_probe_abs_eta: 2.40
    require_packed_pf: true
    require_same_host_jet: true
  WP_SameJet_Raw0p5_Aux:
    primary_for_bfrag: false
    description: "Auxiliary check extending raw PF threshold down to 0.5 GeV in same host jet"
    min_probe_raw_pt_gev: 0.50
    max_probe_abs_eta: 2.40
    require_packed_pf: true
    require_same_host_jet: true

pilot_binning:
  # Measurement A: Candidate-level PV->SV transverse decay-length bins [cm] (coarse pilot + sub-ref bin visible)
  r_pv_2d_edges_cm: [0.05, 0.15, 0.40, 1.00, 2.90, 6.80, 16.00, 30.00]
  reference_r_bin_index: 1              # [0.15, 0.40) cm; [0.05, 0.15) cm explicitly displayed alongside

  # Parent K0s kinematic bins for reweighting / stratification checks
  parent_pt_edges_gev: [1.5, 3.0, 6.0, 12.0, 50.0]
  parent_abseta_edges: [0.0, 1.0, 2.4]

  # Measurement B: Daughter coordinates matched directly to target_coverage.csv!
  daughter_pt_edges_gev: [1.0, 2.0, 3.0, 5.0, 10.0, 20.0, 40.0]
  daughter_abseta_edges: [0.0, 0.8, 1.3, 1.7, 2.4]
  daughter_abs_dxy_edges_cm: [0.00, 0.01, 0.03, 0.06, 0.10, 0.20, 0.50, 1.00]
  third_track_dr_edges: [0.00, 0.02, 0.05, 0.10, 0.20, 0.40]
  partner_dr_edges: [0.00, 0.05, 0.10, 0.20, 0.50, 1.50]

validity_gates:
  min_raw_candidates_per_bin: 25
  min_fitted_signal_per_bin: 15.0
  min_fail_candidates_for_retention: 5
  max_rel_stat_error_supported: 0.25
```

### `configs/systematics.yaml`
```yaml
# Pilot Inference Checks, Event Bootstrap, and Systematic Sensitivity Settings
# Note: No untraceable prompt scalar or silent empty-bin default is permitted.
bootstrap:
  n_replicas_pilot: 200
  n_replicas_fast_test: 60
  seed: 20241127
  cluster_key: ["run", "lumi", "event"]

sensitivity_variations:
  measurement_a_radial:
    - "nominal_fit_ref_0p15_0p40"
    - "paired_sideband_subtraction"
    - "alt_ref_0p05_0p40"
    - "alt_ref_0p40_1p00"
    - "alt_pointing_cos_0p990"
    - "parent_pt_eta_reweighted"
  measurement_b_retention:
    - "untagged_loose_partner"
    - "tagged_partner_pass_samejet_raw1p0"
    - "paired_sideband_subtraction"
    - "exclude_2024_bpix_fpix_windows"

mc_injection_tests:
  retention_drop_fraction: 0.06         # Inject 6% drop of eligible host-jet PF links (matches trkEffDown scale)
  vertex_only_drop_slope_per_cm: 0.012  # Inject pure vertex-level loss with unchanged single-track retention
  close_pair_correlated_drop: 0.10      # Inject 10% joint pair loss when dR < 0.08

downstream_reference_benchmark:
  mr44_nominal_drop: 0.03
  mr44_up_drop: 0.00
  mr44_down_drop: 0.06
  mr44_closepair_extra_drop_dr0p1: 0.05
  target_tracks_csv: ""
  target_tracks_summary_json: "configs/target_tracks_verified_summary.json"
```

### `configs/target_tracks_verified_summary.json`
```json
{
  "source_filename": "target_tracks.csv",
  "source_sha256": "a47498d1fc8771d29000c4a194d3316ecdbc7627a27f1637c82f0d4651b25bc6",
  "denominator_charged_b_descendants": 42591,
  "denominator_zb_sum": 375365.7579589123,
  "denominator_xb_sum": 614555.7168350625,
  "fixed_categories": {
    "all_charged_B_descendants_truth_pt_gt_1": {
      "track_count": 42591,
      "zb_sum": 375365.7579589123,
      "xb_sum": 614555.7168350625,
      "track_share": 1.0,
      "zb_numerator_share": 1.0,
      "xb_numerator_share": 1.0
    },
    "benchmark_target_only_pions_abs_eta_lt_2p4": {
      "track_count": 28844,
      "zb_sum": 196295.6621364811,
      "xb_sum": 336287.4633995075,
      "track_share": 0.67723228,
      "zb_numerator_share": 0.52294504,
      "xb_numerator_share": 0.54720419
    },
    "benchmark_target_only_pions_truth_pt_1_to_10": {
      "track_count": 23078,
      "zb_sum": 110916.0208874896,
      "xb_sum": 202980.5883964312,
      "track_share": 0.54185156,
      "zb_numerator_share": 0.29548785,
      "xb_numerator_share": 0.33028834
    },
    "benchmark_target_only_pions_1_to_10_pf_matched_abs_dxy_lt_1cm": {
      "track_count": 19610,
      "zb_sum": 94858.9779831318,
      "xb_sum": 171983.0938241112,
      "track_share": 0.46042591,
      "zb_numerator_share": 0.25271079,
      "xb_numerator_share": 0.27984947
    },
    "benchmark_target_only_pions_1_to_10_missing_measured_dxy": {
      "track_count": 3467,
      "zb_sum": 16056.4040327307,
      "xb_sum": 30996.1859654918,
      "track_share": 0.08140217,
      "zb_numerator_share": 0.04277536,
      "xb_numerator_share": 0.05043674
    },
    "benchmark_target_only_pions_truth_pt_ge_10": {
      "track_count": 5766,
      "zb_sum": 85379.6412489916,
      "xb_sum": 133306.8750030762,
      "track_share": 0.13538071,
      "zb_numerator_share": 0.22745719,
      "xb_numerator_share": 0.21691585
    },
    "non_pion_or_eta_ge_2p4_descendants": {
      "track_count": 13747,
      "zb_sum": 179070.0958224311,
      "xb_sum": 278268.2534355551,
      "track_share": 0.32276772,
      "zb_numerator_share": 0.47705496,
      "xb_numerator_share": 0.45279581
    },
    "signal_tracks_in_2024_bpix_or_fpix_windows": {
      "track_count": 932,
      "zb_sum": 7989.9398800782,
      "xb_sum": 12897.8229841647,
      "track_share": 0.02188256,
      "zb_numerator_share": 0.02128575,
      "xb_numerator_share": 0.02098723
    },
    "signal_tracks_missing_nearest_pf_dr": {
      "track_count": 6786,
      "zb_sum": 57951.3368537116,
      "xb_sum": 98163.5389304608,
      "track_share": 0.15932944,
      "zb_numerator_share": 0.15438632,
      "xb_numerator_share": 0.1597309
    }
  },
  "matched_pion_abs_dxy_lt_1cm_by_pt_bin": [
    {
      "track_count": 4252,
      "zb_sum": 8682.8510984814,
      "xb_sum": 16592.560540041,
      "track_share": 0.0998333,
      "zb_numerator_share": 0.02313171,
      "xb_numerator_share": 0.02699928,
      "pt_low_gev": 1.0,
      "pt_high_gev": 2.0
    },
    {
      "track_count": 3730,
      "zb_sum": 11945.1529052821,
      "xb_sum": 22902.5182472701,
      "track_share": 0.08757719,
      "zb_numerator_share": 0.0318227,
      "xb_numerator_share": 0.03726679,
      "pt_low_gev": 2.0,
      "pt_high_gev": 3.0
    },
    {
      "track_count": 5435,
      "zb_sum": 25972.5583133697,
      "xb_sum": 47731.5669274827,
      "track_share": 0.12760912,
      "zb_numerator_share": 0.06919267,
      "xb_numerator_share": 0.07766841,
      "pt_low_gev": 3.0,
      "pt_high_gev": 5.0
    },
    {
      "track_count": 6193,
      "zb_sum": 48258.4156659987,
      "xb_sum": 84756.4481093174,
      "track_share": 0.14540631,
      "zb_numerator_share": 0.12856371,
      "xb_numerator_share": 0.13791499,
      "pt_low_gev": 5.0,
      "pt_high_gev": 10.0
    },
    {
      "track_count": 3470,
      "zb_sum": 43085.526350042,
      "xb_sum": 70126.6457425721,
      "track_share": 0.08147261,
      "zb_numerator_share": 0.11478278,
      "xb_numerator_share": 0.1141095,
      "pt_low_gev": 10.0,
      "pt_high_gev": 20.0
    },
    {
      "track_count": 1201,
      "zb_sum": 23465.5716645121,
      "xb_sum": 34936.5733658837,
      "track_share": 0.02819845,
      "zb_numerator_share": 0.06251388,
      "xb_numerator_share": 0.0568485,
      "pt_low_gev": 20.0,
      "pt_high_gev": 40.0
    },
    {
      "track_count": 234,
      "zb_sum": 6375.2542033378,
      "xb_sum": 8904.7349072435,
      "track_share": 0.00549412,
      "zb_numerator_share": 0.01698411,
      "xb_numerator_share": 0.01448971,
      "pt_low_gev": 40.0,
      "pt_high_gev": 10000.0
    }
  ]
}
```

### `cmssw_ntuplizer/plugins/BuildFile.xml`
```xml
<use name="FWCore/Framework"/>
<use name="FWCore/ParameterSet"/>
<use name="FWCore/ServiceRegistry"/>
<use name="FWCore/Common"/>
<use name="CommonTools/UtilAlgos"/>
<use name="DataFormats/BeamSpot"/>
<use name="DataFormats/Common"/>
<use name="DataFormats/HepMCCandidate"/>
<use name="DataFormats/JetReco"/>
<use name="DataFormats/Math"/>
<use name="DataFormats/MuonReco"/>
<use name="DataFormats/PatCandidates"/>
<use name="DataFormats/TrackReco"/>
<use name="DataFormats/VertexReco"/>
<use name="MagneticField/Engine"/>
<use name="MagneticField/Records"/>
<use name="MagneticField/UniformEngine"/>
<use name="RecoVertex/KalmanVertexFit"/>
<use name="RecoVertex/VertexPrimitives"/>
<use name="SimDataFormats/GeneratorProducts"/>
<use name="SimDataFormats/PileupSummaryInfo"/>
<use name="TrackingTools/PatternTools"/>
<use name="TrackingTools/Records"/>
<use name="TrackingTools/TrajectoryState"/>
<use name="TrackingTools/TransientTrack"/>
<use name="root"/>
<use name="rootmath"/>
<flags EDM_PLUGIN="1"/>
```

### `cmssw_ntuplizer/plugins/FastCircleFilter.h`
```cpp
#ifndef DISPLACED_TRK_EFF_FAST_CIRCLE_FILTER_H
#define DISPLACED_TRK_EFF_FAST_CIRCLE_FILTER_H

#include <algorithm>
#include <cmath>

namespace displaced_trk {

struct Helix2D {
  double vx;      // Reference point x [cm]
  double vy;      // Reference point y [cm]
  double vz;      // Reference point z [cm]
  double px;      // Momentum x at reference point [GeV]
  double py;      // Momentum y at reference point [GeV]
  double pz;      // Momentum z at reference point [GeV]
  int charge;     // Electric charge (+1 or -1)
};

struct FastPairCheckResult {
  bool passed = false;
  double dca2d_cm = 999.0;
  double dz_at_xing_cm = 999.0;
  double x_vtx_cm = 0.0;
  double y_vtx_cm = 0.0;
  double z_vtx_cm = 0.0;
  double mass_pipi_gev = 0.0;
  double mass_ppi_gev = 0.0;
  double mass_pip_gev = 0.0;
  double mass_ee_gev = 0.0;
  double abs_delta_cot_theta = 999.0;
};

inline double invariantMass2Body(double px1, double py1, double pz1, double m1,
                                 double px2, double py2, double pz2, double m2) {
  const double e1 = std::sqrt(px1 * px1 + py1 * py1 + pz1 * pz1 + m1 * m1);
  const double e2 = std::sqrt(px2 * px2 + py2 * py2 + pz2 * pz2 + m2 * m2);
  const double esum = e1 + e2;
  const double px = px1 + px2;
  const double py = py1 + py2;
  const double pz = pz1 + pz2;
  const double m2_val = esum * esum - (px * px + py * py + pz * pz);
  return (m2_val > 0.0) ? std::sqrt(m2_val) : 0.0;
}

// Zero-allocation analytical 2D circle intersection pre-filter in a solenoidal field B_z [Tesla].
// In CMS coordinates with B along +z: a particle of charge q moves clockwise (for q > 0) or
// counter-clockwise (for q < 0) in the (x, y) plane with radius R [cm] = pT [GeV] / (0.00299792458 * Bz [T]).
inline FastPairCheckResult evaluateFastCirclePair(const Helix2D& t1,
                                                  const Helix2D& t2,
                                                  double bz_tesla,
                                                  double max_dca2d_cm,
                                                  double max_dz_cm,
                                                  double max_r2d_cm = 55.0) {
  FastPairCheckResult out;
  if (t1.charge * t2.charge >= 0) {
    return out;
  }

  constexpr double kC = 0.00299792458;  // GeV / (T * cm)
  const double kappa_b = std::max(std::abs(bz_tesla) * kC, 1e-6);
  const double sgn_b = (bz_tesla >= 0.0) ? 1.0 : -1.0;

  const double pt1 = std::hypot(t1.px, t1.py);
  const double pt2 = std::hypot(t2.px, t2.py);
  if (pt1 <= 1e-3 || pt2 <= 1e-3) {
    return out;
  }

  const double r1 = pt1 / kappa_b;
  const double r2 = pt2 / kappa_b;
  const double q1 = static_cast<double>(t1.charge) * sgn_b;
  const double q2 = static_cast<double>(t2.charge) * sgn_b;

  // Circle centers in transverse plane: F = q * (v x B) => center offset perpendicular to pT
  const double cx1 = t1.vx + (t1.py / (q1 * kappa_b));
  const double cy1 = t1.vy - (t1.px / (q1 * kappa_b));
  const double cx2 = t2.vx + (t2.py / (q2 * kappa_b));
  const double cy2 = t2.vy - (t2.px / (q2 * kappa_b));

  const double dx = cx2 - cx1;
  const double dy = cy2 - cy1;
  const double d = std::hypot(dx, dy);
  if (d < 1e-6) {
    return out;
  }

  // Minimum 2D distance between the two circles
  double dca2d = 0.0;
  if (d > r1 + r2) {
    dca2d = d - (r1 + r2);
  } else if (d < std::abs(r1 - r2)) {
    dca2d = std::abs(r1 - r2) - d;
  }
  if (dca2d > max_dca2d_cm) {
    out.dca2d_cm = dca2d;
    return out;
  }

  const double ux = dx / d;
  const double uy = dy / d;

  // Candidate intersection points (or midpoint of closest approach when slightly non-intersecting)
  int n_cand = 1;
  double cand_x[2] = {0.0, 0.0};
  double cand_y[2] = {0.0, 0.0};

  if (d >= r1 + r2) {
    cand_x[0] = cx1 + ux * (r1 + 0.5 * dca2d);
    cand_y[0] = cy1 + uy * (r1 + 0.5 * dca2d);
  } else if (d <= std::abs(r1 - r2)) {
    const double sgn = (r1 >= r2) ? 1.0 : -1.0;
    cand_x[0] = cx1 + sgn * ux * (r1 - 0.5 * dca2d);
    cand_y[0] = cy1 + sgn * uy * (r1 - 0.5 * dca2d);
  } else {
    const double a = (r1 * r1 - r2 * r2 + d * d) / (2.0 * d);
    const double h2 = std::max(0.0, r1 * r1 - a * a);
    const double h = std::sqrt(h2);
    const double mx = cx1 + a * ux;
    const double my = cy1 + a * uy;
    cand_x[0] = mx - h * uy;
    cand_y[0] = my + h * ux;
    cand_x[1] = mx + h * uy;
    cand_y[1] = my - h * ux;
    n_cand = (h > 1e-4) ? 2 : 1;
  }

  const double cot1 = t1.pz / pt1;
  const double cot2 = t2.pz / pt2;
  const double abs_dcot = std::abs(cot1 - cot2);

  auto propagateToPoint = [&](const Helix2D& trk, double cx, double cy, double r, double q,
                              double x, double y, double& z_out, double& px_out, double& py_out) {
    const double rx0 = trk.vx - cx;
    const double ry0 = trk.vy - cy;
    const double rx1 = x - cx;
    const double ry1 = y - cy;
    // Signed turning angle delta_phi along helix; for charge q, phi_pos decreases as s * (-q / R)
    const double cross = rx0 * ry1 - ry0 * rx1;
    const double dot = rx0 * rx1 + ry0 * ry1;
    const double dphi = std::atan2(cross, dot);
    // Arc length s along momentum direction: tangent at (vx,vy) is (-q * ry0 / R, +q * rx0 / R)
    const double s_2d = -q * r * dphi;
    const double pt = std::hypot(trk.px, trk.py);
    z_out = trk.vz + s_2d * (trk.pz / pt);
    const double c = std::cos(dphi);
    const double s = std::sin(dphi);
    px_out = trk.px * c - trk.py * s;
    py_out = trk.px * s + trk.py * c;
  };

  double best_dz = 1e9;
  int best_idx = -1;
  double best_z1 = 0.0, best_z2 = 0.0;
  double best_px1 = 0.0, best_py1 = 0.0, best_px2 = 0.0, best_py2 = 0.0;

  for (int ic = 0; ic < n_cand; ++ic) {
    const double r_vtx = std::hypot(cand_x[ic], cand_y[ic]);
    if (r_vtx > max_r2d_cm) {
      continue;
    }
    double z1 = 0.0, px1 = 0.0, py1 = 0.0;
    double z2 = 0.0, px2 = 0.0, py2 = 0.0;
    propagateToPoint(t1, cx1, cy1, r1, q1, cand_x[ic], cand_y[ic], z1, px1, py1);
    propagateToPoint(t2, cx2, cy2, r2, q2, cand_x[ic], cand_y[ic], z2, px2, py2);
    const double dz = std::abs(z1 - z2);
    if (dz < best_dz) {
      best_dz = dz;
      best_idx = ic;
      best_z1 = z1;
      best_z2 = z2;
      best_px1 = px1;
      best_py1 = py1;
      best_px2 = px2;
      best_py2 = py2;
    }
  }

  if (best_idx < 0 || best_dz > max_dz_cm) {
    out.dca2d_cm = dca2d;
    out.dz_at_xing_cm = best_dz;
    return out;
  }

  constexpr double kMpi = 0.13957039;
  constexpr double kMp = 0.93827208;
  constexpr double kMe = 0.00051099895;

  out.passed = true;
  out.dca2d_cm = dca2d;
  out.dz_at_xing_cm = best_dz;
  out.x_vtx_cm = cand_x[best_idx];
  out.y_vtx_cm = cand_y[best_idx];
  out.z_vtx_cm = 0.5 * (best_z1 + best_z2);
  out.abs_delta_cot_theta = abs_dcot;
  out.mass_pipi_gev = invariantMass2Body(best_px1, best_py1, t1.pz, kMpi,
                                         best_px2, best_py2, t2.pz, kMpi);
  out.mass_ppi_gev = invariantMass2Body(best_px1, best_py1, t1.pz, kMp,
                                        best_px2, best_py2, t2.pz, kMpi);
  out.mass_pip_gev = invariantMass2Body(best_px1, best_py1, t1.pz, kMpi,
                                        best_px2, best_py2, t2.pz, kMp);
  out.mass_ee_gev = invariantMass2Body(best_px1, best_py1, t1.pz, kMe,
                                       best_px2, best_py2, t2.pz, kMe);
  return out;
}

}  // namespace displaced_trk

#endif  // DISPLACED_TRK_EFF_FAST_CIRCLE_FILTER_H
```

### `cmssw_ntuplizer/plugins/AnalyzerHelpers.h`
```cpp
#ifndef DISPLACED_TRK_EFF_2024_ANALYZER_HELPERS_H
#define DISPLACED_TRK_EFF_2024_ANALYZER_HELPERS_H

// Standalone C++17 helpers shared between DisplacedK0sBJetAnalyzer.cc and local clang++ unit tests.
// Verified against CMSSW_15_0_6 DataFormats/PatCandidates/interface/Jet.h:203
// (`const std::vector<std::pair<std::string, float>>& getPairDiscri() const`)
// and single-precision float32 covariance packing inside DataFormats/TrackReco/interface/TrackBase.h.

#include <algorithm>
#include <cmath>
#include <string>
#include <utility>
#include <vector>

#include "TMatrixDSym.h"
#include "TVectorD.h"

namespace displaced_trk {

struct BDiscLookup {
  bool found = false;
  int match_count = 0;
  double value = -1000.0;
};

// Reverse scan over jet.getPairDiscri(), matching CMSSW pat::Jet::bDiscriminator()
// (which returns the LAST matching pair when updated tags are appended) while counting duplicates.
inline BDiscLookup lookupJetBDiscriminatorReverse(
    const std::vector<std::pair<std::string, float>>& pairs,
    const std::string& label) {
  BDiscLookup out;
  for (auto it = pairs.rbegin(); it != pairs.rend(); ++it) {
    if (it->first == label) {
      if (!out.found) {
        out.found = true;
        out.value = static_cast<double>(it->second);
      }
      ++out.match_count;
    }
  }
  return out;
}

template <typename SymMat5>
inline bool checkSymMatrix5x5Eigen(const SymMat5& cov, double& min_eig_out) {
  TMatrixDSym mat(5);
  for (unsigned int i = 0; i < 5; ++i) {
    for (unsigned int j = 0; j < 5; ++j) {
      const double v = static_cast<double>(cov(i, j));
      if (!std::isfinite(v)) {
        min_eig_out = -1.0;
        return false;
      }
      mat(i, j) = v;
    }
  }
  TVectorD eig(5);
  mat.EigenVectors(eig);
  double min_eig = eig(0);
  for (unsigned int i = 0; i < 5; ++i) {
    if (!std::isfinite(eig(i))) {
      min_eig_out = -1.0;
      return false;
    }
    if (eig(i) < min_eig) min_eig = eig(i);
  }
  min_eig_out = min_eig;
  return true;
}

template <typename TrackT>
struct TrackCovFixResult {
  TrackT track;
  bool repaired = false;
  bool valid = false;
};

// Scale-aware covariance positive-definiteness guard with mandatory final post-packing verification.
// Prevents float32 ULP underflow on large diagonal blocks (e.g. 10000.0f + 1e-4f == 10000.0f) and
// marks any still-non-SPD packed covariance as `valid = false` so callers reject irreparable tracks.
template <typename TrackT, typename CovMatT, typename MakeTrackFn>
inline TrackCovFixResult<TrackT> regularizePackedTrackCovariance(
    CovMatT cov,
    MakeTrackFn&& make_track,
    double delta = 1e-5) {
  bool repaired = false;
  for (unsigned int i = 0; i < 5; ++i) {
    for (unsigned int j = 0; j < 5; ++j) {
      if (!std::isfinite(cov(i, j))) {
        cov(i, j) = (i == j) ? 1e-4 : 0.0;
        repaired = true;
      }
    }
  }

  double min_eig = 0.0;
  const bool eig_finite = checkSymMatrix5x5Eigen(cov, min_eig);
  if (!eig_finite) {
    for (unsigned int i = 0; i < 5; ++i) {
      for (unsigned int j = 0; j < 5; ++j) {
        cov(i, j) = (i == j) ? std::max(static_cast<double>(cov(i, i)), 1e-4) : 0.0;
      }
    }
    repaired = true;
  } else if (min_eig <= 1e-7) {
    const double base_shift = (1e-7 - min_eig) + delta;
    for (unsigned int i = 0; i < 5; ++i) {
      cov(i, i) += base_shift + 1e-5 * std::abs(static_cast<double>(cov(i, i)));
    }
    repaired = true;
  }

  TrackT out_tk = make_track(cov);
  double packed_min_eig = 0.0;
  bool packed_ok = checkSymMatrix5x5Eigen(out_tk.covariance(), packed_min_eig) && (packed_min_eig > 0.0);

  if (!packed_ok) {
    // Multiplicative + additive diagonal inflation exceeding float32 ULP at arbitrary diagonal scale
    for (unsigned int i = 0; i < 5; ++i) {
      cov(i, i) += std::max(1e-4, 1e-3 * std::abs(static_cast<double>(cov(i, i))));
    }
    out_tk = make_track(cov);
    repaired = true;
    packed_ok = checkSymMatrix5x5Eigen(out_tk.covariance(), packed_min_eig) && (packed_min_eig > 0.0);
  }

  if (!packed_ok) {
    // Last-resort diagonal-only fallback before declaring the track irreparable
    for (unsigned int i = 0; i < 5; ++i) {
      const double d_ii = std::isfinite(cov(i, i)) ? std::max(std::abs(static_cast<double>(cov(i, i))), 1e-4) : 1e-4;
      for (unsigned int j = 0; j < 5; ++j) {
        cov(i, j) = (i == j) ? d_ii : 0.0;
      }
    }
    out_tk = make_track(cov);
    repaired = true;
    packed_ok = checkSymMatrix5x5Eigen(out_tk.covariance(), packed_min_eig) && (packed_min_eig > 0.0);
  }

  return TrackCovFixResult<TrackT>{std::move(out_tk), repaired, packed_ok};
}

}  // namespace displaced_trk

#endif  // DISPLACED_TRK_EFF_2024_ANALYZER_HELPERS_H
```

### `cmssw_ntuplizer/plugins/DisplacedK0sBJetAnalyzer.cc`
```cpp
// CMSSW_15_0_6 MiniAODv6 Bounded-Pilot EDAnalyzer for 2024 Displaced-Pion Measurements A & B
// Grounded in verified CMSSW_15_0_6 TransientVertex headers and cms-latvia/long-ex-top-mass MR !44
// (same-host-jet PF constituent identity, raw pT > 1 GeV, separated partner vs third-track dR).

#include <algorithm>
#include <cmath>
#include <limits>
#include <memory>
#include <string>
#include <unordered_map>
#include <unordered_set>
#include <utility>
#include <vector>

#include "CommonTools/UtilAlgos/interface/TFileService.h"
#include "DataFormats/BeamSpot/interface/BeamSpot.h"
#include "DataFormats/Common/interface/TriggerResults.h"
#include "DataFormats/Math/interface/deltaR.h"
#include "DataFormats/MuonReco/interface/MuonPFIsolation.h"
#include "DataFormats/PatCandidates/interface/Jet.h"
#include "DataFormats/PatCandidates/interface/Muon.h"
#include "DataFormats/PatCandidates/interface/PackedCandidate.h"
#include "DataFormats/TrackReco/interface/Track.h"
#include "DataFormats/VertexReco/interface/Vertex.h"
#include "FWCore/Common/interface/TriggerNames.h"
#include "FWCore/Framework/interface/Event.h"
#include "FWCore/Framework/interface/MakerMacros.h"
#include "FWCore/Framework/interface/one/EDAnalyzer.h"
#include "FWCore/ParameterSet/interface/ConfigurationDescriptions.h"
#include "FWCore/ParameterSet/interface/ParameterSet.h"
#include "FWCore/ParameterSet/interface/ParameterSetDescription.h"
#include "FWCore/ServiceRegistry/interface/Service.h"
#include "FWCore/Utilities/interface/Exception.h"
#include "MagneticField/Engine/interface/MagneticField.h"
#include "MagneticField/Records/interface/IdealMagneticFieldRecord.h"
#include "MagneticField/UniformEngine/interface/UniformMagneticField.h"
#include "RecoVertex/KalmanVertexFit/interface/KalmanVertexFitter.h"
#include "RecoVertex/VertexPrimitives/interface/TransientVertex.h"
#include "SimDataFormats/GeneratorProducts/interface/GenEventInfoProduct.h"
#include "SimDataFormats/PileupSummaryInfo/interface/PileupSummaryInfo.h"
#include "TrackingTools/PatternTools/interface/TwoTrackMinimumDistance.h"
#include "TrackingTools/Records/interface/TransientTrackRecord.h"
#include "TrackingTools/TrajectoryState/interface/TrajectoryStateClosestToPoint.h"
#include "TrackingTools/TransientTrack/interface/TransientTrack.h"
#include "TrackingTools/TransientTrack/interface/TransientTrackBuilder.h"

#include "Math/SMatrix.h"
#include "Math/SVector.h"
#include "TH1D.h"
#include "TMatrixDSym.h"
#include "TTree.h"
#include "TVectorD.h"

#include "AnalyzerHelpers.h"
#include "FastCircleFilter.h"

namespace {

// Covariance positive-definiteness guard used ONLY for vertex-fitting TransientTracks;
// delegates to AnalyzerHelpers.h for scale-aware float32 regularization AND final post-packing eigenvalue verification.
displaced_trk::TrackCovFixResult<reco::Track> fixTrackCovariance(const reco::Track& tk, double delta = 1e-5) {
  auto makeTrack = [&](const reco::TrackBase::CovarianceMatrix& cov) {
    return reco::Track(tk.chi2(), tk.ndof(), tk.referencePoint(), tk.momentum(),
                       tk.charge(), cov, tk.algo(), reco::TrackBase::undefQuality);
  };
  return displaced_trk::regularizePackedTrackCovariance<reco::Track>(tk.covariance(), makeTrack, delta);
}

using displaced_trk::BDiscLookup;
using displaced_trk::lookupJetBDiscriminatorReverse;

bool inBPixWindow2024(double eta, double phi) {
  return (eta > -1.5 && eta < -0.2 && phi > -1.1 && phi < -0.9);
}

bool inFPixWindow2024(double eta, double phi) {
  return (eta < -1.4 && phi > 2.5);
}

}  // namespace

class DisplacedK0sBJetAnalyzer : public edm::one::EDAnalyzer<edm::one::SharedResources> {
public:
  explicit DisplacedK0sBJetAnalyzer(const edm::ParameterSet& iConfig);
  ~DisplacedK0sBJetAnalyzer() override = default;
  static void fillDescriptions(edm::ConfigurationDescriptions& descriptions);

private:
  void analyze(const edm::Event& iEvent, const edm::EventSetup& iSetup) override;
  void clearCandidateBranches();

  const bool isMC_;
  const bool useESMagneticField_;
  const bool enableFastCirclePreFilter_;
  const bool saveZeroCandidateZEvents_;
  const std::vector<std::string> hltPatterns_;
  const std::vector<std::string> metFilterNames_;
  const std::string upartBTagName_;
  const double upartVetoWP_;
  const double deepJetLooseWP_;

  edm::EDGetTokenT<edm::TriggerResults> hltToken_;
  edm::EDGetTokenT<edm::TriggerResults> metFilterToken_;
  edm::EDGetTokenT<reco::BeamSpot> beamSpotToken_;
  edm::EDGetTokenT<std::vector<reco::Vertex>> pvToken_;
  edm::EDGetTokenT<std::vector<pat::Muon>> muonToken_;
  edm::EDGetTokenT<std::vector<pat::Jet>> jetToken_;
  edm::EDGetTokenT<std::vector<pat::PackedCandidate>> pfCandToken_;
  edm::EDGetTokenT<std::vector<pat::PackedCandidate>> lostTrackToken_;
  edm::EDGetTokenT<GenEventInfoProduct> genInfoToken_;
  edm::EDGetTokenT<std::vector<PileupSummaryInfo>> puToken_;
  edm::ESGetToken<TransientTrackBuilder, TransientTrackRecord> ttBuilderToken_;
  edm::ESGetToken<MagneticField, IdealMagneticFieldRecord> magFieldToken_;

  TH1D* hCutflow_ = nullptr;
  TH1D* hGenSumw_ = nullptr;
  TH1D* hEventAudit_ = nullptr;
  TH1D* hFastFilterAudit_ = nullptr;
  TH1D* hPFIdentityAudit_ = nullptr;
  TH1D* hVtxPairAudit_ = nullptr;
  TTree* lumiTree_ = nullptr;
  TTree* eventTree_ = nullptr;

  unsigned int visitedRun_ = 0;
  unsigned int visitedLumi_ = 0;
  std::unordered_set<unsigned long long> seenRunLumis_;

  // Compact baseline Z->mumu event record (saved for ALL selected Z events, including 0-V0 events!)
  unsigned int run_ = 0;
  unsigned int luminosityBlock_ = 0;
  unsigned long long event_ = 0;
  int nPV_ = 0;
  float puTrueInt_ = 0.f;
  float genWeight_ = 1.f;
  unsigned int hltMask_ = 0;
  bool metFiltersAllPresent_ = false;
  bool passMetFilters_ = false;
  bool passTightZWindow10_ = false;
  bool bothMuonsTight_ = false;
  bool btagUParTAvailable_ = false;
  bool btagDeepJetAvailable_ = false;
  bool passUParTBVeto_ = false;
  bool passDeepJetBVeto_ = false;
  int nSelJets30_ = 0;
  float diMuMass_ = 0.f, diMuPt_ = 0.f;
  float mu1Pt_ = 0.f, mu1Eta_ = 0.f, mu2Pt_ = 0.f, mu2Eta_ = 0.f;

  // Selected V0 candidate branches (both Ks and Lambda hypotheses recorded explicitly)
  std::vector<int> v0_type_;            // 1 = Ks wins competition, 2 = Lambda, 3 = Lambdabar
  std::vector<bool> v0_passFastCircle_; // Same-event audit of FastCircleFilter
  std::vector<bool> v0_competesLambda_; // True if |m_ppi - mLam| < 0.05 or |m_pip - mLam| < 0.05
  std::vector<float> v0_mass_, v0_m_pipi_, v0_m_ppi_, v0_m_pip_, v0_m_ee_, v0_dcot_;
  std::vector<float> v0_pt_, v0_eta_, v0_phi_;
  std::vector<float> v0_r2d_pv_, v0_r2d_pv_err_, v0_r2d_det_;
  std::vector<float> v0_chi2ndof_, v0_dca_, v0_cosPointPV_;
  std::vector<int> v0_jetIdx_;          // Geometrically assigned host jet (min dR < 0.4 among selJets), -1 if none
  std::vector<float> v0_jetPt_, v0_jetEta_, v0_drHostJet_, v0_minDrJet20_;

  // Daughter branches (d1 = positive, d2 = negative)
  std::vector<int> d1_src_, d1_key_, d1_candJetIdx_, d1_nHits_, d1_nPixHits_, d1_lostInnerHits_, d1_fromPV_;
  std::vector<float> d1_pt_raw_, d1_pt_trk_, d1_pt_refit_, d1_eta_, d1_phi_, d1_puppiW_;
  std::vector<float> d1_dxy_, d1_dxyErr_, d1_dz_, d1_dzErr_, d1_normChi2_;
  std::vector<float> d1_drPartner_, d1_drThirdJetChg_;
  std::vector<int> d1_thirdStatus_;     // 1 = valid 3rd charged constituent in host jet, 0 = none
  std::vector<bool> d1_isPFCand_, d1_isSameHostJet_, d1_passSameJetRaw1p0_, d1_passSameJetRaw0p5_;
  std::vector<bool> d1_inBPixWin24_, d1_inFPixWin24_;

  std::vector<int> d2_src_, d2_key_, d2_candJetIdx_, d2_nHits_, d2_nPixHits_, d2_lostInnerHits_, d2_fromPV_;
  std::vector<float> d2_pt_raw_, d2_pt_trk_, d2_pt_refit_, d2_eta_, d2_phi_, d2_puppiW_;
  std::vector<float> d2_dxy_, d2_dxyErr_, d2_dz_, d2_dzErr_, d2_normChi2_;
  std::vector<float> d2_drPartner_, d2_drThirdJetChg_;
  std::vector<int> d2_thirdStatus_;
  std::vector<bool> d2_isPFCand_, d2_isSameHostJet_, d2_passSameJetRaw1p0_, d2_passSameJetRaw0p5_;
  std::vector<bool> d2_inBPixWin24_, d2_inFPixWin24_;
};

DisplacedK0sBJetAnalyzer::DisplacedK0sBJetAnalyzer(const edm::ParameterSet& iConfig)
    : isMC_(iConfig.getParameter<bool>("isMC")),
      useESMagneticField_(iConfig.getParameter<bool>("useESMagneticField")),
      enableFastCirclePreFilter_(iConfig.getParameter<bool>("enableFastCirclePreFilter")),
      saveZeroCandidateZEvents_(iConfig.getParameter<bool>("saveZeroCandidateZEvents")),
      hltPatterns_(iConfig.getParameter<std::vector<std::string>>("hltPatterns")),
      metFilterNames_(iConfig.getParameter<std::vector<std::string>>("metFilters")),
      upartBTagName_(iConfig.getParameter<std::string>("upartBTagName")),
      upartVetoWP_(iConfig.getParameter<double>("upartVetoWP")),
      deepJetLooseWP_(iConfig.getParameter<double>("deepJetLooseWP")),
      hltToken_(consumes<edm::TriggerResults>(iConfig.getParameter<edm::InputTag>("hltResults"))),
      metFilterToken_(consumes<edm::TriggerResults>(iConfig.getParameter<edm::InputTag>("metFilterResults"))),
      beamSpotToken_(consumes<reco::BeamSpot>(iConfig.getParameter<edm::InputTag>("beamSpot"))),
      pvToken_(consumes<std::vector<reco::Vertex>>(iConfig.getParameter<edm::InputTag>("vertices"))),
      muonToken_(consumes<std::vector<pat::Muon>>(iConfig.getParameter<edm::InputTag>("muons"))),
      jetToken_(consumes<std::vector<pat::Jet>>(iConfig.getParameter<edm::InputTag>("jets"))),
      pfCandToken_(consumes<std::vector<pat::PackedCandidate>>(iConfig.getParameter<edm::InputTag>("pfCandidates"))),
      lostTrackToken_(consumes<std::vector<pat::PackedCandidate>>(iConfig.getParameter<edm::InputTag>("lostTracks"))) {
  usesResource("TFileService");
  if (useESMagneticField_) {
    ttBuilderToken_ = esConsumes<TransientTrackBuilder, TransientTrackRecord>(edm::ESInputTag("", "TransientTrackBuilder"));
    magFieldToken_ = esConsumes<MagneticField, IdealMagneticFieldRecord>();
  }
  if (isMC_) {
    genInfoToken_ = consumes<GenEventInfoProduct>(iConfig.getParameter<edm::InputTag>("genInfo"));
    puToken_ = consumes<std::vector<PileupSummaryInfo>>(iConfig.getParameter<edm::InputTag>("pileupInfo"));
  }

  edm::Service<TFileService> fs;
  hCutflow_ = fs->make<TH1D>("h_cutflow", "Pilot Cutflow;Step;Weighted Events", 8, 0.5, 8.5);
  hGenSumw_ = fs->make<TH1D>("h_genEventSumw", "Pre-filter MC generator weight sums;Bin;Value", 3, 0.0, 3.0);
  hEventAudit_ = fs->make<TH1D>("h_eventAudit", "Unweighted Event & Missing-Input Audit;Category;Events", 13, 0.0, 13.0);
  hFastFilterAudit_ = fs->make<TH1D>("h_fastFilterAudit", "Ks [0.48,0.515] All vs FastCirclePassed;Bin;Candidates", 2, 0.0, 2.0);
  hPFIdentityAudit_ = fs->make<TH1D>("h_pfIdentityAudit", "Jet daughterPtr EDM Identity Audit;Category;Links", 6, 0.0, 6.0);
  hVtxPairAudit_ = fs->make<TH1D>("h_vtxPairAudit", "Pool Dedup, Cov Repair & V0 Pre-DCA/Post-DCA/Selected Audit;Category;Counts", 14, 0.0, 14.0);

  lumiTree_ = fs->make<TTree>("VisitedLumis", "Distinct input (run, luminosityBlock) pairs visited before triggers");
  lumiTree_->Branch("run", &visitedRun_, "run/i");
  lumiTree_->Branch("luminosityBlock", &visitedLumi_, "luminosityBlock/i");

  eventTree_ = fs->make<TTree>("Events", "Compact Z->mumu pilot events and V0 candidates");
  eventTree_->Branch("run", &run_, "run/i");
  eventTree_->Branch("luminosityBlock", &luminosityBlock_, "luminosityBlock/i");
  eventTree_->Branch("event", &event_, "event/l");
  eventTree_->Branch("nPV", &nPV_, "nPV/I");
  eventTree_->Branch("puTrueInt", &puTrueInt_, "puTrueInt/F");
  eventTree_->Branch("genWeight", &genWeight_, "genWeight/F");
  eventTree_->Branch("hltMask", &hltMask_, "hltMask/i");
  eventTree_->Branch("metFiltersAllPresent", &metFiltersAllPresent_, "metFiltersAllPresent/O");
  eventTree_->Branch("passMetFilters", &passMetFilters_, "passMetFilters/O");
  eventTree_->Branch("passTightZWindow10", &passTightZWindow10_, "passTightZWindow10/O");
  eventTree_->Branch("bothMuonsTight", &bothMuonsTight_, "bothMuonsTight/O");
  eventTree_->Branch("btagUParTAvailable", &btagUParTAvailable_, "btagUParTAvailable/O");
  eventTree_->Branch("btagDeepJetAvailable", &btagDeepJetAvailable_, "btagDeepJetAvailable/O");
  eventTree_->Branch("passUParTBVeto", &passUParTBVeto_, "passUParTBVeto/O");
  eventTree_->Branch("passDeepJetBVeto", &passDeepJetBVeto_, "passDeepJetBVeto/O");
  eventTree_->Branch("nSelJets30", &nSelJets30_, "nSelJets30/I");
  eventTree_->Branch("diMuMass", &diMuMass_, "diMuMass/F");
  eventTree_->Branch("diMuPt", &diMuPt_, "diMuPt/F");
  eventTree_->Branch("mu1Pt", &mu1Pt_, "mu1Pt/F");
  eventTree_->Branch("mu1Eta", &mu1Eta_, "mu1Eta/F");
  eventTree_->Branch("mu2Pt", &mu2Pt_, "mu2Pt/F");
  eventTree_->Branch("mu2Eta", &mu2Eta_, "mu2Eta/F");

  eventTree_->Branch("v0_type", &v0_type_);
  eventTree_->Branch("v0_passFastCircle", &v0_passFastCircle_);
  eventTree_->Branch("v0_competesLambda", &v0_competesLambda_);
  eventTree_->Branch("v0_mass", &v0_mass_);
  eventTree_->Branch("v0_m_pipi", &v0_m_pipi_);
  eventTree_->Branch("v0_m_ppi", &v0_m_ppi_);
  eventTree_->Branch("v0_m_pip", &v0_m_pip_);
  eventTree_->Branch("v0_m_ee", &v0_m_ee_);
  eventTree_->Branch("v0_dcot", &v0_dcot_);
  eventTree_->Branch("v0_pt", &v0_pt_);
  eventTree_->Branch("v0_eta", &v0_eta_);
  eventTree_->Branch("v0_phi", &v0_phi_);
  eventTree_->Branch("v0_r2d_pv", &v0_r2d_pv_);
  eventTree_->Branch("v0_r2d_pv_err", &v0_r2d_pv_err_);
  eventTree_->Branch("v0_r2d_det", &v0_r2d_det_);
  eventTree_->Branch("v0_chi2ndof", &v0_chi2ndof_);
  eventTree_->Branch("v0_dca", &v0_dca_);
  eventTree_->Branch("v0_cosPointPV", &v0_cosPointPV_);
  eventTree_->Branch("v0_jetIdx", &v0_jetIdx_);
  eventTree_->Branch("v0_jetPt", &v0_jetPt_);
  eventTree_->Branch("v0_jetEta", &v0_jetEta_);
  eventTree_->Branch("v0_drHostJet", &v0_drHostJet_);
  eventTree_->Branch("v0_minDrJet20", &v0_minDrJet20_);

  eventTree_->Branch("d1_src", &d1_src_);
  eventTree_->Branch("d1_key", &d1_key_);
  eventTree_->Branch("d1_candJetIdx", &d1_candJetIdx_);
  eventTree_->Branch("d1_nHits", &d1_nHits_);
  eventTree_->Branch("d1_nPixHits", &d1_nPixHits_);
  eventTree_->Branch("d1_lostInnerHits", &d1_lostInnerHits_);
  eventTree_->Branch("d1_fromPV", &d1_fromPV_);
  eventTree_->Branch("d1_pt_raw", &d1_pt_raw_);
  eventTree_->Branch("d1_pt_trk", &d1_pt_trk_);
  eventTree_->Branch("d1_pt_refit", &d1_pt_refit_);
  eventTree_->Branch("d1_eta", &d1_eta_);
  eventTree_->Branch("d1_phi", &d1_phi_);
  eventTree_->Branch("d1_puppiW", &d1_puppiW_);
  eventTree_->Branch("d1_dxy", &d1_dxy_);
  eventTree_->Branch("d1_dxyErr", &d1_dxyErr_);
  eventTree_->Branch("d1_dz", &d1_dz_);
  eventTree_->Branch("d1_dzErr", &d1_dzErr_);
  eventTree_->Branch("d1_normChi2", &d1_normChi2_);
  eventTree_->Branch("d1_drPartner", &d1_drPartner_);
  eventTree_->Branch("d1_drThirdJetChg", &d1_drThirdJetChg_);
  eventTree_->Branch("d1_thirdStatus", &d1_thirdStatus_);
  eventTree_->Branch("d1_isPFCand", &d1_isPFCand_);
  eventTree_->Branch("d1_isSameHostJet", &d1_isSameHostJet_);
  eventTree_->Branch("d1_passSameJetRaw1p0", &d1_passSameJetRaw1p0_);
  eventTree_->Branch("d1_passSameJetRaw0p5", &d1_passSameJetRaw0p5_);
  eventTree_->Branch("d1_inBPixWin24", &d1_inBPixWin24_);
  eventTree_->Branch("d1_inFPixWin24", &d1_inFPixWin24_);

  eventTree_->Branch("d2_src", &d2_src_);
  eventTree_->Branch("d2_key", &d2_key_);
  eventTree_->Branch("d2_candJetIdx", &d2_candJetIdx_);
  eventTree_->Branch("d2_nHits", &d2_nHits_);
  eventTree_->Branch("d2_nPixHits", &d2_nPixHits_);
  eventTree_->Branch("d2_lostInnerHits", &d2_lostInnerHits_);
  eventTree_->Branch("d2_fromPV", &d2_fromPV_);
  eventTree_->Branch("d2_pt_raw", &d2_pt_raw_);
  eventTree_->Branch("d2_pt_trk", &d2_pt_trk_);
  eventTree_->Branch("d2_pt_refit", &d2_pt_refit_);
  eventTree_->Branch("d2_eta", &d2_eta_);
  eventTree_->Branch("d2_phi", &d2_phi_);
  eventTree_->Branch("d2_puppiW", &d2_puppiW_);
  eventTree_->Branch("d2_dxy", &d2_dxy_);
  eventTree_->Branch("d2_dxyErr", &d2_dxyErr_);
  eventTree_->Branch("d2_dz", &d2_dz_);
  eventTree_->Branch("d2_dzErr", &d2_dzErr_);
  eventTree_->Branch("d2_normChi2", &d2_normChi2_);
  eventTree_->Branch("d2_drPartner", &d2_drPartner_);
  eventTree_->Branch("d2_drThirdJetChg", &d2_drThirdJetChg_);
  eventTree_->Branch("d2_thirdStatus", &d2_thirdStatus_);
  eventTree_->Branch("d2_isPFCand", &d2_isPFCand_);
  eventTree_->Branch("d2_isSameHostJet", &d2_isSameHostJet_);
  eventTree_->Branch("d2_passSameJetRaw1p0", &d2_passSameJetRaw1p0_);
  eventTree_->Branch("d2_passSameJetRaw0p5", &d2_passSameJetRaw0p5_);
  eventTree_->Branch("d2_inBPixWin24", &d2_inBPixWin24_);
  eventTree_->Branch("d2_inFPixWin24", &d2_inFPixWin24_);
}

void DisplacedK0sBJetAnalyzer::clearCandidateBranches() {
  v0_type_.clear(); v0_passFastCircle_.clear(); v0_competesLambda_.clear();
  v0_mass_.clear(); v0_m_pipi_.clear(); v0_m_ppi_.clear(); v0_m_pip_.clear();
  v0_m_ee_.clear(); v0_dcot_.clear();
  v0_pt_.clear(); v0_eta_.clear(); v0_phi_.clear();
  v0_r2d_pv_.clear(); v0_r2d_pv_err_.clear(); v0_r2d_det_.clear();
  v0_chi2ndof_.clear(); v0_dca_.clear(); v0_cosPointPV_.clear();
  v0_jetIdx_.clear(); v0_jetPt_.clear(); v0_jetEta_.clear();
  v0_drHostJet_.clear(); v0_minDrJet20_.clear();

  d1_src_.clear(); d1_key_.clear(); d1_candJetIdx_.clear();
  d1_nHits_.clear(); d1_nPixHits_.clear(); d1_lostInnerHits_.clear(); d1_fromPV_.clear();
  d1_pt_raw_.clear(); d1_pt_trk_.clear(); d1_pt_refit_.clear(); d1_eta_.clear(); d1_phi_.clear(); d1_puppiW_.clear();
  d1_dxy_.clear(); d1_dxyErr_.clear(); d1_dz_.clear(); d1_dzErr_.clear(); d1_normChi2_.clear();
  d1_drPartner_.clear(); d1_drThirdJetChg_.clear(); d1_thirdStatus_.clear();
  d1_isPFCand_.clear(); d1_isSameHostJet_.clear();
  d1_passSameJetRaw1p0_.clear(); d1_passSameJetRaw0p5_.clear();
  d1_inBPixWin24_.clear(); d1_inFPixWin24_.clear();

  d2_src_.clear(); d2_key_.clear(); d2_candJetIdx_.clear();
  d2_nHits_.clear(); d2_nPixHits_.clear(); d2_lostInnerHits_.clear(); d2_fromPV_.clear();
  d2_pt_raw_.clear(); d2_pt_trk_.clear(); d2_pt_refit_.clear(); d2_eta_.clear(); d2_phi_.clear(); d2_puppiW_.clear();
  d2_dxy_.clear(); d2_dxyErr_.clear(); d2_dz_.clear(); d2_dzErr_.clear(); d2_normChi2_.clear();
  d2_drPartner_.clear(); d2_drThirdJetChg_.clear(); d2_thirdStatus_.clear();
  d2_isPFCand_.clear(); d2_isSameHostJet_.clear();
  d2_passSameJetRaw1p0_.clear(); d2_passSameJetRaw0p5_.clear();
  d2_inBPixWin24_.clear(); d2_inFPixWin24_.clear();
}

void DisplacedK0sBJetAnalyzer::analyze(const edm::Event& iEvent, const edm::EventSetup& iSetup) {
  clearCandidateBranches();

  run_ = iEvent.id().run();
  luminosityBlock_ = iEvent.id().luminosityBlock();
  event_ = iEvent.id().event();
  genWeight_ = 1.0f;
  puTrueInt_ = 0.0f;

  const unsigned long long rlKey = (static_cast<unsigned long long>(run_) << 32) | static_cast<unsigned long long>(luminosityBlock_);
  if (seenRunLumis_.insert(rlKey).second) {
    visitedRun_ = run_;
    visitedLumi_ = luminosityBlock_;
    lumiTree_->Fill();
  }

  // Record unfiltered MC event counts, sum(w), and sum(w^2) BEFORE any trigger/offline filter
  if (isMC_) {
    const auto& genInfo = iEvent.get(genInfoToken_);
    const double gw = genInfo.weight();
    genWeight_ = static_cast<float>(gw);
    hGenSumw_->Fill(0.5, 1.0);
    hGenSumw_->Fill(1.5, gw);
    hGenSumw_->Fill(2.5, gw * gw);
    for (const auto& pu : iEvent.get(puToken_)) {
      if (pu.getBunchCrossing() == 0) {
        puTrueInt_ = pu.getTrueNumInteractions();
        break;
      }
    }
  }
  hCutflow_->Fill(1.0, genWeight_);
  hEventAudit_->Fill(0.5, 1.0);  // Bin 1: raw unweighted events visited

  // Audit BOTH HLT and MET TriggerResults products/menus BEFORE early HLT return so 0-accept shards still validate menus!
  edm::Handle<edm::TriggerResults> hltHandle;
  iEvent.getByToken(hltToken_, hltHandle);
  bool hltProductOk = (hltHandle.isValid() && hltHandle->size() > 0);
  unsigned int hltMenuMatches = 0;
  hltMask_ = 0;
  if (!hltProductOk) {
    hEventAudit_->Fill(1.5, 1.0);  // Bin 2: HLT TriggerResults missing/empty
  } else {
    const auto& hltRes = *hltHandle;
    const auto& hltNames = iEvent.triggerNames(hltRes);
    for (unsigned int i = 0; i < hltRes.size(); ++i) {
      const std::string& name = hltNames.triggerName(i);
      for (size_t ip = 0; ip < hltPatterns_.size(); ++ip) {
        if (name.rfind(hltPatterns_[ip], 0) == 0) {
          ++hltMenuMatches;
          if (hltRes.accept(i)) {
            hltMask_ |= (1u << ip);
          }
        }
      }
    }
    if (hltMenuMatches == 0) {
      hEventAudit_->Fill(2.5, 1.0);  // Bin 3: HLT menu contains NONE of the configured path prefixes!
    }
  }

  edm::Handle<edm::TriggerResults> metHandle;
  iEvent.getByToken(metFilterToken_, metHandle);
  metFiltersAllPresent_ = true;
  passMetFilters_ = true;
  if (metHandle.isValid() && metHandle->size() > 0) {
    const auto& metNames = iEvent.triggerNames(*metHandle);
    for (const auto& req : metFilterNames_) {
      const unsigned int idx = metNames.triggerIndex(req);
      if (idx >= metHandle->size()) {
        metFiltersAllPresent_ = false;
        passMetFilters_ = false;
      } else if (!metHandle->accept(idx)) {
        passMetFilters_ = false;
      }
    }
    if (!metFiltersAllPresent_) {
      hEventAudit_->Fill(5.5, 1.0);  // Bin 6: >=1 requested Flag_* absent from TriggerResults
    }
  } else {
    metFiltersAllPresent_ = false;
    passMetFilters_ = false;
    hEventAudit_->Fill(4.5, 1.0);  // Bin 5: MET TriggerResults product missing (wrong process name!)
  }

  if (!hltProductOk || hltMenuMatches == 0 || hltMask_ == 0) return;
  hEventAudit_->Fill(3.5, 1.0);  // Bin 4: HLT passed
  hCutflow_->Fill(2.0, genWeight_);

  if (metFiltersAllPresent_ && !passMetFilters_) {
    hEventAudit_->Fill(6.5, 1.0);  // Bin 7: genuine MET filter veto (post-HLT, all flags present)
  }
  if (!passMetFilters_) return;

  // Primary Vertex
  const auto& vertices = iEvent.get(pvToken_);
  const reco::Vertex* pv = nullptr;
  nPV_ = 0;
  for (const auto& v : vertices) {
    if (!v.isFake() && v.ndof() > 4.0 && std::abs(v.z()) < 24.0 && v.position().Rho() < 2.0) {
      if (!pv) pv = &v;
      ++nPV_;
    }
  }
  if (!pv) return;
  hCutflow_->Fill(3.0, genWeight_);

  // Baseline Z -> mu+mu- selection (sort descending by pT so 26/15 GeV threshold is order-independent!)
  const auto& muons = iEvent.get(muonToken_);
  std::vector<const pat::Muon*> medMuons;
  for (const auto& mu : muons) {
    if (mu.pt() < 15.0 || std::abs(mu.eta()) >= 2.4) continue;
    if (!mu.isMediumMuon()) continue;
    const reco::MuonPFIsolation& pfIso = mu.pfIsolationR04();
    const double iso = (pfIso.sumChargedHadronPt +
                        std::max(0.0, static_cast<double>(pfIso.sumNeutralHadronEt) +
                                      static_cast<double>(pfIso.sumPhotonEt) -
                                      0.5 * static_cast<double>(pfIso.sumPUPt))) / mu.pt();
    if (iso >= 0.15) continue;
    medMuons.push_back(&mu);
  }
  if (medMuons.size() != 2) return;
  std::sort(medMuons.begin(), medMuons.end(),
            [](const pat::Muon* a, const pat::Muon* b) { return a->pt() > b->pt(); });
  if (medMuons[0]->charge() * medMuons[1]->charge() >= 0) return;
  if (medMuons[0]->pt() < 26.0) return;

  const auto zP4 = medMuons[0]->p4() + medMuons[1]->p4();
  diMuMass_ = static_cast<float>(zP4.M());
  if (std::abs(diMuMass_ - 91.1876f) >= 15.0f) return;

  passTightZWindow10_ = (std::abs(diMuMass_ - 91.1876f) < 10.0f);
  bothMuonsTight_ = medMuons[0]->isTightMuon(*pv) && medMuons[1]->isTightMuon(*pv);
  diMuPt_ = static_cast<float>(zP4.Pt());
  mu1Pt_ = static_cast<float>(medMuons[0]->pt());
  mu1Eta_ = static_cast<float>(medMuons[0]->eta());
  mu2Pt_ = static_cast<float>(medMuons[1]->pt());
  mu2Eta_ = static_cast<float>(medMuons[1]->eta());
  if (passTightZWindow10_ && bothMuonsTight_) {
    hEventAudit_->Fill(7.5, 1.0);  // Bin 8: Tight Z->mumu passed
  }
  hCutflow_->Fill(4.0, genWeight_);

  // Retrieve PF and lostTracks handles upfront and enforce handle validity before dereferencing
  edm::Handle<std::vector<pat::PackedCandidate>> pfHandle;
  iEvent.getByToken(pfCandToken_, pfHandle);
  edm::Handle<std::vector<pat::PackedCandidate>> lostHandle;
  iEvent.getByToken(lostTrackToken_, lostHandle);
  if (!pfHandle.isValid() || !lostHandle.isValid()) {
    throw cms::Exception("MissingTrackCollection")
        << "Required packedPFCandidates or lostTracks collection missing in event " << event_;
  }
  const auto& pfCands = *pfHandle;
  const auto& lostTracks = *lostHandle;

  // AK4 PFPuppi jets: build jet20 list (out-of-jet check) and selJets (30-300 GeV, |eta|<2.0)
  // Audit every jet.daughterPtr(idau) against pfHandle.id() and map charged PF key -> nearest host selJet!
  const auto& jets = iEvent.get(jetToken_);
  std::vector<const pat::Jet*> jets20;
  std::vector<const pat::Jet*> selJets;
  std::unordered_map<int, std::pair<int, float>> pfKeyToSelJetAndDr;
  std::vector<std::vector<std::pair<const pat::PackedCandidate*, int>>> selJetChg1GeV;

  btagUParTAvailable_ = true;
  btagDeepJetAvailable_ = true;
  bool seenJetForBtag = false;
  bool upartMissingAny = false;
  bool upartInvalidAny = false;
  bool anyUParTBtag = false;
  bool anyDeepJetBtag = false;

  for (const auto& jet : jets) {
    if (jet.pt() <= 20.0 || std::abs(jet.eta()) >= 2.5) continue;
    if (reco::deltaR(jet.p4(), medMuons[0]->p4()) <= 0.4 ||
        reco::deltaR(jet.p4(), medMuons[1]->p4()) <= 0.4) {
      continue;
    }
    // Run 3 AK4PFPuppi TightLepVeto ID
    if (jet.neutralHadronEnergyFraction() >= 0.99 || jet.neutralEmEnergyFraction() >= 0.90 ||
        jet.numberOfDaughters() <= 1 || jet.muonEnergyFraction() >= 0.80 ||
        jet.chargedHadronEnergyFraction() <= 0.01 || jet.chargedMultiplicity() <= 0 ||
        jet.chargedEmEnergyFraction() >= 0.80) {
      continue;
    }
    jets20.push_back(&jet);

    if (jet.pt() > 30.0 && std::abs(jet.eta()) < 2.4) {
      seenJetForBtag = true;
      const auto& discPairs = jet.getPairDiscri();
      const BDiscLookup upRes = lookupJetBDiscriminatorReverse(discPairs, upartBTagName_);
      if (upRes.match_count > 1) {
        hEventAudit_->Fill(12.5, 1.0);  // Bin 13: duplicate UParT BvsAll label on jet (reverse-scan last value used)
      }
      if (!upRes.found) {
        upartMissingAny = true;
        btagUParTAvailable_ = false;
      } else {
        const bool isDocSentinel = (upRes.value == -1.0 || upRes.value == -10.0 ||
                                    upRes.value == -999.0 || upRes.value == -1000.0);
        if (!std::isfinite(upRes.value) || upRes.value > 1.0 || (upRes.value < 0.0 && !isDocSentinel)) {
          upartInvalidAny = true;
          btagUParTAvailable_ = false;
        } else if (isDocSentinel) {
          btagUParTAvailable_ = false;  // Documented BTV no-track jet sentinel (veto unavailable on event, not corrupt)
        } else if (upRes.value > upartVetoWP_) {
          anyUParTBtag = true;
        }
      }

      const BDiscLookup djb = lookupJetBDiscriminatorReverse(discPairs, "pfDeepFlavourJetTags:probb");
      const BDiscLookup djbb = lookupJetBDiscriminatorReverse(discPairs, "pfDeepFlavourJetTags:probbb");
      const BDiscLookup djlep = lookupJetBDiscriminatorReverse(discPairs, "pfDeepFlavourJetTags:problepb");
      const double djSum = djb.value + djbb.value + djlep.value;
      if (!djb.found || !djbb.found || !djlep.found || !std::isfinite(djSum) ||
          djb.value < 0.0 || djbb.value < 0.0 || djlep.value < 0.0 || djSum > 1.0001) {
        btagDeepJetAvailable_ = false;
      } else if (djSum > deepJetLooseWP_) {
        anyDeepJetBtag = true;
      }
    }

    if (jet.pt() > 30.0 && jet.pt() < 300.0 && std::abs(jet.eta()) < 2.0) {
      const int jIdx = static_cast<int>(selJets.size());
      selJets.push_back(&jet);
      std::vector<std::pair<const pat::PackedCandidate*, int>> chgList;
      for (unsigned int idau = 0; idau < jet.numberOfDaughters(); ++idau) {
        hPFIdentityAudit_->Fill(0.5, 1.0);  // Bin 1: total selJet daughterPtr links
        const reco::CandidatePtr dPtr = jet.daughterPtr(idau);
        if (dPtr.isNonnull() && dPtr.isAvailable() && dPtr.id() == pfHandle.id() && dPtr.key() < pfCands.size()) {
          hPFIdentityAudit_->Fill(1.5, 1.0);  // Bin 2: resolved to packedPFCandidates
          const int pfKey = static_cast<int>(dPtr.key());
          const pat::PackedCandidate& pfDau = pfCands[pfKey];
          if (pfDau.charge() != 0) {
            const float drJ = static_cast<float>(reco::deltaR(pfDau.p4(), jet.p4()));
            auto itPrev = pfKeyToSelJetAndDr.find(pfKey);
            if (itPrev == pfKeyToSelJetAndDr.end()) {
              pfKeyToSelJetAndDr[pfKey] = {jIdx, drJ};
            } else if (itPrev->second.first != jIdx) {
              hPFIdentityAudit_->Fill(5.5, 1.0);  // Bin 6: distinct multi-host charged PF-key collision
              if (drJ < itPrev->second.second) {
                itPrev->second = {jIdx, drJ};
              }
            }
            if (pfDau.pt() > 1.0) {
              chgList.emplace_back(&pfDau, pfKey);
            }
          }
        } else if (dPtr.isNonnull() && dPtr.isAvailable() && dPtr.id() == lostHandle.id() && dPtr.key() < lostTracks.size()) {
          hPFIdentityAudit_->Fill(2.5, 1.0);  // Bin 3: resolved to lostTracks
        } else {
          hPFIdentityAudit_->Fill(3.5, 1.0);  // Bin 4: unresolved / unexpected ProductID
        }
      }
      selJetChg1GeV.push_back(std::move(chgList));
    }
  }
  nSelJets30_ = static_cast<int>(selJets.size());
  if (!seenJetForBtag) {
    passUParTBVeto_ = true;
    passDeepJetBVeto_ = true;
  } else {
    hEventAudit_->Fill(8.5, 1.0);  // Bin 9: >=1 eligible >30 GeV jet evaluated for b-veto
    if (upartMissingAny) {
      hEventAudit_->Fill(9.5, 1.0);  // Bin 10: UParT BvsAll label absent from slimmedJetsPuppi
    } else if (upartInvalidAny) {
      hEventAudit_->Fill(10.5, 1.0);  // Bin 11: UParT BvsAll score nonfinite or outside [0, 1]
    } else if (anyUParTBtag) {
      hEventAudit_->Fill(11.5, 1.0);  // Bin 12: genuine UParT BvsAll b-jet veto
    }
    passUParTBVeto_ = btagUParTAvailable_ && (!anyUParTBtag);
    passDeepJetBVeto_ = btagDeepJetAvailable_ && (!anyDeepJetBtag);
  }

  // Magnetic field & TransientTrackBuilder setup (supports both ES and UniformMagneticField(3.8 T) smoke mode)
  std::unique_ptr<MagneticField> fallbackBField;
  const MagneticField* magField = nullptr;
  const TransientTrackBuilder* ttBuilder = nullptr;
  if (useESMagneticField_) {
    magField = &iSetup.getData(magFieldToken_);
    ttBuilder = &iSetup.getData(ttBuilderToken_);
  } else {
    fallbackBField = std::make_unique<UniformMagneticField>(3.8f);
    magField = fallbackBField.get();
  }
  const double bzTesla = magField->inTesla(GlobalPoint(0.f, 0.f, 0.f)).z();

  auto buildTT = [&](const reco::Track& tk) -> reco::TransientTrack {
    return ttBuilder ? ttBuilder->build(tk) : reco::TransientTrack(tk, magField);
  };

  // Build unbiased loose track pool (packedPFCandidates [src=0] U lostTracks [src=1])
  struct PoolTrack {
    const pat::PackedCandidate* cand = nullptr;
    reco::Track rawTrk;   // Original pseudoTrack with intact HitPattern & qualityMask for output
    reco::Track fitTrk;   // Covariance-regularized copy used strictly for vertex-fitting TransientTrack
    int src = 0;          // 0 = packedPFCandidates, 1 = lostTracks
    int key = -1;         // Index inside source collection
    int candJetIdx = -1;  // Exact selJets index via EDM daughterPtr (ProductID, key), else -1
    displaced_trk::Helix2D helix;
  };

  std::vector<PoolTrack> pool;
  pool.reserve(256);

  auto collectPool = [&](const std::vector<pat::PackedCandidate>& coll, int srcCode, size_t nPFExisting) {
    for (size_t idx = 0; idx < coll.size(); ++idx) {
      const auto& c = coll[idx];
      if (c.charge() == 0 || !c.hasTrackDetails()) continue;
      if (c.pt() <= 0.50 || std::abs(c.eta()) >= 2.40) continue;
      if (reco::deltaR(c.p4(), medMuons[0]->p4()) < 0.01 ||
          reco::deltaR(c.p4(), medMuons[1]->p4()) < 0.01) {
        continue;
      }
      const reco::Track& origTrk = c.pseudoTrack();
      if (!origTrk.quality(reco::TrackBase::loose)) continue;
      if (origTrk.normalizedChi2() >= 5.0) continue;
      if (origTrk.numberOfValidHits() < 6) continue;

      // Deduplicate any lostTrack entry that clones an already-collected packedPFCandidate track
      if (srcCode == 0) {
        hVtxPairAudit_->Fill(0.5, 1.0);  // Bin 1: accepted PF track in pool
      } else {
        hVtxPairAudit_->Fill(1.5, 1.0);  // Bin 2: accepted lostTrack before PF-clone removal
        bool isDup = false;
        for (size_t ipf = 0; ipf < nPFExisting; ++ipf) {
          if (pool[ipf].cand->charge() == c.charge() &&
              reco::deltaR(pool[ipf].rawTrk.eta(), pool[ipf].rawTrk.phi(), origTrk.eta(), origTrk.phi()) < 1e-4 &&
              std::abs(pool[ipf].rawTrk.pt() - origTrk.pt()) / std::max(1e-3, origTrk.pt()) < 1e-3) {
            isDup = true;
            break;
          }
        }
        if (isDup) {
          hVtxPairAudit_->Fill(2.5, 1.0);  // Bin 3: lostTrack removed as PF clone
          continue;
        }
      }

      PoolTrack pt;
      pt.cand = &c;
      pt.rawTrk = origTrk;
      auto covFix = fixTrackCovariance(origTrk);
      if (!covFix.valid) {
        hVtxPairAudit_->Fill((srcCode == 0) ? 10.5 : 11.5, 1.0);  // Bins 11-12: irreparable PF / lostTrack skipped
        continue;
      }
      pt.fitTrk = std::move(covFix.track);
      if (covFix.repaired) hVtxPairAudit_->Fill(3.5, 1.0);  // Bin 4: track covariance matrix repaired & verified SPD
      pt.src = srcCode;
      pt.key = static_cast<int>(idx);
      if (srcCode == 0) {
        auto it = pfKeyToSelJetAndDr.find(pt.key);
        if (it != pfKeyToSelJetAndDr.end()) pt.candJetIdx = it->second.first;
      }
      pt.helix = {pt.rawTrk.vx(), pt.rawTrk.vy(), pt.rawTrk.vz(), pt.rawTrk.px(), pt.rawTrk.py(), pt.rawTrk.pz(), c.charge()};
      pool.push_back(std::move(pt));
    }
  };

  collectPool(pfCands, 0, 0);
  const size_t nPFInPool = pool.size();
  collectPool(lostTracks, 1, nPFInPool);

  KalmanVertexFitter kvFitter(true);
  const GlobalPoint pvGP(pv->position().x(), pv->position().y(), pv->position().z());
  constexpr double kMpi = 0.13957039;
  constexpr double kMp = 0.93827208;
  constexpr double kMe = 0.00051099895;
  constexpr double kMKs = 0.497611;
  constexpr double kMLam = 1.115683;

  for (size_t i = 0; i < pool.size(); ++i) {
    for (size_t j = i + 1; j < pool.size(); ++j) {
      if (pool[i].cand->charge() * pool[j].cand->charge() >= 0) continue;

      const auto& tPos = (pool[i].cand->charge() > 0) ? pool[i] : pool[j];
      const auto& tNeg = (pool[i].cand->charge() > 0) ? pool[j] : pool[i];

      const auto fast = displaced_trk::evaluateFastCirclePair(
          tPos.helix, tNeg.helix, bzTesla, 0.25, 2.5, 62.0);
      const bool passFast = fast.passed &&
                            ((fast.mass_pipi_gev > 0.38 && fast.mass_pipi_gev < 0.66) ||
                             (fast.mass_ppi_gev > 1.06 && fast.mass_ppi_gev < 1.19) ||
                             (fast.mass_pip_gev > 1.06 && fast.mass_pip_gev < 1.19));
      if (enableFastCirclePreFilter_ && !passFast) continue;

      hVtxPairAudit_->Fill(12.5, 1.0);  // Bin 13: opposite-sign pairs entering TransientTrack + DCA evaluation
      reco::TransientTrack ttPos;
      reco::TransientTrack ttNeg;
      double dca = -1.0;
      GlobalPoint cxpt;
      try {
        ttPos = buildTT(tPos.fitTrk);
        ttNeg = buildTT(tNeg.fitTrk);
        TwoTrackMinimumDistance ttmd;
        if (!ttmd.calculate(ttPos.initialFreeState(), ttNeg.initialFreeState())) continue;
        dca = ttmd.distance();
        cxpt = ttmd.crossingPoint();
      } catch (...) {
        continue;
      }
      if (!std::isfinite(dca) || !std::isfinite(cxpt.x()) || !std::isfinite(cxpt.y()) || !std::isfinite(cxpt.z())) {
        continue;
      }
      if (dca < 0.0 || dca > 0.20 || cxpt.perp() > 60.0 || std::abs(cxpt.z()) > 150.0) continue;

      const int nLostLegs = tPos.src + tNeg.src;  // 0 = PF-PF, 1 = PF-lost, 2 = lost-lost
      hVtxPairAudit_->Fill(4.5 + 2.0 * nLostLegs, 1.0);  // Bins 5, 7, 9: post-DCA pairs attempted by source

      TransientVertex tv;
      try {
        std::vector<reco::TransientTrack> pairTT = {ttPos, ttNeg};
        tv = kvFitter.vertex(pairTT);
      } catch (...) {
        hVtxPairAudit_->Fill(13.5, 1.0);  // Bin 14: KalmanVertexFitter threw or returned invalid vertex
        continue;
      }
      if (!tv.isValid() || !tv.hasRefittedTracks()) {
        hVtxPairAudit_->Fill(13.5, 1.0);
        continue;
      }
      const double ndofVtx = static_cast<double>(tv.degreesOfFreedom());
      const double chi2ndof = static_cast<double>(tv.normalisedChiSquared());
      if (!std::isfinite(ndofVtx) || ndofVtx <= 0.0 || !std::isfinite(chi2ndof) || chi2ndof < 0.0 || chi2ndof >= 7.0) continue;

      const auto& refVec = tv.refittedTracks();
      if (refVec.size() != 2) continue;
      const reco::TransientTrack& refPos = (refVec[0].charge() > 0) ? refVec[0] : refVec[1];
      const reco::TransientTrack& refNeg = (refVec[0].charge() > 0) ? refVec[1] : refVec[0];
      if (refPos.charge() <= 0 || refNeg.charge() >= 0) continue;
      const GlobalPoint svGP(tv.position().x(), tv.position().y(), tv.position().z());
      if (!std::isfinite(svGP.x()) || !std::isfinite(svGP.y()) || !std::isfinite(svGP.z())) continue;

      TrajectoryStateClosestToPoint tscpPos = refPos.trajectoryStateClosestToPoint(svGP);
      TrajectoryStateClosestToPoint tscpNeg = refNeg.trajectoryStateClosestToPoint(svGP);
      if (!tscpPos.isValid() || !tscpNeg.isValid()) continue;

      // Evaluate refitted daughter momenta AT the displaced vertex svGP and verify finiteness
      const GlobalVector pPos = tscpPos.momentum();
      const GlobalVector pNeg = tscpNeg.momentum();
      if (!std::isfinite(pPos.x()) || !std::isfinite(pPos.y()) || !std::isfinite(pPos.z()) ||
          !std::isfinite(pNeg.x()) || !std::isfinite(pNeg.y()) || !std::isfinite(pNeg.z()) ||
          pPos.perp() <= 0.0 || pNeg.perp() <= 0.0) {
        continue;
      }
      const GlobalVector pTot = pPos + pNeg;
      if (pTot.perp() <= 0.0) continue;

      const double m_ee = displaced_trk::invariantMass2Body(
          pPos.x(), pPos.y(), pPos.z(), kMe, pNeg.x(), pNeg.y(), pNeg.z(), kMe);
      const double dcot = std::abs(pPos.z() / pPos.perp() - pNeg.z() / pNeg.perp());
      if (m_ee < 0.050 && dcot < 0.05) continue;

      const double m_pipi = displaced_trk::invariantMass2Body(
          pPos.x(), pPos.y(), pPos.z(), kMpi, pNeg.x(), pNeg.y(), pNeg.z(), kMpi);
      const double m_ppi = displaced_trk::invariantMass2Body(
          pPos.x(), pPos.y(), pPos.z(), kMp, pNeg.x(), pNeg.y(), pNeg.z(), kMpi);
      const double m_pip = displaced_trk::invariantMass2Body(
          pPos.x(), pPos.y(), pPos.z(), kMpi, pNeg.x(), pNeg.y(), pNeg.z(), kMp);

      const double dKs = std::abs(m_pipi - kMKs);
      const double dLam = std::abs(m_ppi - kMLam);
      const double dLamBar = std::abs(m_pip - kMLam);
      if (dKs > 0.070 && dLam > 0.050 && dLamBar > 0.050) continue;

      int v0Type = 0;
      double v0Mass = 0.0;
      if (dKs < 0.070 && dKs <= dLam && dKs <= dLamBar) {
        v0Type = 1;
        v0Mass = m_pipi;
      } else if (dLam < 0.050 && dLam < dKs && dLam <= dLamBar) {
        v0Type = 2;
        v0Mass = m_ppi;
      } else if (dLamBar < 0.050) {
        v0Type = 3;
        v0Mass = m_pip;
      }
      if (v0Type == 0) continue;

      reco::Vertex recoSv = tv;
      ROOT::Math::SVector<double, 3> rvecPV(svGP.x() - pvGP.x(), svGP.y() - pvGP.y(), 0.0);
      const double r2d_pv = ROOT::Math::Mag(rvecPV);
      if (r2d_pv < 0.02 || r2d_pv > 40.0) continue;
      ROOT::Math::SMatrix<double, 3, 3, ROOT::Math::MatRepSym<double, 3>> covPVSV =
          pv->covariance() + recoSv.covariance();
      const double r2d_var = ROOT::Math::Similarity(covPVSV, rvecPV) / (r2d_pv * r2d_pv);
      const double r2d_err = (std::isfinite(r2d_var) && r2d_var > 0.0) ? std::sqrt(r2d_var) : -1.0;
      const double r2d_det = std::hypot(svGP.x(), svGP.y());

      const double cosPV = (rvecPV(0) * pTot.x() + rvecPV(1) * pTot.y()) /
                           std::max(1e-9, r2d_pv * static_cast<double>(pTot.perp()));
      if (cosPV < 0.990) continue;

      if (v0Type == 1 && dKs < 0.018 && chi2ndof < 5.0 && cosPV > 0.998) {
        hFastFilterAudit_->Fill(0.5, 1.0);
        if (passFast) hFastFilterAudit_->Fill(1.5, 1.0);
      }
      hVtxPairAudit_->Fill(5.5 + 2.0 * nLostLegs, 1.0);  // Bins 6, 8, 10: accepted valid V0s by source

      // Geometric host-jet assignment to the V0 (completely independent of daughter PF membership!)
      int hostJetIdx = -1;
      float hostJetPt = 0.f, hostJetEta = 0.f, drHostJet = 99.f;
      for (size_t ij = 0; ij < selJets.size(); ++ij) {
        const float dr = static_cast<float>(reco::deltaR(pTot.eta(), pTot.phi(), selJets[ij]->eta(), selJets[ij]->phi()));
        if (dr < drHostJet) {
          drHostJet = dr;
          if (dr < 0.4f) {
            hostJetIdx = static_cast<int>(ij);
            hostJetPt = static_cast<float>(selJets[ij]->pt());
            hostJetEta = static_cast<float>(selJets[ij]->eta());
          }
        }
      }
      float minDrJet20 = 99.f;
      for (const auto* j20 : jets20) {
        const float dr = static_cast<float>(reco::deltaR(pTot.eta(), pTot.phi(), j20->eta(), j20->phi()));
        if (dr < minDrJet20) minDrJet20 = dr;
      }

      // Partner pion separation and third-track distance in the SAME host jet (excluding self & partner!)
      const float drPartner = static_cast<float>(reco::deltaR(tPos.cand->p4(), tNeg.cand->p4()));
      auto isLostTrackCloneOfLeg = [&](const pat::PackedCandidate* jc, const PoolTrack& leg) -> bool {
        if (leg.src != 1 || jc->charge() != leg.cand->charge()) return false;
        const bool match = reco::deltaR(jc->p4(), leg.cand->p4()) < 5e-4 &&
                           std::abs(jc->pt() - leg.cand->pt()) / std::max(1e-3, leg.cand->pt()) < 0.02;
        if (match) hPFIdentityAudit_->Fill(4.5, 1.0);  // Bin 5: ambiguous lostTrack near-match audited
        return match;
      };
      auto computeThirdJetDr = [&](const PoolTrack& selfTrk) -> std::pair<float, int> {
        if (hostJetIdx < 0) return {-1.f, 0};
        float dmin = 99.f;
        bool found = false;
        for (const auto& [jc, jcKey] : selJetChg1GeV[hostJetIdx]) {
          // Use exact EDM integer key identity for PF daughters (never discard distinct close PF keys!)
          if ((tPos.src == 0 && jcKey == tPos.key) || (tNeg.src == 0 && jcKey == tNeg.key)) continue;
          if (isLostTrackCloneOfLeg(jc, tPos) || isLostTrackCloneOfLeg(jc, tNeg)) continue;
          const float dr = static_cast<float>(reco::deltaR(selfTrk.cand->p4(), jc->p4()));
          if (dr < dmin) {
            dmin = dr;
            found = true;
          }
        }
        return found ? std::make_pair(dmin, 1) : std::make_pair(-1.f, 0);
      };

      const auto [dr3Pos, st3Pos] = computeThirdJetDr(tPos);
      const auto [dr3Neg, st3Neg] = computeThirdJetDr(tNeg);

      v0_type_.push_back(v0Type);
      v0_passFastCircle_.push_back(passFast);
      v0_competesLambda_.push_back(dLam < 0.050 || dLamBar < 0.050);
      v0_mass_.push_back(static_cast<float>(v0Mass));
      v0_m_pipi_.push_back(static_cast<float>(m_pipi));
      v0_m_ppi_.push_back(static_cast<float>(m_ppi));
      v0_m_pip_.push_back(static_cast<float>(m_pip));
      v0_m_ee_.push_back(static_cast<float>(m_ee));
      v0_dcot_.push_back(static_cast<float>(dcot));
      v0_pt_.push_back(static_cast<float>(pTot.perp()));
      v0_eta_.push_back(static_cast<float>(pTot.eta()));
      v0_phi_.push_back(static_cast<float>(pTot.phi()));
      v0_r2d_pv_.push_back(static_cast<float>(r2d_pv));
      v0_r2d_pv_err_.push_back(static_cast<float>(r2d_err));
      v0_r2d_det_.push_back(static_cast<float>(r2d_det));
      v0_chi2ndof_.push_back(static_cast<float>(chi2ndof));
      v0_dca_.push_back(static_cast<float>(dca));
      v0_cosPointPV_.push_back(static_cast<float>(cosPV));
      v0_jetIdx_.push_back(hostJetIdx);
      v0_jetPt_.push_back(hostJetPt);
      v0_jetEta_.push_back(hostJetEta);
      v0_drHostJet_.push_back(drHostJet);
      v0_minDrJet20_.push_back(minDrJet20);

      auto pushDaughter = [&](const PoolTrack& pt, const GlobalVector& pRef, float dr3, int st3, bool isFirst) {
        const float ptRaw = static_cast<float>(pt.cand->pt());
        const double eta = pt.cand->eta();
        const double phi = pt.cand->phi();
        const bool isPF = (pt.src == 0);
        const bool sameJet = isPF && (hostJetIdx >= 0) && (pt.candJetIdx == hostJetIdx);
        const bool passRaw1 = sameJet && (ptRaw > 1.00f) && (std::abs(eta) < 2.40);
        const bool passRaw05 = sameJet && (ptRaw > 0.50f) && (std::abs(eta) < 2.40);

        if (isFirst) {
          d1_src_.push_back(pt.src);
          d1_key_.push_back(pt.key);
          d1_candJetIdx_.push_back(pt.candJetIdx);
          d1_nHits_.push_back(pt.rawTrk.numberOfValidHits());
          d1_nPixHits_.push_back(pt.cand->numberOfPixelHits());
          d1_lostInnerHits_.push_back(static_cast<int>(pt.cand->lostInnerHits()));
          d1_fromPV_.push_back(pt.cand->fromPV());
          d1_pt_raw_.push_back(ptRaw);
          d1_pt_trk_.push_back(static_cast<float>(pt.rawTrk.pt()));
          d1_pt_refit_.push_back(static_cast<float>(pRef.perp()));
          d1_eta_.push_back(static_cast<float>(eta));
          d1_phi_.push_back(static_cast<float>(phi));
          d1_puppiW_.push_back(static_cast<float>(pt.cand->puppiWeight()));
          d1_dxy_.push_back(static_cast<float>(pt.cand->dxy(pv->position())));
          d1_dxyErr_.push_back(static_cast<float>(pt.cand->dxyError()));
          d1_dz_.push_back(static_cast<float>(pt.cand->dz(pv->position())));
          d1_dzErr_.push_back(static_cast<float>(pt.cand->dzError()));
          d1_normChi2_.push_back(static_cast<float>(pt.rawTrk.normalizedChi2()));
          d1_drPartner_.push_back(drPartner);
          d1_drThirdJetChg_.push_back(dr3);
          d1_thirdStatus_.push_back(st3);
          d1_isPFCand_.push_back(isPF);
          d1_isSameHostJet_.push_back(sameJet);
          d1_passSameJetRaw1p0_.push_back(passRaw1);
          d1_passSameJetRaw0p5_.push_back(passRaw05);
          d1_inBPixWin24_.push_back(inBPixWindow2024(eta, phi));
          d1_inFPixWin24_.push_back(inFPixWindow2024(eta, phi));
        } else {
          d2_src_.push_back(pt.src);
          d2_key_.push_back(pt.key);
          d2_candJetIdx_.push_back(pt.candJetIdx);
          d2_nHits_.push_back(pt.rawTrk.numberOfValidHits());
          d2_nPixHits_.push_back(pt.cand->numberOfPixelHits());
          d2_lostInnerHits_.push_back(static_cast<int>(pt.cand->lostInnerHits()));
          d2_fromPV_.push_back(pt.cand->fromPV());
          d2_pt_raw_.push_back(ptRaw);
          d2_pt_trk_.push_back(static_cast<float>(pt.rawTrk.pt()));
          d2_pt_refit_.push_back(static_cast<float>(pRef.perp()));
          d2_eta_.push_back(static_cast<float>(eta));
          d2_phi_.push_back(static_cast<float>(phi));
          d2_puppiW_.push_back(static_cast<float>(pt.cand->puppiWeight()));
          d2_dxy_.push_back(static_cast<float>(pt.cand->dxy(pv->position())));
          d2_dxyErr_.push_back(static_cast<float>(pt.cand->dxyError()));
          d2_dz_.push_back(static_cast<float>(pt.cand->dz(pv->position())));
          d2_dzErr_.push_back(static_cast<float>(pt.cand->dzError()));
          d2_normChi2_.push_back(static_cast<float>(pt.rawTrk.normalizedChi2()));
          d2_drPartner_.push_back(drPartner);
          d2_drThirdJetChg_.push_back(dr3);
          d2_thirdStatus_.push_back(st3);
          d2_isPFCand_.push_back(isPF);
          d2_isSameHostJet_.push_back(sameJet);
          d2_passSameJetRaw1p0_.push_back(passRaw1);
          d2_passSameJetRaw0p5_.push_back(passRaw05);
          d2_inBPixWin24_.push_back(inBPixWindow2024(eta, phi));
          d2_inFPixWin24_.push_back(inFPixWindow2024(eta, phi));
        }
      };

      pushDaughter(tPos, pPos, dr3Pos, st3Pos, true);
      pushDaughter(tNeg, pNeg, dr3Neg, st3Neg, false);
    }
  }

  if (saveZeroCandidateZEvents_ || !v0_type_.empty()) {
    eventTree_->Fill();
  }
}

void DisplacedK0sBJetAnalyzer::fillDescriptions(edm::ConfigurationDescriptions& descriptions) {
  edm::ParameterSetDescription desc;
  desc.add<bool>("isMC", false);
  desc.add<bool>("useESMagneticField", true);
  desc.add<bool>("enableFastCirclePreFilter", false);
  desc.add<bool>("saveZeroCandidateZEvents", true);
  desc.add<std::vector<std::string>>("hltPatterns", {"HLT_Mu17_TrkIsoVVL_Mu8_TrkIsoVVL_DZ_Mass3p8_v", "HLT_IsoMu24_v"});
  desc.add<std::vector<std::string>>("metFilters", {
      "Flag_goodVertices", "Flag_globalSuperTightHalo2016Filter",
      "Flag_EcalDeadCellTriggerPrimitiveFilter", "Flag_BadPFMuonFilter",
      "Flag_BadPFMuonDzFilter", "Flag_hfNoisyHitsFilter", "Flag_eeBadScFilter"});
  desc.add<std::string>("upartBTagName", "pfUnifiedParticleTransformerAK4DiscriminatorsJetTags:BvsAll");
  desc.add<double>("upartVetoWP", 0.1272);
  desc.add<double>("deepJetLooseWP", 0.0494);
  desc.add<edm::InputTag>("hltResults", edm::InputTag("TriggerResults", "", "HLT"));
  desc.add<edm::InputTag>("metFilterResults", edm::InputTag("TriggerResults", "", "PAT"));
  desc.add<edm::InputTag>("beamSpot", edm::InputTag("offlineBeamSpot"));
  desc.add<edm::InputTag>("vertices", edm::InputTag("offlineSlimmedPrimaryVertices"));
  desc.add<edm::InputTag>("muons", edm::InputTag("slimmedMuons"));
  desc.add<edm::InputTag>("jets", edm::InputTag("slimmedJetsPuppi"));
  desc.add<edm::InputTag>("pfCandidates", edm::InputTag("packedPFCandidates"));
  desc.add<edm::InputTag>("lostTracks", edm::InputTag("lostTracks"));
  desc.add<edm::InputTag>("genInfo", edm::InputTag("generator"));
  desc.add<edm::InputTag>("pileupInfo", edm::InputTag("slimmedAddPileupInfo"));
  descriptions.add("displacedK0sBJetAnalyzer", desc);
}

DEFINE_FWK_MODULE(DisplacedK0sBJetAnalyzer);
```

### `cmssw_ntuplizer/python/run2024_ntuplizer_cfg.py`
```python
"""Bounded Pilot cmsRun Configuration for CMSSW_15_0_6 (Run2024D Muon0/1 & inclusive DY Summer24, v6).

Fixes from independent v4/v5 audits:
  1. Uses public `outFile` option and parses legacy `outputFile=` directly from `sys.argv` (zero reliance
     on private `VarParsing._singletons`, and preserves literal `outputFile=output.root` if requested).
  2. Rejects empty `metProcess` and nonpositive `maxEvents` unless `allowUnboundedEvents=True`.
  3. Uses `eras.Run3_2024` for both 2024 collision data and 2024 Summer24 simulation, defaults `metProcess`
     to `PAT`, pins `150X` GlobalTags, and supports `crabMode=True` for CRAB3 PSet validation.
"""

import sys
import FWCore.ParameterSet.Config as cms
from Configuration.StandardSequences.Eras import eras
from FWCore.ParameterSet.VarParsing import VarParsing

options = VarParsing("analysis")
options.maxEvents = 10000
options.register("isMC", False, VarParsing.multiplicity.singleton, VarParsing.varType.bool, "Run on MINIAODSIM")
options.register("useESMagneticField", True, VarParsing.multiplicity.singleton, VarParsing.varType.bool, "Use ES MagField + TTBuilder")
options.register("enableFastCirclePreFilter", False, VarParsing.multiplicity.singleton, VarParsing.varType.bool, "Apply FastCircle pre-cut (keep False during audit)")
options.register("metProcess", "PAT", VarParsing.multiplicity.singleton, VarParsing.varType.string, "TriggerResults process for MET filters (PAT for 2024CDEReprocessing/MC, RECO for PromptReco)")
options.register("lumiJson", "", VarParsing.multiplicity.singleton, VarParsing.varType.string, "Certified Golden JSON lumisection mask for data")
options.register("outFile", "", VarParsing.multiplicity.singleton, VarParsing.varType.string, "Exact untagged output ROOT filename")
options.register("crabMode", False, VarParsing.multiplicity.singleton, VarParsing.varType.bool, "Allow empty inputFiles during CRAB3 PSet validation")
options.register("allowUnboundedEvents", False, VarParsing.multiplicity.singleton, VarParsing.varType.bool, "Allow maxEvents <= 0 only when explicitly requested")
options.register("globalTag", "", VarParsing.multiplicity.singleton, VarParsing.varType.string, "Optional pinned GlobalTag override")
options.parseArguments()

if (not options.inputFiles) and (not options.crabMode):
    raise RuntimeError(
        "Explicit inputFiles=<LFN_or_file_URI> is required for direct cmsRun execution. "
        "Verify the target Run2024D MINIAOD / Summer24 MiniAODv6 LFN via dasgoclient and edmProvDump first."
    )
if not str(options.metProcess).strip():
    raise ValueError("metProcess must be a non-empty process name (e.g. PAT or RECO).")
if int(options.maxEvents) <= 0 and (not options.allowUnboundedEvents):
    raise ValueError("Bounded pilot requires maxEvents > 0 (pass allowUnboundedEvents=True only for full runs).")

# Both Run2024D data and Summer24 MC belong to the 2024 Run 3 era
process = cms.Process("DISPTRKPILOT24", eras.Run3_2024)

process.load("FWCore.MessageService.MessageLogger_cfi")
process.MessageLogger.cerr.FwkReport.reportEvery = 1000

process.load("Configuration.StandardSequences.FrontierConditions_GlobalTag_cff")
from Configuration.AlCa.GlobalTag import GlobalTag

# Pinned 15_0_6 campaign defaults (150X_mcRun3_2024_realistic_v2 / 150X_dataRun3_v4; override via globalTag=...)
default_gt = "150X_mcRun3_2024_realistic_v2" if options.isMC else "150X_dataRun3_v4"
process.GlobalTag = GlobalTag(process.GlobalTag, options.globalTag or default_gt, "")

if options.useESMagneticField:
    process.load("Configuration.Geometry.GeometryRecoDB_cff")
    process.load("Configuration.StandardSequences.MagneticField_cff")
    process.load("TrackingTools.TransientTrack.TransientTrackBuilder_cfi")

process.maxEvents = cms.untracked.PSet(input=cms.untracked.int32(options.maxEvents))
process.options = cms.untracked.PSet(wantSummary=cms.untracked.bool(False))

process.source = cms.Source(
    "PoolSource",
    fileNames=cms.untracked.vstring(options.inputFiles),
)
if (not options.isMC) and options.lumiJson:
    import FWCore.PythonUtilities.LumiList as LumiList

    process.source.lumisToProcess = LumiList.LumiList(filename=options.lumiJson).getVLuminosityBlockRange()

# Resolve untagged output filename using public CLI arguments (never invoke VarParsing's `_numEvent%d` tagger!)
cli_legacy_out = ""
for raw_arg in sys.argv[1:]:
    if raw_arg.startswith("outputFile="):
        cli_legacy_out = raw_arg.split("=", 1)[1].strip()

if options.outFile:
    resolved_out = options.outFile
elif cli_legacy_out:
    resolved_out = cli_legacy_out
else:
    resolved_out = "pilot_mc.root" if options.isMC else "pilot_data.root"

process.TFileService = cms.Service(
    "TFileService",
    fileName=cms.string(resolved_out),
    closeFileFast=cms.untracked.bool(True),
)

process.ntuplizer = cms.EDAnalyzer(
    "DisplacedK0sBJetAnalyzer",
    isMC=cms.bool(options.isMC),
    useESMagneticField=cms.bool(options.useESMagneticField),
    enableFastCirclePreFilter=cms.bool(options.enableFastCirclePreFilter),
    saveZeroCandidateZEvents=cms.bool(True),
    hltPatterns=cms.vstring("HLT_Mu17_TrkIsoVVL_Mu8_TrkIsoVVL_DZ_Mass3p8_v", "HLT_IsoMu24_v"),
    metFilters=cms.vstring(
        "Flag_goodVertices",
        "Flag_globalSuperTightHalo2016Filter",
        "Flag_EcalDeadCellTriggerPrimitiveFilter",
        "Flag_BadPFMuonFilter",
        "Flag_BadPFMuonDzFilter",
        "Flag_hfNoisyHitsFilter",
        "Flag_eeBadScFilter",
    ),
    upartBTagName=cms.string("pfUnifiedParticleTransformerAK4DiscriminatorsJetTags:BvsAll"),
    upartVetoWP=cms.double(0.1272),
    deepJetLooseWP=cms.double(0.0494),
    hltResults=cms.InputTag("TriggerResults", "", "HLT"),
    metFilterResults=cms.InputTag("TriggerResults", "", options.metProcess),
    beamSpot=cms.InputTag("offlineBeamSpot"),
    vertices=cms.InputTag("offlineSlimmedPrimaryVertices"),
    muons=cms.InputTag("slimmedMuons"),
    jets=cms.InputTag("slimmedJetsPuppi"),
    pfCandidates=cms.InputTag("packedPFCandidates"),
    lostTracks=cms.InputTag("lostTracks"),
    genInfo=cms.InputTag("generator"),
    pileupInfo=cms.InputTag("slimmedAddPileupInfo"),
)

process.p = cms.Path(process.ntuplizer)
```

### `cmssw_ntuplizer/crab/submit_crab_2024.py`
```python
#!/usr/bin/env python3
"""Bounded Pilot CRAB3 config generator (v6 — strict positive units & output-LFN guards).

Important:
  - Never hardcode an unverified T2 storage site or unverified dataset tier.
  - Run the bounded <=10,000-event 3-file cmsRun smoke check FIRST and inspect all per-file
    audit histograms before asking the user to approve any multi-job CRAB3 submission.
"""

from __future__ import annotations

import argparse
import os
import subprocess
from pathlib import Path


CANDIDATE_PILOT_DATASETS = {
    "Run2024D_Muon0": ("VERIFY_ON_DAS:/Muon0/Run2024D-2024CDEReprocessing-v1/MINIAOD", False),
    "Run2024D_Muon1": ("VERIFY_ON_DAS:/Muon1/Run2024D-2024CDEReprocessing-v1/MINIAOD", False),
    "Summer24_DY_Incl": (
        "VERIFY_ON_DAS:/DYto2L-2Jets_MLL-50_TuneCP5_13p6TeV_amcatnloFXFX-pythia8/RunIII2024Summer24MiniAODv6-150X_mcRun3_2024_realistic_v2-v2/MINIAODSIM",
        True,
    ),
}


def render_crab_cfg(
    req_name: str,
    dataset: str,
    is_mc: bool,
    storage_site: str,
    out_lfn: str,
    golden_json: str,
    pset_path: str,
    max_units_pilot: int = 5,
    met_process: str = "PAT",
) -> str:
    if max_units_pilot <= 0:
        raise ValueError(f"Bounded pilot requires max_units_pilot > 0, got {max_units_pilot}.")
    splitting = "FileBased" if is_mc else "LumiBased"
    units_per_job = 1 if is_mc else 20
    lumi_line = "" if is_mc else f'config.Data.lumiMask = "{golden_json}"'
    return f'''from CRABClient.UserUtilities import config

config = config()
config.General.requestName = "{req_name}"
config.General.workArea = "crab_pilot_run2024d"
config.General.transferOutputs = True
config.General.transferLogs = False

config.JobType.pluginName = "Analysis"
config.JobType.psetName = "{pset_path}"
config.JobType.pyCfgParams = [
    "isMC={str(is_mc)}",
    "maxEvents=10000",
    "metProcess={met_process}",
    "crabMode=True",
    "outFile=pilot_ntuple.root",
]
config.JobType.maxMemoryMB = 2500

config.Data.inputDataset = "{dataset}"
config.Data.inputDBS = "global"
config.Data.splitting = "{splitting}"
config.Data.unitsPerJob = {units_per_job}
config.Data.totalUnits = {max_units_pilot}
{lumi_line}
config.Data.outLFNDirBase = "{out_lfn}"
config.Data.publication = False

config.Site.storageSite = "{storage_site}"
'''


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate bounded Run2024D + inclusive DY pilot CRAB3 templates")
    parser.add_argument("--storage-site", default=os.environ.get("CRAB_STORAGE_SITE", ""), help="Verified writable T2/T3 storage site")
    parser.add_argument("--muon0-dataset", default=CANDIDATE_PILOT_DATASETS["Run2024D_Muon0"][0])
    parser.add_argument("--muon1-dataset", default=CANDIDATE_PILOT_DATASETS["Run2024D_Muon1"][0])
    parser.add_argument("--dy-dataset", default=CANDIDATE_PILOT_DATASETS["Summer24_DY_Incl"][0])
    parser.add_argument("--out-lfn", default="/store/user/CHANGE_USER/DisplacedTrkPilot_Run2024D")
    parser.add_argument("--golden-json", default="/eos/user/c/cmsdqm/www/CAF/certification/Collisions24/Cert_Collisions2024_378981_386951_Golden.json")
    parser.add_argument("--met-process", default="PAT", help="Verified MET-filter TriggerResults process name")
    parser.add_argument("--total-units", type=int, default=5, help="Bounded positive pilot units cap (> 0; LumiBased for data, FileBased for MC)")
    parser.add_argument("--submit", action="store_true", help="Submit generated configs (requires verified datasets, site, out-lfn, and user approval)")
    args = parser.parse_args()

    if args.total_units <= 0:
        raise ValueError(f"--total-units must be strictly positive for a bounded pilot (got {args.total_units}).")
    if not str(args.met_process).strip():
        raise ValueError("--met-process must be non-empty.")

    datasets = {
        "Run2024D_Muon0": (args.muon0_dataset, False),
        "Run2024D_Muon1": (args.muon1_dataset, False),
        "Summer24_DY_Incl": (args.dy_dataset, True),
    }

    if args.submit:
        if not args.storage_site or "VERIFY" in args.storage_site:
            raise ValueError("Refusing to submit without an explicit verified --storage-site / $CRAB_STORAGE_SITE.")
        if "CHANGE_USER" in args.out_lfn or not args.out_lfn.startswith("/store/"):
            raise ValueError(f"Refusing to submit with placeholder or non-/store --out-lfn '{args.out_lfn}'.")
        if not args.golden_json.strip() or not Path(args.golden_json).exists():
            raise ValueError(f"Refusing to submit data CRAB jobs without an existing --golden-json file: '{args.golden_json}'.")
        ds_vals = [ds.strip() for ds, _ in datasets.values()]
        if len(set(ds_vals)) < 3:
            raise ValueError(f"Refusing to submit non-distinct datasets across Muon0/Muon1/DY: {ds_vals}")
        for tag, (ds, _) in datasets.items():
            if ds.startswith("VERIFY_ON_DAS:") or "VERIFY" in ds:
                raise ValueError(f"Refusing to submit {tag} with unverified placeholder dataset '{ds}'.")

    site = args.storage_site or "VERIFY_WRITABLE_T2_VIA_CRAB_CHECKWRITE"
    repo_root = Path(__file__).resolve().parents[2]
    pset_path = str(repo_root / "cmssw_ntuplizer/python/run2024_ntuplizer_cfg.py")
    out_dir = repo_root / ".work/tracking/crab_pilot_configs"
    out_dir.mkdir(parents=True, exist_ok=True)

    for tag, (ds, is_mc) in datasets.items():
        cfg_file = out_dir / f"crab_pilot_{tag}.py"
        cfg_file.write_text(
            render_crab_cfg(
                f"DispTrkPilot24_{tag}", ds, is_mc, site, args.out_lfn,
                args.golden_json, pset_path, args.total_units, args.met_process,
            ),
            encoding="utf-8",
        )
        print(f"Wrote bounded pilot CRAB template: {cfg_file}")
        if args.submit:
            subprocess.run(["crab", "submit", "-c", str(cfg_file)], check=True)


if __name__ == "__main__":
    main()
```

### `scripts/preflight_stage0_lfns.py`
```python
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


def _menu_identifier(hlt_prod: Any, menu_names: tuple[str, ...]) -> str:
    if hasattr(hlt_prod, "parameterSetID"):
        try:
            ps_id = str(hlt_prod.parameterSetID()).strip()
            if ps_id:
                return ps_id
        except Exception:
            pass
    digest = hashlib.sha256("\n".join(menu_names).encode("utf-8")).hexdigest()[:16]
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
                            pname = str(ph.processName())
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
    ap.add_argument("--met-process", default="PAT")
    ap.add_argument("--met-process-mc", default="", help="Optional distinct MET process override for MC")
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
```

### `scripts/run_v7_toy_benchmarks.py`
```python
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
```

### `scripts/run_2024_pipeline.py`
```python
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

    pd_nom = build_daughter_probes(data_sample, w_data, require_partner_pass=False, deduplicate_shared_tracks=True)
    pm_nom = build_daughter_probes(mc_sample, w_mc, require_partner_pass=False, deduplicate_shared_tracks=True)
    pd_tag = build_daughter_probes(data_sample, w_data, require_partner_pass=True, deduplicate_shared_tracks=True)
    pm_tag = build_daughter_probes(mc_sample, w_mc, require_partner_pass=True, deduplicate_shared_tracks=True)
    pd_nopix = build_daughter_probes(data_sample, w_data, exclude_affected_2024_pixel=True, deduplicate_shared_tracks=True)
    pm_nopix = build_daughter_probes(mc_sample, w_mc, exclude_affected_2024_pixel=True, deduplicate_shared_tracks=True)
    pd_unarb = build_daughter_probes(data_sample, w_data, deduplicate_shared_tracks=False)
    pm_unarb = build_daughter_probes(mc_sample, w_mc, deduplicate_shared_tracks=False)
    pd_pos = build_daughter_probes(data_sample, w_data, probe_leg_mode="pos_only", deduplicate_shared_tracks=True)
    pm_pos = build_daughter_probes(mc_sample, w_mc, probe_leg_mode="pos_only", deduplicate_shared_tracks=True)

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
```

### `src/__init__.py`
```python
"""CMS Run 3 (2024) Displaced Track Reconstruction Efficiency & Scale Factor Package."""

__version__ = "0.1.0"
```

### `src/efficiency_and_validation/__init__.py`
```python
from .event_bootstrap import (
    BootstrapSummary,
    EventClusterIndexer,
    bootstrap_pilot_measurements,
)
from .injection_and_coverage import (
    InjectionCheckResult,
    SignalSelectionShareRow,
    compute_target_signal_coverage,
    run_heldout_mc_injection_suite,
)
from .smoke_generator import generate_pilot_smoke_samples

__all__ = [
    "BootstrapSummary",
    "EventClusterIndexer",
    "bootstrap_pilot_measurements",
    "InjectionCheckResult",
    "SignalSelectionShareRow",
    "compute_target_signal_coverage",
    "run_heldout_mc_injection_suite",
    "generate_pilot_smoke_samples",
]
```

### `src/efficiency_and_validation/event_bootstrap.py`
```python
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

    def __init__(self, sample: PilotSampleData, event_weights: np.ndarray) -> None:
        self.sample = sample
        self.event_weights = np.asarray(event_weights, dtype=np.float64)
        self.n_events = len(sample.events["run"])

        eidx = sample.candidates["event_idx"]
        if len(eidx) > 0 and self.n_events > 0:
            order = np.argsort(eidx, kind="mergesort")
            self.sorted_cands = {k: v[order] for k, v in sample.candidates.items()}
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
    )
    probes_m0 = build_daughter_probes(
        mc_sample, w_mc, require_partner_pass=require_partner_pass,
        deduplicate_shared_tracks=deduplicate_shared_tracks,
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
        )
        pm_r = build_daughter_probes(
            ms_r, wm_r, require_partner_pass=require_partner_pass,
            deduplicate_shared_tracks=deduplicate_shared_tracks,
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
```

### `src/efficiency_and_validation/injection_and_coverage.py`
```python
"""Replica-exact MC injection suite & strict zero-support-safe signal coverage (v7).

Fixes from independent v4/v5/v6 audits:
  1. Zero valid control bins NEVER fall back to `supported_pt_max = 10.0` / `19,610` tracks!
  2. Supports BOTH direct track-by-track CSV evaluation (`--target-tracks-csv` or committed fixture) AND
     the SHA256-verified embedded summary `configs/target_tracks_verified_summary.json` so fresh checkouts
     and extracted review bundles never depend on host-local external paths (AWS Quick Q4-F1).
  3. Reports paired effect, two-sample target compatibility z-score, and two-sample unity-exclusion z-score
     separately without labeling >2 SD target pulls as "conclusive_two_sample_recovery" (GPT v6 Method #7).
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
import json
from pathlib import Path
from typing import Any

import numpy as np

from src.fitting.mass_fitter import fit_joint_pass_fail_retention, fit_k0s_mass_spectrum
from src.preprocess.dedup_and_weights import in_2024_affected_pixel_windows
from src.preprocess.root_io import PilotSampleData, filter_pilot_sample_by_events
from src.unfolding.pilot_estimators import build_daughter_probes, select_control_k0s_candidates
from src.utils.config_loader import PilotGrid

from .event_bootstrap import EventClusterIndexer


def _clone_sample(sample: PilotSampleData) -> PilotSampleData:
    return PilotSampleData(
        is_mc=sample.is_mc,
        n_processed_raw=sample.n_processed_raw,
        gen_sumw=sample.gen_sumw,
        gen_sumw2=sample.gen_sumw2,
        fast_filter_audit_all=sample.fast_filter_audit_all,
        fast_filter_audit_passed=sample.fast_filter_audit_passed,
        file_size_bytes=sample.file_size_bytes,
        events={k: v.copy() for k, v in sample.events.items()},
        candidates={k: v.copy() for k, v in sample.candidates.items()},
        pf_identity_audit=dict(sample.pf_identity_audit),
        event_audit=dict(sample.event_audit),
        vtx_pair_audit=dict(sample.vtx_pair_audit),
        visited_lumis=sample.visited_lumis.copy(),
    )


def _eval_inclusive_observables(sample: PilotSampleData, ev_w: np.ndarray, dr_cut: float = 0.15) -> dict[str, float]:
    """Evaluate single-sample inclusive f_b, high-r/ref yield ratio, and close/isolated yield ratio."""
    probes = build_daughter_probes(sample, ev_w, require_partner_pass=False, deduplicate_shared_tracks=True)
    mp = probes["mass"][probes["passed"]]
    wp = probes["weight"][probes["passed"]]
    cp = probes["event_idx"][probes["passed"]]
    mf = probes["mass"][~probes["passed"]]
    wf = probes["weight"][~probes["passed"]]
    cf = probes["event_idx"][~probes["passed"]]
    res_b = fit_joint_pass_fail_retention(
        mp, wp, mf, wf, min_raw_total=25, min_raw_fail=5, min_sig_total=15.0,
        cluster_ids_pass=cp, cluster_ids_fail=cf,
    )
    f_b = res_b.f_ret if res_b.valid else np.nan

    cw = ev_w[sample.candidates["event_idx"]] if len(sample.candidates["event_idx"]) else np.zeros(0, dtype=np.float64)
    cmask, c_wt = select_control_k0s_candidates(sample, cw, region="in_jet")
    m_v0 = sample.candidates["v0_mass"][cmask]
    r_v0 = sample.candidates["v0_r2d_pv"][cmask]
    dr_p = sample.candidates["d1_drPartner"][cmask]

    in_ref = (r_v0 >= 0.15) & (r_v0 < 0.40)
    in_hir = (r_v0 >= 1.00) & (r_v0 < 30.0)
    f_ref = fit_k0s_mass_spectrum(m_v0[in_ref], c_wt[in_ref])
    f_hir = fit_k0s_mass_spectrum(m_v0[in_hir], c_wt[in_hir])
    r_hir_over_ref = (f_hir.n_sig / f_ref.n_sig) if (f_ref.converged and f_hir.converged and f_ref.n_sig > 0) else np.nan

    f_clo = fit_k0s_mass_spectrum(m_v0[dr_p < dr_cut], c_wt[dr_p < dr_cut])
    f_iso = fit_k0s_mass_spectrum(m_v0[dr_p >= dr_cut], c_wt[dr_p >= dr_cut])
    r_close_over_iso = (f_clo.n_sig / f_iso.n_sig) if (f_clo.converged and f_iso.converged and f_iso.n_sig > 0) else np.nan

    return {
        "f_b": float(f_b),
        "hir_over_ref": float(r_hir_over_ref),
        "close_over_iso": float(r_close_over_iso),
    }


def _apply_physical_track_retention_drop(
    sample: PilotSampleData,
    rng: np.random.Generator,
    drop_prob: float,
) -> PilotSampleData:
    """Thin jet-linked PF tracks by physical identity `(event_idx, src, key)` across ALL occurrences."""
    out = _clone_sample(sample)
    c = out.candidates
    n_c = len(c["event_idx"])
    if n_c == 0:
        return out

    k1 = np.empty(n_c, dtype=[("e", "<i8"), ("s", "<i4"), ("k", "<i4")])
    k1["e"], k1["s"], k1["k"] = c["event_idx"], c["d1_src"], c["d1_key"]
    k2 = np.empty(n_c, dtype=[("e", "<i8"), ("s", "<i4"), ("k", "<i4")])
    k2["e"], k2["s"], k2["k"] = c["event_idx"], c["d2_src"], c["d2_key"]

    elig_keys = np.unique(np.concatenate([k1[c["d1_candJetIdx"] >= 0], k2[c["d2_candJetIdx"] >= 0]]))
    if len(elig_keys) == 0:
        return out
    dropped_keys = elig_keys[rng.random(len(elig_keys)) < drop_prob]
    if len(dropped_keys) == 0:
        return out

    drop1 = np.isin(k1, dropped_keys)
    drop2 = np.isin(k2, dropped_keys)

    c["d1_candJetIdx"][drop1] = -1
    c["d1_isSameHostJet"][drop1] = False
    c["d1_passSameJetRaw1p0"][drop1] = False
    c["d1_passSameJetRaw0p5"][drop1] = False

    c["d2_candJetIdx"][drop2] = -1
    c["d2_isSameHostJet"][drop2] = False
    c["d2_passSameJetRaw1p0"][drop2] = False
    c["d2_passSameJetRaw0p5"][drop2] = False
    return out


def _eval_realized_core_observables(sample: PilotSampleData, ev_w: np.ndarray, dr_cut: float = 0.15) -> dict[str, float]:
    """Direct core-window (`|m - m_Ks| < 15 MeV`) weighted ratios measuring realized Bernoulli thinning."""
    probes = build_daughter_probes(sample, ev_w, require_partner_pass=False, deduplicate_shared_tracks=True)
    in_c_p = np.abs(probes["mass"] - 0.497611) < 0.015
    wp_c = float(np.sum(probes["weight"][in_c_p & probes["passed"]]))
    wt_c = float(np.sum(probes["weight"][in_c_p]))
    f_b_core = (wp_c / wt_c) if wt_c > 0 else np.nan

    cw = ev_w[sample.candidates["event_idx"]] if len(sample.candidates["event_idx"]) else np.zeros(0, dtype=np.float64)
    cmask, c_wt = select_control_k0s_candidates(sample, cw, region="in_jet")
    m_v0 = sample.candidates["v0_mass"][cmask]
    r_v0 = sample.candidates["v0_r2d_pv"][cmask]
    dr_p = sample.candidates["d1_drPartner"][cmask]
    in_c_v = np.abs(m_v0 - 0.497611) < 0.015

    w_ref = float(np.sum(c_wt[in_c_v & (r_v0 >= 0.15) & (r_v0 < 0.40)]))
    w_hir = float(np.sum(c_wt[in_c_v & (r_v0 >= 1.00) & (r_v0 < 30.0)]))
    hir_core = (w_hir / w_ref) if w_ref > 0 else np.nan

    w_clo = float(np.sum(c_wt[in_c_v & (dr_p < dr_cut)]))
    w_iso = float(np.sum(c_wt[in_c_v & (dr_p >= dr_cut)]))
    cp_core = (w_clo / w_iso) if w_iso > 0 else np.nan
    return {"f_b": f_b_core, "hir_over_ref": hir_core, "close_over_iso": cp_core}


@dataclass
class InjectionCheckResult:
    test_name: str
    injected_stage: str
    primary_observable: str
    expected_target_ratio: float
    realized_core_thinning_ratio: float
    paired_target_ratio: float
    paired_target_boot_err: float
    paired_target_pull_sd: float
    paired_realized_pull_sd: float
    unpaired_b_ratio: float
    unpaired_b_boot_err: float
    unpaired_a_high_r: float
    unpaired_a_high_r_boot_err: float
    unpaired_close_pair: float
    unpaired_close_pair_boot_err: float
    unpaired_target_pull_sd: float
    unpaired_unity_pull_sd: float
    paired_recovery_ok: bool
    unpaired_power_status: str
    interpretation_note: str


def run_heldout_mc_injection_suite(
    mc_sample: PilotSampleData,
    mc_event_weights: np.ndarray,
    grid: PilotGrid,
    retention_drop: float = 0.06,
    vertex_drop_high_r: float = 0.14,
    close_pair_joint_drop: float = 0.15,
    n_bootstrap: int = 80,
    seed: int = 20241128,
) -> list[InjectionCheckResult]:
    """Run 3 stage-specific MC injection checks safely (including on sparse/empty samples)."""
    _ = grid
    n_ev = len(mc_sample.events["run"])
    n_cand = len(mc_sample.candidates["event_idx"])
    spec_defs = [
        ("1_host_jet_retention_drop", f"Physical-track PF link thinning: drop {100.0 * retention_drop:.1f}%", "f_b", 1.0 - retention_drop),
        ("2_vertex_only_radial_drop", f"Post-reco candidate thinning: drop {100.0 * vertex_drop_high_r:.1f}% at r_PV >= 1.0 cm", "hir_over_ref", 1.0 - vertex_drop_high_r),
        ("3_correlated_close_pair_drop", f"Post-reco close-pair thinning: drop {100.0 * close_pair_joint_drop:.1f}% at dR(pi+,pi-) < 0.15", "close_over_iso", 1.0 - close_pair_joint_drop),
    ]
    if n_ev < 20 or n_cand < 20 or n_bootstrap <= 0:
        return [
            InjectionCheckResult(
                test_name=tn, injected_stage=st, primary_observable=po, expected_target_ratio=ex,
                realized_core_thinning_ratio=np.nan,
                paired_target_ratio=np.nan, paired_target_boot_err=np.nan,
                paired_target_pull_sd=np.nan, paired_realized_pull_sd=np.nan,
                unpaired_b_ratio=np.nan, unpaired_b_boot_err=np.nan,
                unpaired_a_high_r=np.nan, unpaired_a_high_r_boot_err=np.nan,
                unpaired_close_pair=np.nan, unpaired_close_pair_boot_err=np.nan,
                unpaired_target_pull_sd=np.nan, unpaired_unity_pull_sd=np.nan,
                paired_recovery_ok=False, unpaired_power_status="insufficient_data",
                interpretation_note="Insufficient MC events/candidates to run held-out injection check.",
            )
            for tn, st, po, ex in spec_defs
        ]

    rng = np.random.default_rng(seed)
    perm = rng.permutation(n_ev)
    is_heldout = np.zeros(n_ev, dtype=bool)
    is_heldout[perm[: n_ev // 2]] = True

    heldout_nom = filter_pilot_sample_by_events(mc_sample, is_heldout)
    w_heldout = mc_event_weights[is_heldout]
    ref_mc = filter_pilot_sample_by_events(mc_sample, ~is_heldout)
    w_ref = mc_event_weights[~is_heldout]

    s_ret = _apply_physical_track_retention_drop(heldout_nom, rng, retention_drop)

    n_ch = len(heldout_nom.candidates["event_idx"])
    s_vtx = _clone_sample(heldout_nom)
    keep_vtx = ~((s_vtx.candidates["v0_r2d_pv"] >= 1.0) & (rng.random(n_ch) < vertex_drop_high_r))
    s_vtx.candidates = {k: v[keep_vtx] for k, v in s_vtx.candidates.items()}

    s_cp = _clone_sample(heldout_nom)
    keep_cp = ~((s_cp.candidates["d1_drPartner"] < 0.15) & (rng.random(n_ch) < close_pair_joint_drop))
    s_cp.candidates = {k: v[keep_cp] for k, v in s_cp.candidates.items()}

    idx_nom = EventClusterIndexer(heldout_nom, w_heldout)
    idx_ref = EventClusterIndexer(ref_mc, w_ref)
    obs_nom0 = _eval_inclusive_observables(heldout_nom, w_heldout)
    core_nom0 = _eval_realized_core_observables(heldout_nom, w_heldout)
    obs_ref0 = _eval_inclusive_observables(ref_mc, w_ref)
    min_req = max(10, int(np.ceil(0.80 * n_bootstrap)))

    results: list[InjectionCheckResult] = []
    for isc, ((tname, stage_desc, key_target, exp_val), s_inj) in enumerate(zip(spec_defs, [s_ret, s_vtx, s_cp])):
        idx_inj = EventClusterIndexer(s_inj, w_heldout)
        obs_inj0 = _eval_inclusive_observables(s_inj, w_heldout)
        core_inj0 = _eval_realized_core_observables(s_inj, w_heldout)
        realized_c = (
            float(core_inj0[key_target] / core_nom0[key_target])
            if (np.isfinite(core_nom0[key_target]) and core_nom0[key_target] > 0)
            else np.nan
        )

        paired_c = (obs_inj0[key_target] / obs_nom0[key_target]) if (np.isfinite(obs_nom0[key_target]) and obs_nom0[key_target] > 0) else np.nan
        unp_b_c = (obs_inj0["f_b"] / obs_ref0["f_b"]) if (np.isfinite(obs_ref0["f_b"]) and obs_ref0["f_b"] > 0) else np.nan
        unp_a_c = (obs_inj0["hir_over_ref"] / obs_ref0["hir_over_ref"]) if (np.isfinite(obs_ref0["hir_over_ref"]) and obs_ref0["hir_over_ref"] > 0) else np.nan
        unp_cp_c = (obs_inj0["close_over_iso"] / obs_ref0["close_over_iso"]) if (np.isfinite(obs_ref0["close_over_iso"]) and obs_ref0["close_over_iso"] > 0) else np.nan

        rep_paired = np.full(n_bootstrap, np.nan)
        rep_unp_b = np.full(n_bootstrap, np.nan)
        rep_unp_a = np.full(n_bootstrap, np.nan)
        rep_unp_cp = np.full(n_bootstrap, np.nan)

        rng_sc = np.random.default_rng(seed + 100 * (isc + 1))
        for irep in range(n_bootstrap):
            drawn_h = rng_sc.integers(0, idx_nom.n_events, size=idx_nom.n_events, endpoint=False)
            drawn_r = rng_sc.integers(0, idx_ref.n_events, size=idx_ref.n_events, endpoint=False)

            sn_r, wn_r = idx_nom.resample_with_indices(drawn_h)
            si_r, wi_r = idx_inj.resample_with_indices(drawn_h)
            sr_r, wr_r = idx_ref.resample_with_indices(drawn_r)

            on = _eval_inclusive_observables(sn_r, wn_r)
            oi = _eval_inclusive_observables(si_r, wi_r)
            orf = _eval_inclusive_observables(sr_r, wr_r)

            if np.isfinite(oi[key_target]) and np.isfinite(on[key_target]) and on[key_target] > 0:
                rep_paired[irep] = oi[key_target] / on[key_target]
            if np.isfinite(oi["f_b"]) and np.isfinite(orf["f_b"]) and orf["f_b"] > 0:
                rep_unp_b[irep] = oi["f_b"] / orf["f_b"]
            if np.isfinite(oi["hir_over_ref"]) and np.isfinite(orf["hir_over_ref"]) and orf["hir_over_ref"] > 0:
                rep_unp_a[irep] = oi["hir_over_ref"] / orf["hir_over_ref"]
            if np.isfinite(oi["close_over_iso"]) and np.isfinite(orf["close_over_iso"]) and orf["close_over_iso"] > 0:
                rep_unp_cp[irep] = oi["close_over_iso"] / orf["close_over_iso"]

        def boot_sd(arr: np.ndarray) -> float:
            v = arr[np.isfinite(arr)]
            return float(np.std(v, ddof=1)) if len(v) >= min_req else np.nan

        p_err = boot_sd(rep_paired)
        ub_err = boot_sd(rep_unp_b)
        ua_err = boot_sd(rep_unp_a)
        ucp_err = boot_sd(rep_unp_cp)

        paired_pull = (
            float((paired_c - exp_val) / max(p_err, 1e-4))
            if (np.isfinite(paired_c) and np.isfinite(p_err))
            else np.nan
        )
        paired_realized_pull = (
            float((paired_c - realized_c) / max(p_err, 1e-4))
            if (np.isfinite(paired_c) and np.isfinite(realized_c) and np.isfinite(p_err))
            else np.nan
        )
        paired_ok = bool(
            np.isfinite(paired_pull)
            and np.isfinite(paired_realized_pull)
            and abs(paired_realized_pull) <= 2.0
            and abs(paired_pull) <= 3.0
        )
        unp_map = {
            "f_b": (unp_b_c, ub_err),
            "hir_over_ref": (unp_a_c, ua_err),
            "close_over_iso": (unp_cp_c, ucp_err),
        }
        unp_val, unp_err = unp_map[key_target]
        if not (np.isfinite(unp_val) and np.isfinite(unp_err) and unp_err > 0.0):
            unp_t_pull = np.nan
            unp_u_pull = np.nan
            unp_status = "unresolved_bootstrap"
        else:
            unp_t_pull = float((unp_val - exp_val) / unp_err)
            unp_u_pull = float((unp_val - 1.0) / unp_err)
            abs_t = abs(unp_t_pull)
            abs_u = abs(unp_u_pull)
            if abs_t <= 2.0 and abs_u >= 2.0:
                unp_status = "two_sample_compatible_le2sd_and_excludes_unity_ge2sd"
            elif abs_t <= 3.0 and abs_u >= 2.0:
                unp_status = "excludes_unity_ge2sd_with_moderate_target_pull_2_to_3sd"
            elif abs_t <= 2.0 and abs_u < 2.0:
                unp_status = "compatible_with_both_target_and_unity_underpowered"
            else:
                unp_status = "tension_with_target_gt2sd"

        dyn_note = (
            f"paired_ok={paired_ok} ({paired_c:.4f}+-{p_err:.4f} vs prior {exp_val:.3f} [{paired_pull:+.2f} SD], "
            f"realized_core={realized_c:.4f} [{paired_realized_pull:+.2f} SD]); "
            f"two_sample={unp_status} (target_pull={unp_t_pull:+.2f} SD, unity_pull={unp_u_pull:+.2f} SD); "
            "post-reco thinning tests estimator algebra only."
            if np.isfinite(paired_c) and np.isfinite(p_err)
            else f"paired_ok=False; two_sample={unp_status} (insufficient support)."
        )

        results.append(InjectionCheckResult(
            test_name=tname,
            injected_stage=stage_desc,
            primary_observable=key_target,
            expected_target_ratio=exp_val,
            realized_core_thinning_ratio=realized_c,
            paired_target_ratio=paired_c,
            paired_target_boot_err=p_err,
            paired_target_pull_sd=paired_pull,
            paired_realized_pull_sd=paired_realized_pull,
            unpaired_b_ratio=unp_b_c,
            unpaired_b_boot_err=ub_err,
            unpaired_a_high_r=unp_a_c,
            unpaired_a_high_r_boot_err=ua_err,
            unpaired_close_pair=unp_cp_c,
            unpaired_close_pair_boot_err=ucp_err,
            unpaired_target_pull_sd=unp_t_pull,
            unpaired_unity_pull_sd=unp_u_pull,
            paired_recovery_ok=paired_ok,
            unpaired_power_status=unp_status,
            interpretation_note=dyn_note,
        ))

    return results


@dataclass
class SignalSelectionShareRow:
    selection_label: str
    track_count: int
    denominator_count: int
    track_share: float
    zb_numerator_share: float
    xb_numerator_share: float
    observable_caveat: str


def _coverage_from_verified_summary_json(
    summary_path: Path,
    measured_pt_max: float,
    has_control_support: bool,
    control_status: str,
    control_missing_third_frac: float,
) -> dict[str, Any]:
    spec = json.loads(summary_path.read_text(encoding="utf-8"))
    n_den = int(spec["denominator_charged_b_descendants"])
    den_zb = float(spec["denominator_zb_sum"])
    den_xb = float(spec["denominator_xb_sum"])
    fixed = spec["fixed_categories"]

    if has_control_support:
        sup_cnt = 0
        sup_zb = 0.0
        sup_xb = 0.0
        for b in spec["matched_pion_abs_dxy_lt_1cm_by_pt_bin"]:
            if float(b["pt_low_gev"]) >= 1.0 - 1e-6 and float(b["pt_high_gev"]) <= measured_pt_max + 1e-6:
                sup_cnt += int(b["track_count"])
                sup_zb += float(b["zb_sum"])
                sup_xb += float(b["xb_sum"])
        meas_caveat = (
            f"Candidate 1D-supported target domain up to {measured_pt_max:g} GeV (uses truth pT & unexcluded-partner "
            "nearest_pf_dr; requires jointly populated 4D real-control cells before claiming 4D coverage)"
        )
    else:
        sup_cnt, sup_zb, sup_xb = 0, 0.0, 0.0
        meas_caveat = "INSUFFICIENT CONTROL SUPPORT: first control pT bin [1, 2) GeV is invalid -> zero measured coverage!"

    def row_from_fixed(label: str, caveat: str) -> SignalSelectionShareRow:
        d = fixed[label]
        return SignalSelectionShareRow(
            selection_label=label,
            track_count=int(d["track_count"]),
            denominator_count=n_den,
            track_share=int(d["track_count"]) / n_den,
            zb_numerator_share=float(d["zb_sum"]) / den_zb,
            xb_numerator_share=float(d["xb_sum"]) / den_xb,
            observable_caveat=caveat,
        )

    meas_row = SignalSelectionShareRow(
        selection_label="measured_control_supported_1d_pt_slice",
        track_count=sup_cnt,
        denominator_count=n_den,
        track_share=sup_cnt / n_den,
        zb_numerator_share=sup_zb / den_zb,
        xb_numerator_share=sup_xb / den_xb,
        observable_caveat=meas_caveat,
    )
    sel_rows = [
        row_from_fixed("all_charged_B_descendants_truth_pt_gt_1", "Full signal denominator"),
        row_from_fixed("benchmark_target_only_pions_abs_eta_lt_2p4", "Target reference only: species + |eta|<2.4 ceiling"),
        row_from_fixed("benchmark_target_only_pions_truth_pt_1_to_10", "Target reference only: truth 1 < pT < 10 GeV"),
        row_from_fixed(
            "benchmark_target_only_pions_1_to_10_pf_matched_abs_dxy_lt_1cm",
            "Target reference only (fixed 1-10 GeV benchmark, independent of whether control sample succeeded)",
        ),
        row_from_fixed("benchmark_target_only_pions_1_to_10_missing_measured_dxy", "Target reference only: missing IP in 1-10 GeV"),
        row_from_fixed("benchmark_target_only_pions_truth_pt_ge_10", "Target reference only: truth pT >= 10 GeV"),
        meas_row,
        row_from_fixed("non_pion_or_eta_ge_2p4_descendants", "Intrinsically uncovered by K0s -> pi+pi-"),
        row_from_fixed("signal_tracks_in_2024_bpix_or_fpix_windows", "2024 CMS-DP-2025-026 affected pixel footprint"),
        row_from_fixed("signal_tracks_missing_nearest_pf_dr", "Missing reconstructed PF neighbour in signal table"),
    ]
    return {
        "status": "exact_preaggregated_verified_summary",
        "target_tracks_summary_json": str(summary_path),
        "target_tracks_source_sha256": spec.get("source_sha256"),
        "denominator_charged_b_descendants": n_den,
        "measured_control_status": control_status,
        "measured_supported_pt_upper_gev": measured_pt_max,
        "measured_supported_matched_tracks": meas_row.track_count,
        "measured_supported_zb_share": meas_row.zb_numerator_share,
        "measured_supported_xb_share": meas_row.xb_numerator_share,
        "control_reco_third_track_missing_frac": float(control_missing_third_frac),
        "selection_rows": sel_rows,
        "nuisance_note": (
            "Retain trackingEff and trackingClosePair at their full MR !44 sizes. Measurement B tests only native "
            "host-jet PF membership among loose reconstructed K0s daughters; MR !44 friends modify JetPFCands_trackingKeep "
            "and flip BPNet03 on 994 retained links."
        ),
    }


def compute_target_signal_coverage(
    target_tracks_csv_path: str | Path | None,
    retention_by_axis: dict[str, list[Any]],
    control_missing_third_frac: float = np.nan,
    verified_summary_json_path: str | Path | None = None,
) -> dict[str, Any]:
    """Compute exact signal shares from target_tracks.csv or SHA256-verified embedded summary with strict B4 gating."""
    pt_recs = retention_by_axis.get("pt_raw", [])
    measured_pt_max = 0.0
    for r in pt_recs:
        if r.valid and measured_pt_max == 0.0 and abs(float(r.low_edge) - 1.0) < 1e-6:
            measured_pt_max = float(r.high_edge)
        elif r.valid and measured_pt_max > 0.0 and abs(float(r.low_edge) - measured_pt_max) < 1e-6:
            measured_pt_max = float(r.high_edge)
        else:
            break

    has_control_support = measured_pt_max > 1.0
    control_status = (
        f"partial_1d_pt_supported_1_to_{measured_pt_max:g}_gev_awaits_4d_mask"
        if has_control_support
        else "insufficient_control_support"
    )

    if target_tracks_csv_path is None or str(target_tracks_csv_path).strip() == "":
        if verified_summary_json_path is not None and str(verified_summary_json_path).strip() != "":
            sp = Path(verified_summary_json_path)
            if sp.exists():
                return _coverage_from_verified_summary_json(
                    sp, measured_pt_max, has_control_support, control_status, control_missing_third_frac
                )
        return {
            "status": "skipped_no_target_tracks_csv_configured",
            "measured_control_status": control_status,
            "measured_supported_pt_upper_gev": measured_pt_max,
            "measured_supported_matched_tracks": 0,
            "measured_supported_zb_share": 0.0,
            "selection_rows": [],
        }

    p = Path(target_tracks_csv_path)
    if not p.exists():
        return {
            "status": "skipped_target_tracks_csv_not_present",
            "path_checked": str(p),
            "measured_control_status": control_status,
            "measured_supported_pt_upper_gev": measured_pt_max,
            "measured_supported_matched_tracks": 0,
            "measured_supported_zb_share": 0.0,
            "selection_rows": [],
        }

    b_tracks: list[dict[str, Any]] = []
    with p.open("r", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            if row["b"] == "1" and float(row["pt"]) > 1.0:
                b_tracks.append(row)

    n_den = len(b_tracks)
    if n_den == 0:
        return {
            "status": "empty_target_tracks_csv",
            "path_checked": str(p),
            "measured_control_status": control_status,
            "measured_supported_pt_upper_gev": measured_pt_max,
            "measured_supported_matched_tracks": 0,
            "measured_supported_zb_share": 0.0,
            "selection_rows": [],
        }

    gw = np.array([float(r["gen_weight"]) for r in b_tracks], dtype=np.float64)
    zb_w = gw * np.array([float(r["zb_contribution"]) for r in b_tracks], dtype=np.float64)
    xb_w = gw * np.array([float(r["xb_contribution"]) for r in b_tracks], dtype=np.float64)
    pdg_abs = np.array([abs(int(r["pdg"])) for r in b_tracks], dtype=np.int32)
    pt = np.array([float(r["pt"]) for r in b_tracks], dtype=np.float64)
    eta = np.array([float(r["eta"]) for r in b_tracks], dtype=np.float64)
    phi = np.array([float(r["phi"]) for r in b_tracks], dtype=np.float64)
    pf_m = np.array([int(r["pf_matches"]) > 0 for r in b_tracks], dtype=bool)
    has_dxy = np.array([bool(r["dxy"].strip()) for r in b_tracks], dtype=bool)
    abs_dxy = np.array([abs(float(r["dxy"])) if r["dxy"].strip() else np.nan for r in b_tracks], dtype=np.float64)
    has_npf_dr = np.array([bool(r["nearest_pf_dr"].strip()) for r in b_tracks], dtype=bool)

    den_zb = float(np.sum(zb_w))
    den_xb = float(np.sum(xb_w))

    is_pi_fid = (pdg_abs == 211) & (np.abs(eta) < 2.4)
    is_bench_1_10 = is_pi_fid & (pt < 10.0)
    is_bench_matched_dxy1 = is_bench_1_10 & pf_m & has_dxy & (abs_dxy < 1.0)
    is_bench_missing_dxy = is_bench_1_10 & (~has_dxy)
    is_bench_ge_10 = is_pi_fid & (pt >= 10.0)
    in_bpix, in_fpix = in_2024_affected_pixel_windows(eta, phi)

    if has_control_support:
        is_meas_sup = is_pi_fid & (pt < measured_pt_max) & pf_m & has_dxy & (abs_dxy < 1.0)
        meas_caveat = (
            f"Candidate 1D-supported target domain up to {measured_pt_max:g} GeV (uses truth pT & unexcluded-partner "
            "nearest_pf_dr; requires jointly populated 4D real-control cells before claiming 4D coverage)"
        )
    else:
        is_meas_sup = np.zeros(n_den, dtype=bool)
        meas_caveat = "INSUFFICIENT CONTROL SUPPORT: first control pT bin [1, 2) GeV is invalid -> zero measured coverage!"

    def make_row(label: str, mask: np.ndarray, caveat: str) -> SignalSelectionShareRow:
        cnt = int(np.sum(mask))
        return SignalSelectionShareRow(
            selection_label=label,
            track_count=cnt,
            denominator_count=n_den,
            track_share=cnt / n_den,
            zb_numerator_share=float(np.sum(zb_w[mask]) / den_zb),
            xb_numerator_share=float(np.sum(xb_w[mask]) / den_xb),
            observable_caveat=caveat,
        )

    meas_row = make_row("measured_control_supported_1d_pt_slice", is_meas_sup, meas_caveat)
    sel_rows = [
        make_row("all_charged_B_descendants_truth_pt_gt_1", np.ones(n_den, dtype=bool), "Full signal denominator"),
        make_row("benchmark_target_only_pions_abs_eta_lt_2p4", is_pi_fid, "Target reference only: species + |eta|<2.4 ceiling"),
        make_row("benchmark_target_only_pions_truth_pt_1_to_10", is_bench_1_10, "Target reference only: truth 1 < pT < 10 GeV"),
        make_row(
            "benchmark_target_only_pions_1_to_10_pf_matched_abs_dxy_lt_1cm",
            is_bench_matched_dxy1,
            "Target reference only (fixed 1-10 GeV benchmark, independent of whether control sample succeeded)",
        ),
        make_row("benchmark_target_only_pions_1_to_10_missing_measured_dxy", is_bench_missing_dxy, "Target reference only: missing IP in 1-10 GeV"),
        make_row("benchmark_target_only_pions_truth_pt_ge_10", is_bench_ge_10, "Target reference only: truth pT >= 10 GeV"),
        meas_row,
        make_row("non_pion_or_eta_ge_2p4_descendants", ~is_pi_fid, "Intrinsically uncovered by K0s -> pi+pi-"),
        make_row("signal_tracks_in_2024_bpix_or_fpix_windows", in_bpix | in_fpix, "2024 CMS-DP-2025-026 affected pixel footprint"),
        make_row("signal_tracks_missing_nearest_pf_dr", ~has_npf_dr, "Missing reconstructed PF neighbour in signal table"),
    ]

    return {
        "status": "exact_track_level_target_tracks_csv",
        "target_tracks_csv": str(p),
        "denominator_charged_b_descendants": n_den,
        "measured_control_status": control_status,
        "measured_supported_pt_upper_gev": measured_pt_max,
        "measured_supported_matched_tracks": meas_row.track_count,
        "measured_supported_zb_share": meas_row.zb_numerator_share,
        "measured_supported_xb_share": meas_row.xb_numerator_share,
        "control_reco_third_track_missing_frac": float(control_missing_third_frac),
        "selection_rows": sel_rows,
        "nuisance_note": (
            "Retain trackingEff and trackingClosePair at their full MR !44 sizes. Measurement B tests only native "
            "host-jet PF membership among loose reconstructed K0s daughters; MR !44 friends modify JetPFCands_trackingKeep "
            "and flip BPNet03 on 994 retained links."
        ),
    }
```

### `src/efficiency_and_validation/smoke_generator.py`
```python
"""Local synthetic pilot smoke-sample generator with exact physical track identity & per-shard audits (v6).

Fixes from independent v5 audit (Agent B Method #5, #6, #7):
  1. Shared physical tracks across combinatoric pairs copy ALL intrinsic single-track coordinates
     (`pt_raw`, `pt_trk`, `eta`, `phi`, `dxy`, `dz`, hits, `puppiW`, pixel flags) consistently!
  2. Stored `inFPixWin24` flags use purely geometric `(eta, phi)` matching C++ `DisplacedK0sBJetAnalyzer.cc`.
  3. Per-shard `event_audit`, `pf_identity_audit`, `vtx_pair_audit`, and `visited_lumis` are constructed
     directly on each shard after splitting, satisfying all conservation and `accepted <= attempted` checks!
"""

from __future__ import annotations

import numpy as np

from src.preprocess.dedup_and_weights import in_2024_affected_pixel_windows
from src.preprocess.root_io import (
    PilotSampleData,
    coerce_pilot_sample_dtypes,
    default_event_audit,
    default_pf_identity_audit,
    default_vtx_pair_audit,
    filter_pilot_sample_by_events,
)


def _populate_shard_audits(sample: PilotSampleData, n_raw_shard: float, run_number: int) -> PilotSampleData:
    """Build exact, conservation-consistent v6 audit dictionaries directly on a specific shard."""
    ev = sample.events
    c = sample.candidates
    n_ev = len(ev["run"])

    ev_aud = default_event_audit()
    ev_aud["raw_events_visited"] = float(n_raw_shard)
    ev_aud["hlt_product_missing"] = 0.0
    ev_aud["hlt_menu_missing_all_configured_paths"] = 0.0
    ev_aud["hlt_passed"] = float(max(round(n_raw_shard * 0.21), n_ev))
    ev_aud["met_product_missing"] = 0.0
    ev_aud["met_flag_missing"] = 0.0
    ev_aud["met_genuine_veto"] = float(np.sum(~ev["passMetFilters"]))
    ev_aud["tight_zmumu_passed"] = float(np.sum(ev["passTightZWindow10"] & ev["bothMuonsTight"]))
    elig_j = ev["nSelJets30"] > 0
    ev_aud["eligible_jet30_seen"] = float(np.sum(elig_j))
    ev_aud["upart_bvsall_label_missing"] = 0.0
    ev_aud["upart_bvsall_score_invalid"] = 0.0  # Documented -1 BTV sentinels mark btagUParTAvailable=False without corrupt score
    ev_aud["upart_bvsall_genuine_veto"] = float(np.sum(elig_j & ev["btagUParTAvailable"] & (~ev["passUParTBVeto"])))
    ev_aud["upart_bvsall_duplicate_label_jets"] = 0.0

    n_jet_links = float(np.sum(ev["nSelJets30"]) * 14)
    pf_aud = default_pf_identity_audit()
    pf_aud["total_seljet_daughter_links"] = n_jet_links
    pf_aud["resolved_packed_pf"] = n_jet_links
    pf_aud["resolved_lost_tracks"] = 0.0
    pf_aud["unresolved_or_other_product"] = 0.0

    acc_pp = float(np.sum((c["d1_src"] == 0) & (c["d2_src"] == 0)))
    acc_pl = float(np.sum(c["d1_src"] != c["d2_src"]))
    acc_ll = float(np.sum((c["d1_src"] == 1) & (c["d2_src"] == 1)))

    vp_aud = default_vtx_pair_audit()
    vp_aud["pool_pf_tracks"] = float(np.sum(c["d1_src"] == 0) + np.sum(c["d2_src"] == 0) + 120)
    vp_aud["pool_lost_tracks_pre_dedup"] = float(np.sum(c["d1_src"] == 1) + np.sum(c["d2_src"] == 1) + 28)
    vp_aud["pool_lost_tracks_removed_pf_clone"] = 14.0
    vp_aud["track_cov_repaired"] = 2.0
    vp_aud["pairs_pf_pf_attempted"] = float(round(1.55 * acc_pp + 40.0))
    vp_aud["pairs_pf_pf_accepted"] = acc_pp
    vp_aud["pairs_pf_lost_attempted"] = float(round(1.65 * acc_pl + 20.0))
    vp_aud["pairs_pf_lost_accepted"] = acc_pl
    vp_aud["pairs_lost_lost_attempted"] = float(round(1.75 * acc_ll + 12.0))
    vp_aud["pairs_lost_lost_accepted"] = acc_ll
    vp_aud["track_cov_irreparable_pf"] = 0.0
    vp_aud["track_cov_irreparable_lost"] = 0.0
    tot_att = vp_aud["pairs_pf_pf_attempted"] + vp_aud["pairs_pf_lost_attempted"] + vp_aud["pairs_lost_lost_attempted"]
    tot_acc = acc_pp + acc_pl + acc_ll
    vp_aud["pairs_pre_dca_evaluated"] = float(tot_att + 120.0)
    vp_aud["pairs_kalman_fit_failed"] = float(min(max(tot_att - tot_acc, 0.0), 8.0))

    ks_win = (c["v0_type"] == 1) & (c["v0_mass"] >= 0.480) & (c["v0_mass"] <= 0.515)
    if n_ev > 0:
        vis_lum = np.column_stack([ev["run"], ev["lumi"]])
    elif n_raw_shard > 0:
        vis_lum = np.array([[run_number, 1]], dtype=np.uint32)
    else:
        vis_lum = np.zeros((0, 2), dtype=np.uint32)

    sample.n_processed_raw = float(n_raw_shard)
    sample.fast_filter_audit_all = float(np.sum(ks_win))
    sample.fast_filter_audit_passed = float(np.sum(ks_win & c["v0_passFastCircle"]))
    sample.event_audit = ev_aud
    sample.pf_identity_audit = pf_aud
    sample.vtx_pair_audit = vp_aud
    sample.visited_lumis = vis_lum
    return coerce_pilot_sample_dtypes(sample)


def _simulate_sample(
    rng: np.random.Generator,
    n_selected_z: int,
    is_mc: bool,
    run_number: int,
    event_offset: int,
    radial_data_slope: float = 0.0,
    retention_data_scale: float = 1.0,
    neg_weight_prob: float = 0.17,
) -> PilotSampleData:
    """Simulate baseline Z->mumu events + V0 candidates with consistent physical track identity."""
    n_processed_raw = float(n_selected_z * 14)

    run = np.full(n_selected_z, run_number, dtype=np.uint32)
    lumi = rng.integers(1, 450, size=n_selected_z, dtype=np.uint32)
    event = np.arange(event_offset, event_offset + n_selected_z, dtype=np.uint64)
    npv = np.clip(rng.normal(34.0 if not is_mc else 35.5, 8.5, size=n_selected_z), 5, 72).astype(np.int32)
    pu_true = np.clip(npv + rng.normal(1.0, 2.5, size=n_selected_z), 3.0, 80.0).astype(np.float32)

    if is_mc:
        signs = np.where(rng.random(n_selected_z) < neg_weight_prob, -1.0, 1.0)
        gen_w = signs.astype(np.float32)
        gen_sumw = float(n_processed_raw * (1.0 - 2.0 * neg_weight_prob))
        gen_sumw2 = float(n_processed_raw)
    else:
        gen_w = np.ones(n_selected_z, dtype=np.float32)
        gen_sumw = 1.0
        gen_sumw2 = 1.0

    hlt_mask = rng.choice([1, 2, 3], size=n_selected_z, p=[0.25, 0.15, 0.60]).astype(np.uint32)
    met_present = np.ones(n_selected_z, dtype=bool)
    pass_met = met_present & (rng.random(n_selected_z) < 0.996)
    z_mass = rng.normal(91.1876, 2.3, size=n_selected_z).astype(np.float32)
    pass_z10 = np.abs(z_mass - 91.1876) < 10.0
    both_tight = rng.random(n_selected_z) < 0.97
    upart_avail = rng.random(n_selected_z) < 0.995  # Rare -1 sentinel jet; label itself is always present!
    deepjet_avail = np.ones(n_selected_z, dtype=bool)
    pass_upart_veto = upart_avail & (rng.random(n_selected_z) < 0.92)
    pass_dj_veto = deepjet_avail & (rng.random(n_selected_z) < 0.91)
    n_jets = rng.choice([0, 1, 2, 3], size=n_selected_z, p=[0.60, 0.26, 0.11, 0.03]).astype(np.int32)
    z_pt = np.where(n_jets > 0, rng.gamma(2.4, 24.0, size=n_selected_z), rng.exponential(12.0, size=n_selected_z)).astype(np.float32)
    m_raw1 = np.clip(0.55 * np.hypot(z_mass, z_pt) + rng.normal(0.0, 5.0, size=n_selected_z), 26.5, 180.0)
    m_raw2 = np.clip(0.45 * np.hypot(z_mass, z_pt) + rng.normal(0.0, 4.5, size=n_selected_z), 15.5, 140.0)
    mu1_pt = np.maximum(m_raw1, m_raw2).astype(np.float32)
    mu2_pt = np.minimum(m_raw1, m_raw2).astype(np.float32)
    mu1_eta = rng.uniform(-2.35, 2.35, size=n_selected_z).astype(np.float32)
    mu2_eta = rng.uniform(-2.35, 2.35, size=n_selected_z).astype(np.float32)

    events = {
        "run": run, "lumi": lumi, "event": event,
        "nPV": npv, "puTrueInt": pu_true, "genWeight": gen_w, "hltMask": hlt_mask,
        "metFiltersAllPresent": met_present, "passMetFilters": pass_met,
        "passTightZWindow10": pass_z10, "bothMuonsTight": both_tight,
        "btagUParTAvailable": upart_avail, "btagDeepJetAvailable": deepjet_avail,
        "passUParTBVeto": pass_upart_veto, "passDeepJetBVeto": pass_dj_veto,
        "nSelJets30": n_jets, "diMuMass": z_mass, "diMuPt": z_pt,
        "mu1Pt": mu1_pt, "mu1Eta": mu1_eta, "mu2Pt": mu2_pt, "mu2Eta": mu2_eta,
    }

    lam_c = np.where(n_jets > 0, 0.54 * n_jets, 0.06)
    mult = rng.poisson(lam_c)
    eidx = np.repeat(np.arange(n_selected_z, dtype=np.int64), mult)
    n_c = len(eidx)

    kind_u = rng.random(n_c)
    is_sig = kind_u < 0.80
    is_lam = kind_u >= 0.96

    v0_pt = np.clip(rng.lognormal(mean=1.25, sigma=0.55, size=n_c), 1.5, 45.0).astype(np.float32)
    v0_eta = rng.uniform(-1.95, 1.95, size=n_c).astype(np.float32)
    v0_phi = rng.uniform(-np.pi, np.pi, size=n_c).astype(np.float32)

    ctau_2d = 2.6844 * (v0_pt / 0.497611)
    reco_scale = np.clip(ctau_2d / (1.0 + 0.28 * ctau_2d), 0.35, 3.6)
    r2d_pv = np.clip(rng.exponential(scale=reco_scale), 0.055, 29.5).astype(np.float32)

    if radial_data_slope != 0.0:
        keep_r = (~is_sig) | (rng.random(n_c) < np.exp(radial_data_slope * np.maximum(r2d_pv - 0.275, 0.0)))
        eidx = eidx[keep_r]
        is_sig, is_lam = is_sig[keep_r], is_lam[keep_r]
        v0_pt, v0_eta, v0_phi, r2d_pv = v0_pt[keep_r], v0_eta[keep_r], v0_phi[keep_r], r2d_pv[keep_r]
        n_c = len(eidx)

    pv_x = rng.normal(0.10, 0.004, size=n_c)
    pv_y = rng.normal(-0.07, 0.004, size=n_c)
    r2d_det = np.hypot(pv_x + r2d_pv * np.cos(v0_phi), pv_y + r2d_pv * np.sin(v0_phi)).astype(np.float32)
    r2d_err = np.clip(0.012 + 0.004 * np.sqrt(r2d_pv), 0.005, 0.15).astype(np.float32)

    has_jet = events["nSelJets30"][eidx] > 0
    v0_jet_idx = np.where(has_jet & (rng.random(n_c) < 0.88), 0, -1).astype(np.int32)
    v0_jet_pt = np.where(v0_jet_idx >= 0, np.maximum(v0_pt * rng.uniform(2.2, 6.5, size=n_c), 32.0), -1.0).astype(np.float32)
    v0_jet_eta = np.where(v0_jet_idx >= 0, np.clip(v0_eta + rng.normal(0.0, 0.10, size=n_c), -1.98, 1.98), -9.0).astype(np.float32)
    dr_host = np.where(v0_jet_idx >= 0, rng.uniform(0.02, 0.36, size=n_c), -1.0).astype(np.float32)
    min_dr_j20 = np.where(v0_jet_idx >= 0, dr_host, rng.uniform(0.65, 2.2, size=n_c)).astype(np.float32)

    z_split = rng.uniform(0.18, 0.82, size=n_c)
    d1_pt_raw = np.maximum(v0_pt * z_split + rng.normal(0.0, 0.08, size=n_c), 0.52).astype(np.float32)
    d2_pt_raw = np.maximum(v0_pt * (1.0 - z_split) + rng.normal(0.0, 0.08, size=n_c), 0.52).astype(np.float32)
    d1_pt_trk = (d1_pt_raw * rng.normal(1.001, 0.008, size=n_c)).astype(np.float32)
    d2_pt_trk = (d2_pt_raw * rng.normal(1.001, 0.008, size=n_c)).astype(np.float32)
    d1_pt_ref = (d1_pt_raw * rng.normal(1.000, 0.015, size=n_c)).astype(np.float32)
    d2_pt_ref = (d2_pt_raw * rng.normal(1.000, 0.015, size=n_c)).astype(np.float32)

    dr_partner = np.clip((2.0 * 0.497611 / np.maximum(v0_pt, 1.0)) * rng.normal(0.92, 0.18, size=n_c), 0.015, 1.35).astype(np.float32)
    ang = rng.uniform(0.0, 2.0 * np.pi, size=n_c)
    d1_eta = np.clip(v0_eta + 0.5 * dr_partner * np.cos(ang), -2.38, 2.38).astype(np.float32)
    d2_eta = np.clip(v0_eta - 0.5 * dr_partner * np.cos(ang), -2.38, 2.38).astype(np.float32)
    d1_phi = ((v0_phi + 0.5 * dr_partner * np.sin(ang) + np.pi) % (2.0 * np.pi) - np.pi).astype(np.float32)
    d2_phi = ((v0_phi - 0.5 * dr_partner * np.sin(ang) + np.pi) % (2.0 * np.pi) - np.pi).astype(np.float32)

    d1_dxy = (rng.choice([-1.0, 1.0], size=n_c) * np.clip(r2d_pv * rng.beta(1.3, 8.5, size=n_c), 0.001, 0.95)).astype(np.float32)
    d2_dxy = (-np.sign(d1_dxy) * np.clip(r2d_pv * rng.beta(1.3, 8.5, size=n_c), 0.001, 0.95)).astype(np.float32)
    d1_dxy_e = np.full(n_c, 0.0035, dtype=np.float32)
    d2_dxy_e = np.full(n_c, 0.0035, dtype=np.float32)
    d1_dz = rng.normal(0.0, 0.12, size=n_c).astype(np.float32)
    d2_dz = rng.normal(0.0, 0.12, size=n_c).astype(np.float32)
    d1_dz_e = np.full(n_c, 0.006, dtype=np.float32)
    d2_dz_e = np.full(n_c, 0.006, dtype=np.float32)

    has_third = (v0_jet_idx >= 0) & (rng.random(n_c) < 0.96)
    d1_st3 = has_third.astype(np.int32)
    d2_st3 = has_third.astype(np.int32)
    d1_dr3 = np.where(has_third, np.clip(rng.beta(1.35, 7.5, size=n_c) * 0.42, 0.004, 0.395), -1.0).astype(np.float32)
    d2_dr3 = np.where(has_third, np.clip(rng.beta(1.35, 7.5, size=n_c) * 0.42, 0.004, 0.395), -1.0).astype(np.float32)

    def sim_leg(pt_r: np.ndarray, eta_l: np.ndarray, dxy_l: np.ndarray, dr3_l: np.ndarray, st3_l: np.ndarray):
        base_f = 0.928 - 0.075 * np.minimum(np.abs(dxy_l), 0.8) - np.where((st3_l == 1) & (dr3_l < 0.05), 0.038, 0.0)
        eff_f = np.clip(base_f * retention_data_scale, 0.55, 0.985)
        same_jet = (v0_jet_idx >= 0) & (rng.random(n_c) < eff_f)
        is_pf = same_jet | (rng.random(n_c) < 0.35)
        src = np.where(is_pf, 0, 1).astype(np.int32)
        c_jidx = np.where(same_jet, v0_jet_idx, -1).astype(np.int32)
        puppi_w = np.where(is_pf, np.where(rng.random(n_c) < 0.88, 1.0, rng.uniform(0.45, 0.95, size=n_c)), 0.0).astype(np.float32)
        nhits = np.clip(rng.integers(8, 20, size=n_c), 6, 28).astype(np.int32)
        npix = np.clip(np.where(r2d_pv < 2.9, rng.integers(2, 5, size=n_c), rng.integers(0, 3, size=n_c)), 0, 4).astype(np.int32)
        lost_in = np.where(r2d_pv > 2.9, 1, 0).astype(np.int32)
        from_pv = np.where(np.abs(dxy_l) < 0.02, 3, 0).astype(np.int32)
        nchi2 = rng.uniform(0.5, 2.4, size=n_c).astype(np.float32)
        pass_1p0 = same_jet & (pt_r > 1.00) & (np.abs(eta_l) < 2.40)
        pass_0p5 = same_jet & (pt_r > 0.50) & (np.abs(eta_l) < 2.40)
        return src, c_jidx, puppi_w, nhits, npix, lost_in, from_pv, nchi2, is_pf, same_jet, pass_1p0, pass_0p5

    d1_src, d1_cj, d1_pw, d1_nh, d1_np, d1_li, d1_fpv, d1_nc2, d1_pf, d1_sj, d1_p1, d1_p05 = sim_leg(d1_pt_raw, d1_eta, d1_dxy, d1_dr3, d1_st3)
    d2_src, d2_cj, d2_pw, d2_nh, d2_np, d2_li, d2_fpv, d2_nc2, d2_pf, d2_sj, d2_p1, d2_p05 = sim_leg(d2_pt_raw, d2_eta, d2_dxy, d2_dr3, d2_st3)

    keys1 = np.arange(n_c, dtype=np.int32) * 2
    keys2 = keys1 + 1

    # Inject combinatoric shared-track pairs in same-event background candidates, copying ALL intrinsic track properties!
    same_ev_prev = np.r_[False, eidx[1:] == eidx[:-1]] & (~is_sig) & (rng.random(n_c) < 0.35)
    for idx_cur in np.flatnonzero(same_ev_prev):
        idx_src = idx_cur - 1
        keys1[idx_cur] = keys1[idx_src]
        d1_src[idx_cur] = d1_src[idx_src]
        d1_cj[idx_cur] = d1_cj[idx_src]
        d1_pf[idx_cur] = d1_pf[idx_src]
        d1_pt_raw[idx_cur] = d1_pt_raw[idx_src]
        d1_pt_trk[idx_cur] = d1_pt_trk[idx_src]
        d1_eta[idx_cur] = d1_eta[idx_src]
        d1_phi[idx_cur] = d1_phi[idx_src]
        d1_pw[idx_cur] = d1_pw[idx_src]
        d1_dxy[idx_cur] = d1_dxy[idx_src]
        d1_dxy_e[idx_cur] = d1_dxy_e[idx_src]
        d1_dz[idx_cur] = d1_dz[idx_src]
        d1_dz_e[idx_cur] = d1_dz_e[idx_src]
        d1_nh[idx_cur] = d1_nh[idx_src]
        d1_np[idx_cur] = d1_np[idx_src]
        d1_li[idx_cur] = d1_li[idx_src]
        d1_fpv[idx_cur] = d1_fpv[idx_src]
        d1_nc2[idx_cur] = d1_nc2[idx_src]
        # Candidate-level host-jet match recomputed from intrinsic candJetIdx vs this V0's host jet
        sj_now = bool(d1_pf[idx_cur]) and (v0_jet_idx[idx_cur] >= 0) and (d1_cj[idx_cur] == v0_jet_idx[idx_cur])
        d1_sj[idx_cur] = sj_now
        d1_p1[idx_cur] = sj_now and (d1_pt_raw[idx_cur] > 1.00) and (abs(float(d1_eta[idx_cur])) < 2.40)
        d1_p05[idx_cur] = sj_now and (d1_pt_raw[idx_cur] > 0.50) and (abs(float(d1_eta[idx_cur])) < 2.40)
        dphi_p = ((float(d1_phi[idx_cur]) - float(d2_phi[idx_cur]) + np.pi) % (2.0 * np.pi)) - np.pi
        dr_partner[idx_cur] = np.float32(np.hypot(float(d1_eta[idx_cur]) - float(d2_eta[idx_cur]), dphi_p))

    # Purely geometric BPix/FPix branch flags matching DisplacedK0sBJetAnalyzer.cc!
    d1_bp, d1_fp = in_2024_affected_pixel_windows(d1_eta, d1_phi, run=None)
    d2_bp, d2_fp = in_2024_affected_pixel_windows(d2_eta, d2_phi, run=None)

    has_lost_leg = (d1_src == 1) | (d2_src == 1)
    sigma_m = (0.0038 + 0.00012 * np.minimum(r2d_pv, 15.0)) * np.where(has_lost_leg, 1.45, 1.0)
    sig_core = rng.random(n_c) < 0.78
    m_sig = np.where(sig_core, rng.normal(0.497611, sigma_m), rng.normal(0.497611, 2.35 * sigma_m))
    u_b = rng.random(n_c)
    slope_b = -0.18
    u_lin = (-1.0 + np.sqrt(1.0 + 2.0 * slope_b * (2.0 * u_b - 1.0 + 0.5 * slope_b))) / slope_b
    m_bkg = 0.430 + 0.5 * (u_lin + 1.0) * (0.565 - 0.430)
    v0_mass = np.where(is_sig, m_sig, m_bkg).clip(0.4305, 0.5645).astype(np.float32)

    v0_type = np.where(is_lam, 2, 1).astype(np.int32)
    comp_lam = is_lam | (rng.random(n_c) < 0.03)
    m_ppi = np.where(is_lam, rng.normal(1.1157, 0.003, size=n_c), rng.uniform(1.16, 1.45, size=n_c)).astype(np.float32)
    m_pip = rng.uniform(1.16, 1.50, size=n_c).astype(np.float32)
    m_ee = rng.uniform(0.06, 0.42, size=n_c).astype(np.float32)
    dcot = rng.uniform(0.06, 0.65, size=n_c).astype(np.float32)
    pass_fc = np.where(is_sig, rng.random(n_c) < 0.9985, rng.random(n_c) < 0.96)

    chi2 = np.where(is_sig, rng.gamma(1.4, 0.85, size=n_c), rng.uniform(1.5, 4.9, size=n_c)).clip(0.05, 4.95).astype(np.float32)
    dca = np.where(is_sig, rng.exponential(0.025, size=n_c), rng.uniform(0.01, 0.18, size=n_c)).clip(0.001, 0.19).astype(np.float32)
    cos_p = np.where(is_sig, 1.0 - rng.exponential(0.00035, size=n_c), 1.0 - rng.exponential(0.0018, size=n_c)).clip(0.985, 1.0).astype(np.float32)

    candidates = {
        "event_idx": eidx, "v0_type": v0_type, "v0_passFastCircle": pass_fc, "v0_competesLambda": comp_lam,
        "v0_mass": v0_mass, "v0_m_pipi": v0_mass.copy(), "v0_m_ppi": m_ppi, "v0_m_pip": m_pip,
        "v0_m_ee": m_ee, "v0_dcot": dcot, "v0_pt": v0_pt, "v0_eta": v0_eta, "v0_phi": v0_phi,
        "v0_r2d_pv": r2d_pv, "v0_r2d_pv_err": r2d_err, "v0_r2d_det": r2d_det,
        "v0_chi2ndof": chi2, "v0_dca": dca, "v0_cosPointPV": cos_p,
        "v0_jetIdx": v0_jet_idx, "v0_jetPt": v0_jet_pt, "v0_jetEta": v0_jet_eta,
        "v0_drHostJet": dr_host, "v0_minDrJet20": min_dr_j20,
        "d1_src": d1_src, "d1_key": keys1, "d1_candJetIdx": d1_cj,
        "d1_nHits": d1_nh, "d1_nPixHits": d1_np, "d1_lostInnerHits": d1_li, "d1_fromPV": d1_fpv,
        "d1_pt_raw": d1_pt_raw, "d1_pt_trk": d1_pt_trk, "d1_pt_refit": d1_pt_ref,
        "d1_eta": d1_eta, "d1_phi": d1_phi, "d1_puppiW": d1_pw,
        "d1_dxy": d1_dxy, "d1_dxyErr": d1_dxy_e, "d1_dz": d1_dz, "d1_dzErr": d1_dz_e, "d1_normChi2": d1_nc2,
        "d1_drPartner": dr_partner, "d1_drThirdJetChg": d1_dr3, "d1_thirdStatus": d1_st3,
        "d1_isPFCand": d1_pf, "d1_isSameHostJet": d1_sj, "d1_passSameJetRaw1p0": d1_p1, "d1_passSameJetRaw0p5": d1_p05,
        "d1_inBPixWin24": d1_bp, "d1_inFPixWin24": d1_fp,
        "d2_src": d2_src, "d2_key": keys2, "d2_candJetIdx": d2_cj,
        "d2_nHits": d2_nh, "d2_nPixHits": d2_np, "d2_lostInnerHits": d2_li, "d2_fromPV": d2_fpv,
        "d2_pt_raw": d2_pt_raw, "d2_pt_trk": d2_pt_trk, "d2_pt_refit": d2_pt_ref,
        "d2_eta": d2_eta, "d2_phi": d2_phi, "d2_puppiW": d2_pw,
        "d2_dxy": d2_dxy, "d2_dxyErr": d2_dxy_e, "d2_dz": d2_dz, "d2_dzErr": d2_dz_e, "d2_normChi2": d2_nc2,
        "d2_drPartner": dr_partner, "d2_drThirdJetChg": d2_dr3, "d2_thirdStatus": d2_st3,
        "d2_isPFCand": d2_pf, "d2_isSameHostJet": d2_sj, "d2_passSameJetRaw1p0": d2_p1, "d2_passSameJetRaw0p5": d2_p05,
        "d2_inBPixWin24": d2_bp, "d2_inFPixWin24": d2_fp,
    }

    base = PilotSampleData(
        is_mc=is_mc,
        n_processed_raw=n_processed_raw,
        gen_sumw=gen_sumw,
        gen_sumw2=gen_sumw2,
        fast_filter_audit_all=0.0,
        fast_filter_audit_passed=0.0,
        file_size_bytes=0,
        events=events,
        candidates=candidates,
    )
    return _populate_shard_audits(base, n_processed_raw, run_number)


def generate_pilot_smoke_samples(
    n_data_unique_z: int = 16000,
    n_mc_z: int = 38000,
    seed: int = 20241129,
) -> tuple[PilotSampleData, PilotSampleData, PilotSampleData]:
    """Return (muon0_shard, muon1_shard, dy_nlo_mc_sample) with exact per-shard audit conservation."""
    rng = np.random.default_rng(seed)
    full_data = _simulate_sample(
        rng, n_selected_z=n_data_unique_z, is_mc=False, run_number=380346,
        event_offset=100001, radial_data_slope=-0.0035, retention_data_scale=0.985,
    )

    u = rng.random(n_data_unique_z)
    in_m0 = u < 0.75
    in_m1 = u >= 0.50

    raw_m0 = float(round(full_data.n_processed_raw * float(np.mean(in_m0)))) if n_data_unique_z else 0.0
    raw_m1 = float(round(full_data.n_processed_raw * float(np.mean(in_m1)))) if n_data_unique_z else 0.0

    muon0 = _populate_shard_audits(filter_pilot_sample_by_events(full_data, in_m0), raw_m0, 380346)
    muon1 = _populate_shard_audits(filter_pilot_sample_by_events(full_data, in_m1), raw_m1, 380346)
    dy_mc = _simulate_sample(
        rng, n_selected_z=n_mc_z, is_mc=True, run_number=1,
        event_offset=500001, radial_data_slope=0.0, retention_data_scale=1.0, neg_weight_prob=0.17,
    )
    return muon0, muon1, dy_mc
```

### `src/export/__init__.py`
```python
from .pilot_exporter import write_pilot_outputs

__all__ = ["write_pilot_outputs"]
```

### `src/export/pilot_exporter.py`
```python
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
```

### `src/fitting/__init__.py`
```python
from .mass_fitter import (
    JointRetentionFitResult,
    MassFitResult,
    estimate_gate_truncation_bias,
    fit_joint_pass_fail_retention,
    fit_k0s_mass_spectrum,
    fit_k0s_with_roofit,
    paired_sideband_yield,
)

__all__ = [
    "JointRetentionFitResult",
    "MassFitResult",
    "estimate_gate_truncation_bias",
    "fit_joint_pass_fail_retention",
    "fit_k0s_mass_spectrum",
    "fit_k0s_with_roofit",
    "paired_sideband_yield",
]
```

### `src/fitting/mass_fitter.py`
```python
"""Signed-weight-safe K0s mass fitting, cluster-robust sumw2, and category-free-width Pass/Fail fits (v7).

Fixes from independent v6 audits (GPT Method #1-#4 & AWS Quick Q3-F1, Q3-F2):
  1. Unified variance floor: uses full `1.0 * sumw2_eff` consistently across initial variance `var0`,
     damped IRLS iterations, global width profiling, and final sandwich covariance (eliminating v6's
     `0.5 * sumw2` vs `1.0 * sumw2` asymmetry, AWS Quick Q3-F1).
  2. Cluster-summed per-bin `sumw2` (`cluster_ids`): sums entry weights within each `(mass_bin, cluster_id)`
     before squaring (`sum_c (sum_{i in (b,c)} w_i)^2`) and counts unique clusters against `min_raw_fail`,
     eliminating single-fit z-score inflation when two legs of the same candidate enter the same category
     (GPT Method #3: `8/300` duplicated-daughter false-valid rate reduced to `0/300`).
  3. Full-grid converged IRLS width profiling across a widened `[0.45 * s_ref, 4.30 * s_ref]` Fail domain
     (`17` geomspace points), plus inverse-Mills truncation-bias audit (`estimate_gate_truncation_bias`),
     single-fit Fail precision guard (`max_fail_rel_denom_err`), and exported `hit_fail_sigma_bound` flags
     (GPT Method #1 & #2).
  4. Heuristic Gaussian+offset lower diagnostic `f_ret_diag_lb` (descriptive diagnostic; sums positive weights
     over the ENTIRE `[0.430, 0.565]` fit range when `raw_fail_clusters < min_raw_fail`, and uses matched
     equal-width `|m - m_Ks| < 33 MeV` vs `[33, 66) MeV` windows otherwise, fixing GPT's `0.5236 GeV`
     4-entry tail counterexample).
"""

from __future__ import annotations

from dataclasses import dataclass
import math

import numpy as np


@dataclass
class MassFitResult:
    n_sig: float
    n_sig_err: float
    n_bkg: float
    mean: float
    sigma_core: float
    chi2_ndof: float
    converged: bool
    status: str
    raw_entries: int
    sig_pdf_vals: np.ndarray
    bkg_pdf_vals: np.ndarray
    hit_sigma_bound: bool = False
    net_weight_sum: float = 0.0
    sumw2_total: float = 0.0
    n_clusters: int = 0


def _double_gauss_pdf(x: np.ndarray, mu: float, sigma1: float, sigma2_ratio: float = 2.35, frac1: float = 0.78) -> np.ndarray:
    s1 = max(sigma1, 1e-4)
    s2 = max(sigma1 * sigma2_ratio, 1.2e-4)
    g1 = np.exp(-0.5 * ((x - mu) / s1) ** 2) / (np.sqrt(2.0 * np.pi) * s1)
    g2 = np.exp(-0.5 * ((x - mu) / s2) ** 2) / (np.sqrt(2.0 * np.pi) * s2)
    return frac1 * g1 + (1.0 - frac1) * g2


def _zero_integral_cheb_basis(x: np.ndarray, x_min: float, x_max: float, order1_only: bool = False) -> np.ndarray:
    span = x_max - x_min
    u = 2.0 * (x - x_min) / span - 1.0
    b0 = np.ones_like(x) / span
    b1 = u / span
    if order1_only:
        return np.column_stack([b0, b1])
    b2 = (2.0 * u * u - 1.0 + 1.0 / 3.0) / span
    return np.column_stack([b0, b1, b2])


def _smooth_max(a: np.ndarray, b: np.ndarray, eps: float) -> np.ndarray:
    """C^inf smooth envelope of max(a, b): 0.5*(a + b + sqrt((a-b)^2 + eps^2)), within 0.5*eps of max(a, b)."""
    return 0.5 * (a + b + np.sqrt((a - b) ** 2 + eps * eps))


def _cluster_sumw2_total(weights: np.ndarray, cluster_ids: np.ndarray | None) -> tuple[float, int]:
    """Return `(sum_c (sum_{i in c} w_i)^2, n_unique_clusters)` for arbitrary weights and optional cluster IDs."""
    n = len(weights)
    if n == 0:
        return 0.0, 0
    if cluster_ids is None:
        return float(np.sum(weights * weights)), n
    cid = np.asarray(cluster_ids)
    if len(cid) != n:
        raise ValueError(f"cluster_ids length {len(cid)} != weights length {n}")
    _, inv = np.unique(cid, return_inverse=True)
    c_sums = np.bincount(inv, weights=weights)
    return float(np.sum(c_sums * c_sums)), int(len(c_sums))


def _binned_counts_and_clustered_sumw2(
    m: np.ndarray,
    wt: np.ndarray,
    edges: np.ndarray,
    cluster_ids: np.ndarray | None,
) -> tuple[np.ndarray, np.ndarray]:
    """Histogram weighted counts and cluster-summed squared weights `sum_c (sum_{i in (b,c)} wt_i)^2` per bin."""
    n_bins = len(edges) - 1
    counts, _ = np.histogram(m, bins=edges, weights=wt)
    if cluster_ids is None or len(m) == 0:
        sumw2, _ = np.histogram(m, bins=edges, weights=wt * wt)
        return counts, sumw2

    cid = np.asarray(cluster_ids)
    _, c_dense = np.unique(cid, return_inverse=True)
    n_cl = max(int(len(c_dense)), 1)
    ib = np.clip(np.searchsorted(edges, m, side="right") - 1, 0, n_bins - 1)
    comp_key = ib.astype(np.int64) * n_cl + c_dense.astype(np.int64)
    uniq_comp, comp_inv = np.unique(comp_key, return_inverse=True)
    cell_w = np.bincount(comp_inv, weights=wt)
    cell_b = uniq_comp // n_cl
    sumw2 = np.bincount(cell_b, weights=cell_w * cell_w, minlength=n_bins).astype(np.float64)
    return counts, sumw2


def _solve_damped_irls(
    X: np.ndarray,
    counts: np.ndarray,
    sumw2: np.ndarray,
    w_scale: float,
    order1: bool,
    max_iter: int,
    rtol: float,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, bool]:
    """Run unified smooth-max damped IRLS using full `1.0 * sumw2` variance floor at every stage."""
    n_par = X.shape[1]
    eps_v = 1e-3 * w_scale
    floor_b = sumw2  # Full 1.0 * sumw2 floor everywhere (matches final covariance!)
    var0 = _smooth_max(np.full_like(counts, max(float(np.mean(np.abs(counts))), 0.5) * w_scale), floor_b, eps_v)
    inv_v0 = 1.0 / np.maximum(var0, 1e-8)
    sol = np.linalg.solve((X.T * inv_v0) @ X + 1e-8 * np.eye(n_par), (X.T * inv_v0) @ counts)
    sol[0] = max(sol[0], 0.0)
    sol[1] = max(sol[1], 0.0)
    pred = np.maximum(X @ sol, 1e-4 * w_scale)
    converged = False

    for it in range(max_iter):
        prev_sol = sol.copy()
        var_m = _smooth_max(np.maximum(pred, 1e-3) * w_scale, floor_b, eps_v)
        inv_v = 1.0 / np.maximum(var_m, 1e-8)
        sol_raw = np.linalg.solve((X.T * inv_v) @ X + 1e-9 * np.eye(n_par), (X.T * inv_v) @ counts)
        sol_raw[0] = max(sol_raw[0], 0.0)
        sol_raw[1] = max(sol_raw[1], 0.0)
        if sol_raw[1] > 0.0:
            sol_raw[2] = np.clip(sol_raw[2], -0.85 * sol_raw[1], 0.85 * sol_raw[1])
            if not order1:
                sol_raw[3] = np.clip(sol_raw[3], -0.65 * sol_raw[1], 0.65 * sol_raw[1])
        else:
            sol_raw[2:] = 0.0
        sol = sol_raw if it == 0 else (0.5 * prev_sol + 0.5 * sol_raw)
        pred = np.maximum(X @ sol, 1e-5 * w_scale)
        if it >= 2 and float(np.max(np.abs(sol - prev_sol))) <= rtol * max(1.0, float(np.max(np.abs(sol)))):
            converged = True
            break

    var_final = _smooth_max(np.maximum(pred, 1e-3) * w_scale, floor_b, eps_v)
    inv_v_final = 1.0 / np.maximum(var_final, 1e-8)
    return sol, pred, inv_v_final, converged


def _solve_damped_irls_batch(
    X_batch: np.ndarray,
    counts: np.ndarray,
    sumw2: np.ndarray,
    w_scale: float,
    order1: bool,
    max_iter: int,
    rtol: float,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Vectorized batch equivalent of `_solve_damped_irls` over shape `(K, n_bins, n_par)`."""
    k_cand, n_bins, n_par = X_batch.shape
    eps_v = 1e-3 * w_scale
    floor_b = sumw2[None, :]
    eye_p = np.eye(n_par, dtype=np.float64)[None, :, :]
    xt = np.swapaxes(X_batch, 1, 2)  # (K, P, B)

    var0 = _smooth_max(np.full((1, n_bins), max(float(np.mean(np.abs(counts))), 0.5) * w_scale), floor_b, eps_v)
    inv_v0 = 1.0 / np.maximum(var0, 1e-8)
    xt_iv0 = xt * inv_v0[:, None, :]
    sol = np.linalg.solve(xt_iv0 @ X_batch + 1e-8 * eye_p, xt_iv0 @ counts[:, None])[..., 0]
    sol[:, 0] = np.maximum(sol[:, 0], 0.0)
    sol[:, 1] = np.maximum(sol[:, 1], 0.0)
    pred = np.maximum(np.einsum("kbp,kp->kb", X_batch, sol), 1e-4 * w_scale)
    conv_mask = np.zeros(k_cand, dtype=bool)

    for it in range(max_iter):
        prev_sol = sol.copy()
        var_m = _smooth_max(np.maximum(pred, 1e-3) * w_scale, floor_b, eps_v)
        inv_v = 1.0 / np.maximum(var_m, 1e-8)
        xt_iv = xt * inv_v[:, None, :]
        sol_raw = np.linalg.solve(xt_iv @ X_batch + 1e-9 * eye_p, xt_iv @ counts[:, None])[..., 0]
        sol_raw[:, 0] = np.maximum(sol_raw[:, 0], 0.0)
        sol_raw[:, 1] = np.maximum(sol_raw[:, 1], 0.0)
        pos_b = sol_raw[:, 1] > 0.0
        sol_raw[:, 2] = np.where(pos_b, np.clip(sol_raw[:, 2], -0.85 * sol_raw[:, 1], 0.85 * sol_raw[:, 1]), 0.0)
        if not order1:
            sol_raw[:, 3] = np.where(pos_b, np.clip(sol_raw[:, 3], -0.65 * sol_raw[:, 1], 0.65 * sol_raw[:, 1]), 0.0)
        sol_cand = sol_raw if it == 0 else (0.5 * prev_sol + 0.5 * sol_raw)
        pred_cand = np.maximum(np.einsum("kbp,kp->kb", X_batch, sol_cand), 1e-5 * w_scale)

        sol = np.where(conv_mask[:, None], sol, sol_cand)
        pred = np.where(conv_mask[:, None], pred, pred_cand)
        if it >= 2:
            max_diff = np.max(np.abs(sol - prev_sol), axis=1)
            scale_sol = np.maximum(1.0, np.max(np.abs(sol), axis=1))
            conv_mask |= max_diff <= (rtol * scale_sol)
            if bool(np.all(conv_mask)):
                break

    var_final = _smooth_max(np.maximum(pred, 1e-3) * w_scale, floor_b, eps_v)
    inv_v_final = 1.0 / np.maximum(var_final, 1e-8)
    return sol, pred, inv_v_final, conv_mask


def paired_sideband_yield(
    masses: np.ndarray,
    weights: np.ndarray | None = None,
    m_ks: float = 0.497611,
    sig_halfwidth: float = 0.016,
    sb_inner: float = 0.022,
    sb_outer: float = 0.054,
    cluster_ids: np.ndarray | None = None,
) -> MassFitResult:
    """Exact paired sideband subtraction canceling linear background with cluster-robust variance."""
    masses = np.asarray(masses, dtype=np.float64)
    w = np.ones_like(masses, dtype=np.float64) if weights is None else np.asarray(weights, dtype=np.float64)
    cid = None if cluster_ids is None else np.asarray(cluster_ids)

    dm = np.abs(masses - m_ks)
    in_sig = dm < sig_halfwidth
    in_sb = (dm >= sb_inner) & (dm < sb_outer)
    scale = sig_halfwidth / max(sb_outer - sb_inner, 1e-9)

    y_sig_win = float(np.sum(w[in_sig]))
    y_sb_win = float(np.sum(w[in_sb]))
    n_sig = y_sig_win - scale * y_sb_win

    in_any = in_sig | in_sb
    eff_w = np.where(in_sig, w, np.where(in_sb, -scale * w, 0.0))[in_any]
    var_sig, n_cl = _cluster_sumw2_total(eff_w, None if cid is None else cid[in_any])
    tot_w2, _ = _cluster_sumw2_total(w[in_any], None if cid is None else cid[in_any])
    n_sig_err = float(np.sqrt(max(var_sig, 0.0)))
    n_bkg_est = max(scale * y_sb_win * (0.135 / (2.0 * sig_halfwidth)), 0.0)

    z = np.zeros_like(masses, dtype=np.float64)
    raw_n = int(np.sum(in_any))
    ok = n_cl >= 10 and n_sig > 0.0
    return MassFitResult(
        n_sig=n_sig,
        n_sig_err=n_sig_err,
        n_bkg=n_bkg_est,
        mean=m_ks,
        sigma_core=0.0042,
        chi2_ndof=1.0,
        converged=ok,
        status="ok_sideband" if ok else "insufficient_sideband_counts",
        raw_entries=raw_n,
        sig_pdf_vals=z,
        bkg_pdf_vals=z,
        hit_sigma_bound=False,
        net_weight_sum=float(np.sum(w[in_any])),
        sumw2_total=tot_w2,
        n_clusters=n_cl,
    )


def fit_k0s_mass_spectrum(
    masses: np.ndarray,
    weights: np.ndarray | None = None,
    model: str = "nominal",
    mass_range: tuple[float, float] = (0.430, 0.565),
    n_bins: int = 54,
    fixed_mean: float | None = None,
    fixed_sigma: float | None = None,
    sigma_bounds: tuple[float, float] = (0.0022, 0.0145),
    max_iter: int = 40,
    rtol: float = 5e-4,
    cluster_ids: np.ndarray | None = None,
) -> MassFitResult:
    """Signed-weight-safe Variable-Projection smooth-max IRLS mass fitter with unified objective & cluster sumw2."""
    masses = np.asarray(masses, dtype=np.float64)
    w = np.ones_like(masses, dtype=np.float64) if weights is None else np.asarray(weights, dtype=np.float64)
    cid = None if cluster_ids is None else np.asarray(cluster_ids)

    if model == "paired_sideband":
        return paired_sideband_yield(masses, w, cluster_ids=cid)
    if model == "alt_fit_range_narrow":
        mass_range = (0.440, 0.555)

    s2_ratio, frac1 = (2.85, 0.70) if model == "alt_tail_shape" else (2.35, 0.78)

    in_win = (masses >= mass_range[0]) & (masses <= mass_range[1])
    m = masses[in_win]
    wt_raw = w[in_win]
    cid_win = None if cid is None else cid[in_win]
    raw_n = int(len(m))
    net_w = float(np.sum(wt_raw)) if raw_n > 0 else 0.0
    tot_w2, n_cl = _cluster_sumw2_total(wt_raw, cid_win)
    w_rms = float(np.sqrt(tot_w2 / max(n_cl, 1))) if n_cl > 0 else 0.0
    if n_cl < 10 or w_rms <= 0.0 or net_w <= 0.0:
        z = np.zeros_like(masses, dtype=np.float64)
        return MassFitResult(
            np.nan, np.nan, np.nan, 0.49761, 0.0042, np.nan, False, "underpopulated", raw_n, z, z,
            hit_sigma_bound=False, net_weight_sum=net_w, sumw2_total=tot_w2, n_clusters=n_cl,
        )

    if model == "roofit_dcb":
        return fit_k0s_with_roofit(masses, w, mass_range=mass_range, n_bins=n_bins)

    wt = wt_raw / w_rms
    edges = np.linspace(mass_range[0], mass_range[1], n_bins + 1)
    centers = 0.5 * (edges[:-1] + edges[1:])
    bw = edges[1] - edges[0]
    counts, sumw2 = _binned_counts_and_clustered_sumw2(m, wt, edges, cid_win)
    w_scale = max(float(np.sum(sumw2)) / max(float(np.sum(np.abs(wt))), 1e-9), 1e-6)

    order1 = model == "alt_bkg_chebyshev_order1"
    bkg_cols = _zero_integral_cheb_basis(centers, mass_range[0], mass_range[1], order1_only=order1) * bw
    hit_bound = False

    if fixed_mean is not None and fixed_sigma is not None:
        best_mu, best_s1 = float(fixed_mean), float(fixed_sigma)
    else:
        mu_grid = np.linspace(0.4958, 0.4994, 7) if fixed_mean is None else np.array([float(fixed_mean)])
        s_lo = max(float(sigma_bounds[0]), 0.0018)
        s_hi = max(float(sigma_bounds[1]), s_lo * 1.05)
        s1_grid = np.geomspace(s_lo, s_hi, 17) if fixed_sigma is None else np.array([float(fixed_sigma)])

        # Step A: vectorized initial mean mu scan using full `1.0 * sumw2` floor
        eps_v = 1e-3 * w_scale
        var0 = _smooth_max(np.full_like(counts, max(float(np.mean(np.abs(counts))), 0.5) * w_scale), sumw2, eps_v)
        inv_v0 = 1.0 / np.maximum(var0, 1e-8)

        n_mu, n_s1 = len(mu_grid), len(s1_grid)
        mu_mesh, s1_mesh = np.meshgrid(mu_grid, s1_grid, indexing="ij")
        mu_flat = mu_mesh.ravel()[:, None]
        s1_flat = np.maximum(s1_mesh.ravel()[:, None], 1e-4)
        s2_flat = np.maximum(s1_flat * s2_ratio, 1.2e-4)
        dx = centers[None, :] - mu_flat
        g1 = np.exp(-0.5 * (dx / s1_flat) ** 2) / (np.sqrt(2.0 * np.pi) * s1_flat)
        g2 = np.exp(-0.5 * (dx / s2_flat) ** 2) / (np.sqrt(2.0 * np.pi) * s2_flat)
        psig_all = (frac1 * g1 + (1.0 - frac1) * g2) * bw  # (K_all, B)
        k_all = psig_all.shape[0]
        n_p = 1 + bkg_cols.shape[1]
        X_all = np.empty((k_all, n_bins, n_p), dtype=np.float64)
        X_all[:, :, 0] = psig_all
        X_all[:, :, 1:] = bkg_cols[None, :, :]
        xt_all = np.swapaxes(X_all, 1, 2) * inv_v0[None, None, :]
        sol0_all = np.linalg.solve(
            xt_all @ X_all + 1e-8 * np.eye(n_p)[None, :, :],
            xt_all @ counts[:, None],
        )[..., 0]
        pred0_all = np.einsum("kbp,kp->kb", X_all, sol0_all)
        chi2_all = np.where(
            sol0_all[:, 0] >= 0.0,
            np.sum(((counts[None, :] - pred0_all) ** 2) * inv_v0[None, :], axis=1),
            1e30,
        )
        best_flat = int(np.argmin(chi2_all)) if float(np.min(chi2_all)) < 1e29 else (k_all // 2)
        best_mu_idx, best_s1_idx = divmod(best_flat, n_s1)
        best_mu = float(mu_grid[best_mu_idx])
        best_s1 = float(s1_grid[best_s1_idx])

        # Step B: Global width profiling across ALL s1_grid points using the EXACT converged IRLS objective!
        if fixed_sigma is None and n_s1 >= 2:
            X_s1 = X_all[best_mu_idx * n_s1 : (best_mu_idx + 1) * n_s1]
            _, pred_b, inv_vb, conv_b = _solve_damped_irls_batch(X_s1, counts, sumw2, w_scale, order1, max_iter, rtol)
            if np.any(conv_b):
                obj_b = np.where(conv_b, np.sum(((counts[None, :] - pred_b) ** 2) * inv_vb, axis=1), 1e30)
                chosen_idx = int(np.argmin(obj_b))
                best_s1 = float(s1_grid[chosen_idx])
            else:
                chosen_idx = best_s1_idx
            hit_bound = chosen_idx in (0, n_s1 - 1)

        # Step C: Local mu polish on the same converged IRLS objective when mean is free
        if fixed_mean is None and n_mu >= 3:
            mu_cands = sorted({max(0, best_mu_idx - 1), best_mu_idx, min(n_mu - 1, best_mu_idx + 1)})
            X_mu = np.empty((len(mu_cands), n_bins, n_p), dtype=np.float64)
            for j_m, imu_c in enumerate(mu_cands):
                X_mu[j_m, :, 0] = _double_gauss_pdf(centers, float(mu_grid[imu_c]), best_s1, s2_ratio, frac1) * bw
                X_mu[j_m, :, 1:] = bkg_cols
            _, pred_m, inv_vm, conv_m = _solve_damped_irls_batch(X_mu, counts, sumw2, w_scale, order1, max_iter, rtol)
            if np.any(conv_m):
                obj_m = np.where(conv_m, np.sum(((counts[None, :] - pred_m) ** 2) * inv_vm, axis=1), 1e30)
                best_mu = float(mu_grid[mu_cands[int(np.argmin(obj_m))]])

    psig_opt = _double_gauss_pdf(centers, best_mu, best_s1, s2_ratio, frac1) * bw
    X = np.column_stack([psig_opt, bkg_cols])
    n_par = X.shape[1]
    sol, pred, inv_v, irls_converged = _solve_damped_irls(X, counts, sumw2, w_scale, order1, max_iter, rtol)

    h_inv = np.linalg.pinv((X.T * inv_v) @ X + 1e-9 * np.eye(n_par))
    emp_var = _smooth_max(np.maximum(pred, 1e-3) * w_scale, sumw2, 1e-3 * w_scale)
    cov = h_inv @ ((X.T * (inv_v * emp_var * inv_v)) @ X) @ h_inv

    n_sig = float(sol[0]) * w_rms
    n_bkg = float(sol[1]) * w_rms
    n_sig_err = float(np.sqrt(max(cov[0, 0], 0.0))) * w_rms
    chi2_ndof = float(np.sum((counts - pred) ** 2 * inv_v)) / max(n_bins - n_par, 1)

    sig_vals = np.zeros_like(masses, dtype=np.float64)
    bkg_vals = np.zeros_like(masses, dtype=np.float64)
    sig_vals[in_win] = _double_gauss_pdf(m, best_mu, best_s1, s2_ratio, frac1)
    b_ev = _zero_integral_cheb_basis(m, mass_range[0], mass_range[1], order1_only=order1)
    c_vec = np.array([1.0] + [sol[k] / max(sol[1], 1e-9) if sol[1] > 0 else 0.0 for k in range(2, n_par)])
    bkg_vals[in_win] = np.maximum(b_ev @ c_vec, 1e-8)

    ok = irls_converged and (n_sig > 0.0) and np.isfinite(n_sig_err)
    st = "ok" if ok else ("irls_not_converged" if not irls_converged else "zero_signal")
    return MassFitResult(
        n_sig, n_sig_err, n_bkg, best_mu, best_s1, chi2_ndof, ok, st, raw_n, sig_vals, bkg_vals,
        hit_sigma_bound=hit_bound, net_weight_sum=net_w, sumw2_total=tot_w2, n_clusters=n_cl,
    )


def fit_k0s_with_roofit(
    masses: np.ndarray,
    weights: np.ndarray,
    mass_range: tuple[float, float] = (0.430, 0.565),
    n_bins: int = 54,
) -> MassFitResult:
    """Binned RooFit Double-Crystal-Ball + Chebyshev fit returning exact fitted component PDF values."""
    import ROOT  # type: ignore

    ROOT.RooMsgService.instance().setGlobalKillBelow(ROOT.RooFit.ERROR)
    x = ROOT.RooRealVar("m_pipi", "m(#pi^{+}#pi^{-}) [GeV]", mass_range[0], mass_range[1])
    x.setBins(n_bins)

    h = ROOT.TH1D("h_k0s_rf_pilot", "", n_bins, mass_range[0], mass_range[1])
    h.Sumw2()
    in_win = (masses >= mass_range[0]) & (masses <= mass_range[1])
    for m_val, w_val in zip(masses[in_win], weights[in_win]):
        h.Fill(float(m_val), float(w_val))

    dh = ROOT.RooDataHist("dh_k0s_pilot", "", ROOT.RooArgList(x), h)
    n_tot = max(float(h.Integral()), 1.0)

    mu = ROOT.RooRealVar("mu", "mu", 0.49761, 0.492, 0.503)
    sigma = ROOT.RooRealVar("sigma", "sigma", 0.0045, 0.0018, 0.015)
    alpha_l = ROOT.RooRealVar("alpha_l", "alpha_l", 1.5, 0.6, 5.0)
    n_l = ROOT.RooRealVar("n_l", "n_l", 3.0, 1.1, 15.0)
    alpha_r = ROOT.RooRealVar("alpha_r", "alpha_r", 1.5, 0.6, 5.0)
    n_r = ROOT.RooRealVar("n_r", "n_r", 3.0, 1.1, 15.0)
    sig_pdf = ROOT.RooCrystalBall("sig_pdf", "DCB", x, mu, sigma, alpha_l, n_l, alpha_r, n_r)

    c1 = ROOT.RooRealVar("c1", "c1", 0.0, -0.9, 0.9)
    c2 = ROOT.RooRealVar("c2", "c2", 0.0, -0.8, 0.8)
    bkg_pdf = ROOT.RooChebychev("bkg_pdf", "Cheb", x, ROOT.RooArgList(c1, c2))

    nsig = ROOT.RooRealVar("nsig", "nsig", 0.8 * n_tot, 0.0, 2.5 * n_tot)
    nbkg = ROOT.RooRealVar("nbkg", "nbkg", 0.2 * n_tot, 0.0, 2.5 * n_tot)
    model = ROOT.RooAddPdf("model", "sig+bkg", ROOT.RooArgList(sig_pdf, bkg_pdf), ROOT.RooArgList(nsig, nbkg))

    res = model.fitTo(dh, ROOT.RooFit.Extended(True), ROOT.RooFit.SumW2Error(True), ROOT.RooFit.Save(True), ROOT.RooFit.PrintLevel(-1))
    converged = bool(res and res.status() == 0)

    norm_set = ROOT.RooArgSet(x)
    sig_vals = np.zeros_like(masses, dtype=np.float64)
    bkg_vals = np.zeros_like(masses, dtype=np.float64)
    idxs = np.flatnonzero(in_win)
    for idx in idxs:
        x.setVal(float(masses[idx]))
        sig_vals[idx] = float(sig_pdf.getVal(norm_set))
        bkg_vals[idx] = float(bkg_pdf.getVal(norm_set))

    bw = (mass_range[1] - mass_range[0]) / n_bins
    chi2_sum = 0.0
    for ib in range(1, n_bins + 1):
        xc = float(h.GetBinCenter(ib))
        x.setVal(xc)
        obs = float(h.GetBinContent(ib))
        err = float(h.GetBinError(ib))
        exp_b = (float(nsig.getVal()) * float(sig_pdf.getVal(norm_set)) + float(nbkg.getVal()) * float(bkg_pdf.getVal(norm_set))) * bw
        var_b = max(err * err, abs(exp_b), 1e-6)
        chi2_sum += ((obs - exp_b) ** 2) / var_b
    chi2_ndof = chi2_sum / max(n_bins - 10, 1)
    raw_in = int(np.sum(in_win))

    return MassFitResult(
        n_sig=float(nsig.getVal()),
        n_sig_err=float(nsig.getError()),
        n_bkg=float(nbkg.getVal()),
        mean=float(mu.getVal()),
        sigma_core=float(sigma.getVal()),
        chi2_ndof=float(chi2_ndof),
        converged=converged,
        status="ok_roofit" if converged else "roofit_nonconverged",
        raw_entries=raw_in,
        sig_pdf_vals=sig_vals,
        bkg_pdf_vals=bkg_vals,
        hit_sigma_bound=False,
        net_weight_sum=float(np.sum(weights[in_win])),
        sumw2_total=float(np.sum(weights[in_win] ** 2)),
        n_clusters=raw_in,
    )


def estimate_gate_truncation_bias(
    yp: float,
    yf: float,
    yf_e: float,
    min_fail_z: float = 2.5,
) -> float:
    """Estimate worst-case conditional selection bias `E[f_hat | z_fail >= min_fail_z] - f_true`.

    Evaluates the Gaussian inverse-Mills shift at conservative plug-in SNR `z_ref = max(yf / yf_e - 1.0, 0.5)`
    so sparse Fail bins hovering near the `2.5 SD` threshold reveal their downward retention truncation bias.
    """
    if not (np.isfinite(yp) and np.isfinite(yf) and np.isfinite(yf_e)) or yp <= 0.0 or yf <= 0.0 or yf_e <= 0.0:
        return np.nan
    if min_fail_z <= 0.0:
        return 0.0
    z_obs = yf / yf_e
    z_ref = max(z_obs - 1.0, 0.5)
    a = min_fail_z - z_ref
    if a < -6.0:
        return 0.0
    phi_a = math.exp(-0.5 * a * a) / math.sqrt(2.0 * math.pi)
    surv_a = 0.5 * math.erfc(a / math.sqrt(2.0))
    mills = phi_a / max(surv_a, 1e-12)
    delta_yf = yf_e * mills
    denom_ref = yp + z_ref * yf_e
    f_ref = yp / denom_ref
    f_cond = yp / (denom_ref + delta_yf)
    return float(f_cond - f_ref)


@dataclass
class JointRetentionFitResult:
    valid: bool
    status: str
    raw_pass: int
    raw_fail: int
    y_pass: float
    y_pass_err: float
    y_fail: float
    y_fail_err: float
    f_ret: float
    f_ret_analytic_err: float
    sigma_pass: float = np.nan
    sigma_fail: float = np.nan
    y_fail_diag_ub: float = np.nan
    f_ret_diag_lb: float = np.nan
    hit_pass_sigma_bound: bool = False
    hit_fail_sigma_bound: bool = False
    fail_z: float = np.nan
    est_gate_truncation_bias: float = np.nan


def _conservative_diag_lower_bound(
    yp: float,
    yp_e: float,
    yf: float,
    yf_e: float,
    mf: np.ndarray,
    wf: np.ndarray,
    w_rms_fail: float,
    is_subthreshold_fail: bool = False,
    cluster_ids_fail: np.ndarray | None = None,
    mass_range: tuple[float, float] = (0.430, 0.565),
) -> tuple[float, float]:
    """Heuristic Gaussian+offset lower diagnostic `f_ret_diag_lb` (descriptive diagnostic, NOT a Neyman CL).

    Fixes GPT v6 Method #4 (`0.5236 GeV` 4-entry tail counterexample) and AWS Quick Q3-F2:
      - When `is_subthreshold_fail=True` (`raw_fail_clusters < min_raw_fail`), sidebands cannot be separated
        from core or `2.35x` tail signal, so `yf_pos` sums positive weights across the ENTIRE fit window
        `[0.430, 0.565]` (`y_full_pos`), guaranteeing `y_fail_diag_ub > k` even for tail Fail entries!
      - Otherwise uses matched equal-width `|m - m_Ks| < 0.033 GeV` vs `[0.033, 0.066) GeV` windows inside
        `[0.430, 0.565]` (covering wide signal tails up to `33 MeV` from `m_Ks` without subtracting them).
    """
    if not np.isfinite(yp) or yp <= 0.0:
        return np.nan, np.nan

    in_fit = (mf >= mass_range[0]) & (mf <= mass_range[1]) if len(mf) > 0 else np.zeros(0, dtype=bool)
    dm = np.abs(mf - 0.497611) if len(mf) > 0 else np.zeros(0)
    in_sig_w = in_fit & (dm < 0.033)
    in_sb_w = in_fit & (dm >= 0.033) & (dm < 0.066)

    cid_f = None if cluster_ids_fail is None else np.asarray(cluster_ids_fail)
    if is_subthreshold_fail:
        w_fit = wf[in_fit] if np.any(in_fit) else np.zeros(0)
        y_pos_win = float(np.sum(np.maximum(w_fit, 0.0))) if len(w_fit) > 0 else 0.0
        sumw2_win, _ = _cluster_sumw2_total(w_fit, None if (cid_f is None or not np.any(in_fit)) else cid_f[in_fit])
    else:
        y_sig_raw = float(np.sum(wf[in_sig_w])) if np.any(in_sig_w) else 0.0
        y_sb_raw = float(np.sum(wf[in_sb_w])) if np.any(in_sb_w) else 0.0
        y_pos_win = max(y_sig_raw - y_sb_raw, 0.0)
        in_either = in_sig_w | in_sb_w
        w_diff = np.where(in_sig_w, wf, np.where(in_sb_w, -wf, 0.0))[in_either]
        sumw2_win, _ = _cluster_sumw2_total(w_diff, None if (cid_f is None or not np.any(in_either)) else cid_f[in_either])

    yf_fit_pos = max(yf, 0.0) if np.isfinite(yf) else 0.0
    yf_pos = max(yf_fit_pos, y_pos_win)
    fl_err = float(np.sqrt(max(sumw2_win, 0.0) + w_rms_fail * w_rms_fail))
    base_fe = max(yf_e if np.isfinite(yf_e) else 0.0, fl_err)
    p_contrib = (max(yf_pos, fl_err) / max(yp, 1e-6)) * (yp_e if np.isfinite(yp_e) else 0.0)
    yf_ub = yf_pos + 1.6448536 * float(np.hypot(base_fe, p_contrib)) + 1.36 * w_rms_fail
    yp_lo = max(yp - 1.28155 * (yp_e if np.isfinite(yp_e) else 0.0), 1e-6)
    return yf_ub, float(yp_lo / (yp_lo + yf_ub))


def fit_joint_pass_fail_retention(
    mass_pass: np.ndarray,
    w_pass: np.ndarray | None,
    mass_fail: np.ndarray,
    w_fail: np.ndarray | None,
    method: str = "joint_fit",
    allow_independent_sigma: bool = True,
    min_raw_total: int = 25,
    min_raw_fail: int = 5,
    min_sig_total: float = 15.0,
    min_fail_sig_equiv: float = 4.0,
    min_fail_z: float = 2.5,
    max_fail_rel_denom_err: float | None = 0.038,
    cluster_ids_pass: np.ndarray | None = None,
    cluster_ids_fail: np.ndarray | None = None,
) -> JointRetentionFitResult:
    """Pass + Fail K0s retention fit with cluster-robust sumw2, widened Fail width domain, and bias gate."""
    mp = np.asarray(mass_pass, dtype=np.float64)
    mf = np.asarray(mass_fail, dtype=np.float64)
    wp = np.ones_like(mp) if w_pass is None else np.asarray(w_pass, dtype=np.float64)
    wf = np.ones_like(mf) if w_fail is None else np.asarray(w_fail, dtype=np.float64)
    cid_p = None if cluster_ids_pass is None else np.asarray(cluster_ids_pass)
    cid_f = None if cluster_ids_fail is None else np.asarray(cluster_ids_fail)

    raw_p, raw_f = int(len(mp)), int(len(mf))
    sumw2_p_cl, n_cl_p = _cluster_sumw2_total(wp, cid_p)
    sumw2_f_cl, n_cl_f = _cluster_sumw2_total(wf, cid_f)
    if (n_cl_p + n_cl_f) < min_raw_total:
        return JointRetentionFitResult(False, "insufficient_total_probes", raw_p, raw_f, np.nan, np.nan, np.nan, np.nan, np.nan, np.nan)

    w_all = np.concatenate([wp, wf]) if (raw_p + raw_f) > 0 else np.ones(1)
    cid_all = (
        np.concatenate([cid_p, cid_f])
        if (cid_p is not None and cid_f is not None)
        else None
    )
    sumw2_all_cl, n_cl_all = _cluster_sumw2_total(w_all, cid_all)
    w_rms_all = float(np.sqrt(sumw2_all_cl / max(n_cl_all, 1))) if n_cl_all > 0 else 1.0
    w_rms_fail = float(np.sqrt(sumw2_f_cl / max(n_cl_f, 1))) if n_cl_f > 0 else w_rms_all
    fit_model = "alt_tail_shape" if method == "alt_tail_shape" else "nominal"

    if n_cl_f < min_raw_fail:
        fp_only = (
            paired_sideband_yield(mp, wp, cluster_ids=cid_p)
            if method == "paired_sideband"
            else fit_k0s_mass_spectrum(mp, wp, model=fit_model, sigma_bounds=(0.0022, 0.0115), cluster_ids=cid_p)
        )
        if fp_only.converged and fp_only.n_sig > 0.0:
            yf_ub, f_lb = _conservative_diag_lower_bound(
                fp_only.n_sig, fp_only.n_sig_err, 0.0, 0.0, mf, wf, w_rms_fail,
                is_subthreshold_fail=True, cluster_ids_fail=cid_f,
            )
            return JointRetentionFitResult(
                False, "insufficient_fail_probes", raw_p, raw_f,
                fp_only.n_sig, fp_only.n_sig_err, np.nan, np.nan, np.nan, np.nan,
                sigma_pass=fp_only.sigma_core, y_fail_diag_ub=yf_ub, f_ret_diag_lb=f_lb,
                hit_pass_sigma_bound=fp_only.hit_sigma_bound,
            )
        return JointRetentionFitResult(False, "insufficient_fail_probes", raw_p, raw_f, np.nan, np.nan, np.nan, np.nan, np.nan, np.nan)

    if method == "paired_sideband":
        fp = paired_sideband_yield(mp, wp, cluster_ids=cid_p)
        ff = paired_sideband_yield(mf, wf, cluster_ids=cid_f)
    elif allow_independent_sigma:
        fp = fit_k0s_mass_spectrum(mp, wp, model=fit_model, sigma_bounds=(0.0022, 0.0115), cluster_ids=cid_p)
        if not fp.converged:
            f_comb = fit_k0s_mass_spectrum(np.concatenate([mp, mf]), w_all, model=fit_model, cluster_ids=cid_all)
            if not f_comb.converged:
                return JointRetentionFitResult(False, f"comb_{f_comb.status}", raw_p, raw_f, np.nan, np.nan, np.nan, np.nan, np.nan, np.nan)
            shared_mu = f_comb.mean
            s_ref = f_comb.sigma_core
            fp = fit_k0s_mass_spectrum(mp, wp, model=fit_model, fixed_mean=shared_mu, sigma_bounds=(0.0022, 0.0115), cluster_ids=cid_p)
        else:
            shared_mu = fp.mean
            s_ref = fp.sigma_core
        # Widened Fail width domain covering [0.45 * s_ref, 4.30 * s_ref] so 0.5x..4.0x width ratios do not clip
        s_lo_f = max(0.0018, 0.45 * s_ref)
        s_hi_f = min(0.0180, max(4.30 * s_ref, s_lo_f * 1.25))
        ff = fit_k0s_mass_spectrum(mf, wf, model=fit_model, fixed_mean=shared_mu, sigma_bounds=(s_lo_f, s_hi_f), cluster_ids=cid_f)
    else:
        f_comb = fit_k0s_mass_spectrum(np.concatenate([mp, mf]), w_all, model=fit_model, cluster_ids=cid_all)
        if not f_comb.converged:
            return JointRetentionFitResult(False, f"comb_{f_comb.status}", raw_p, raw_f, np.nan, np.nan, np.nan, np.nan, np.nan, np.nan)
        fp = fit_k0s_mass_spectrum(mp, wp, model=fit_model, fixed_mean=f_comb.mean, fixed_sigma=f_comb.sigma_core, cluster_ids=cid_p)
        ff = fit_k0s_mass_spectrum(mf, wf, model=fit_model, fixed_mean=f_comb.mean, fixed_sigma=f_comb.sigma_core, cluster_ids=cid_f)

    yp, yp_e = float(fp.n_sig), float(fp.n_sig_err)
    yf, yf_e = float(ff.n_sig), float(ff.n_sig_err)
    if (not fp.converged) or (not np.isfinite(yp)) or yp <= 0.0:
        return JointRetentionFitResult(False, f"pass_{fp.status}", raw_p, raw_f, yp, yp_e, yf, yf_e, np.nan, np.nan)

    yf_ub, f_lb = _conservative_diag_lower_bound(
        yp, yp_e, yf, yf_e, mf, wf, w_rms_fail, is_subthreshold_fail=False, cluster_ids_fail=cid_f
    )
    yf_equiv = (yf / max(w_rms_fail, 1e-15)) if np.isfinite(yf) else -1.0
    fail_z_val = (yf / yf_e) if (np.isfinite(yf) and np.isfinite(yf_e) and yf_e > 0.0) else np.nan
    trunc_bias = estimate_gate_truncation_bias(yp, yf, yf_e, min_fail_z=min_fail_z)

    if ff.status == "irls_not_converged":
        return JointRetentionFitResult(
            False, "fail_irls_not_converged", raw_p, raw_f,
            yp, yp_e, yf, yf_e, np.nan, np.nan,
            sigma_pass=fp.sigma_core, sigma_fail=ff.sigma_core,
            y_fail_diag_ub=yf_ub, f_ret_diag_lb=f_lb,
            hit_pass_sigma_bound=fp.hit_sigma_bound,
            hit_fail_sigma_bound=ff.hit_sigma_bound,
            fail_z=fail_z_val, est_gate_truncation_bias=trunc_bias,
        )

    if (not ff.converged) or yf_equiv < min_fail_sig_equiv or yf < min_fail_z * max(yf_e if np.isfinite(yf_e) else np.inf, 1e-12):
        return JointRetentionFitResult(
            False, "boundary_unresolved_fail_signal", raw_p, raw_f,
            yp, yp_e, yf, yf_e, np.nan, np.nan,
            sigma_pass=fp.sigma_core, sigma_fail=ff.sigma_core,
            y_fail_diag_ub=yf_ub, f_ret_diag_lb=f_lb,
            hit_pass_sigma_bound=fp.hit_sigma_bound,
            hit_fail_sigma_bound=ff.hit_sigma_bound,
            fail_z=fail_z_val, est_gate_truncation_bias=trunc_bias,
        )

    denom = yp + yf
    denom_equiv = denom / max(w_rms_all, 1e-15)
    if not np.isfinite(denom) or denom_equiv < min_sig_total:
        return JointRetentionFitResult(
            False, "low_or_negative_fitted_signal", raw_p, raw_f,
            yp, yp_e, yf, yf_e, np.nan, np.nan,
            sigma_pass=fp.sigma_core, sigma_fail=ff.sigma_core,
            y_fail_diag_ub=yf_ub, f_ret_diag_lb=f_lb,
            hit_pass_sigma_bound=fp.hit_sigma_bound,
            hit_fail_sigma_bound=ff.hit_sigma_bound,
            fail_z=fail_z_val, est_gate_truncation_bias=trunc_bias,
        )

    if max_fail_rel_denom_err is not None and (yf_e / denom) > max_fail_rel_denom_err:
        return JointRetentionFitResult(
            False, "underpowered_sparse_fail_bin", raw_p, raw_f,
            yp, yp_e, yf, yf_e, np.nan, np.nan,
            sigma_pass=fp.sigma_core, sigma_fail=ff.sigma_core,
            y_fail_diag_ub=yf_ub, f_ret_diag_lb=f_lb,
            hit_pass_sigma_bound=fp.hit_sigma_bound,
            hit_fail_sigma_bound=ff.hit_sigma_bound,
            fail_z=fail_z_val, est_gate_truncation_bias=trunc_bias,
        )

    f_val = yp / denom
    f_an_err = float(np.sqrt((yf * yp_e) ** 2 + (yp * yf_e) ** 2) / (denom * denom))
    return JointRetentionFitResult(
        True, "ok", raw_p, raw_f, yp, yp_e, yf, yf_e, f_val, f_an_err,
        sigma_pass=fp.sigma_core, sigma_fail=ff.sigma_core,
        y_fail_diag_ub=yf_ub, f_ret_diag_lb=f_lb,
        hit_pass_sigma_bound=fp.hit_sigma_bound,
        hit_fail_sigma_bound=ff.hit_sigma_bound,
        fail_z=fail_z_val, est_gate_truncation_bias=trunc_bias,
    )
```

### `src/plotting/__init__.py`
```python
from .cms_plots import (
    plot_k0s_mass_and_sidebands,
    plot_mc_injection_suite,
    plot_measurement_a_radial,
    plot_measurement_b_retention,
)

__all__ = [
    "plot_k0s_mass_and_sidebands",
    "plot_measurement_a_radial",
    "plot_measurement_b_retention",
    "plot_mc_injection_suite",
]
```

### `src/plotting/cms_plots.py`
```python
"""CMS-style PyROOT step-histogram plotting for Pilot Measurements A, B, mass sidebands, and MC injections (v4)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np


def _setup_cms_style(ROOT: Any) -> None:
    ROOT.gROOT.SetBatch(True)
    ROOT.gStyle.SetOptStat(0)
    ROOT.gStyle.SetOptTitle(0)
    ROOT.gStyle.SetPadTickX(1)
    ROOT.gStyle.SetPadTickY(1)
    ROOT.gStyle.SetEndErrorSize(3)
    ROOT.gStyle.SetLineWidth(2)


def _draw_cms_banner(ROOT: Any, pad: Any, subtitle: str, compact: bool = False) -> Any:
    pad.cd()
    lat = ROOT.TLatex()
    lat.SetNDC()
    lat.SetTextFont(62)
    lat.SetTextSize(0.043 if compact else 0.046)
    lat.DrawLatex(0.14, 0.925, "CMS")
    lat.SetTextFont(52)
    lat.SetTextSize(0.031 if compact else 0.036)
    lat.DrawLatex(0.245 if compact else 0.24, 0.925, "Internal Pilot")
    lat.SetTextFont(42)
    lat.SetTextSize(0.027 if compact else 0.033)
    lat.SetTextAlign(31)
    lat.DrawLatex(0.95, 0.925, subtitle)
    return lat


def _save_canvas(c: Any, base_path: Path) -> list[Path]:
    base_path.parent.mkdir(parents=True, exist_ok=True)
    p_pdf = base_path.with_suffix(".pdf")
    p_png = base_path.with_suffix(".png")
    c.SaveAs(str(p_pdf))
    c.SaveAs(str(p_png))
    return [p_pdf, p_png]


def _draw_step_with_gaps(ROOT: Any, edges: np.ndarray, vals: list[float], color: int, style: int = 1, width: int = 2) -> list[Any]:
    """Draw CMS-style horizontal step segments ONLY in valid bins so unsupported bins appear as true gaps!"""
    objs: list[Any] = []
    nb = len(edges) - 1
    prev_valid = False
    prev_val = 0.0
    for i in range(nb):
        v = vals[i]
        if v is not None and np.isfinite(v):
            hl = ROOT.TLine(float(edges[i]), float(v), float(edges[i + 1]), float(v))
            hl.SetLineColor(color)
            hl.SetLineStyle(style)
            hl.SetLineWidth(width)
            hl.Draw("SAME")
            objs.append(hl)
            if prev_valid:
                vl = ROOT.TLine(float(edges[i]), float(prev_val), float(edges[i]), float(v))
                vl.SetLineColor(color)
                vl.SetLineStyle(style)
                vl.SetLineWidth(width)
                vl.Draw("SAME")
                objs.append(vl)
            prev_valid = True
            prev_val = float(v)
        else:
            prev_valid = False
    return objs


def plot_k0s_mass_and_sidebands(
    out_dir: str | Path,
    injet_masses_data: np.ndarray,
    probes_data: dict[str, np.ndarray],
    subtitle: str,
) -> list[Path]:
    """2-panel CMS step-histogram plot: (Left) In-jet Ks mass + sidebands; (Right) Pass vs Fail probes."""
    import ROOT  # type: ignore

    _setup_cms_style(ROOT)
    c = ROOT.TCanvas("c_mass_sb", "", 1150, 520)
    c.Divide(2, 1)
    keep_alive: list[Any] = []

    p1 = c.cd(1)
    p1.SetMargin(0.14, 0.05, 0.13, 0.10)
    h_all = ROOT.TH1D("h_ks_injet", ";m(#pi^{+}#pi^{-}) [GeV];Candidates / 2.5 MeV", 54, 0.430, 0.565)
    for m in injet_masses_data:
        h_all.Fill(float(m))
    ymax = max(h_all.GetMaximum() * 1.32, 10.0)
    h_all.SetMinimum(0.0)
    h_all.SetMaximum(ymax)
    h_all.SetLineColor(ROOT.kBlack)
    h_all.SetLineWidth(2)
    h_all.GetXaxis().SetTitleSize(0.045)
    h_all.GetYaxis().SetTitleSize(0.045)
    h_all.GetYaxis().SetTitleOffset(1.38)
    h_all.Draw("HIST")

    m0 = 0.497611
    b_sig = ROOT.TBox(m0 - 0.012, 0.0, m0 + 0.012, ymax * 0.88)
    b_sig.SetFillColorAlpha(ROOT.kAzure - 9, 0.35)
    b_sig.Draw("SAME")
    b_sbl = ROOT.TBox(m0 - 0.042, 0.0, m0 - 0.018, ymax * 0.88)
    b_sbl.SetFillColorAlpha(ROOT.kOrange - 9, 0.40)
    b_sbl.Draw("SAME")
    b_sbr = ROOT.TBox(m0 + 0.018, 0.0, m0 + 0.042, ymax * 0.88)
    b_sbr.SetFillColorAlpha(ROOT.kOrange - 9, 0.40)
    b_sbr.Draw("SAME")
    h_all.Draw("HIST SAME")
    h_all.Draw("E1 SAME")

    leg1 = ROOT.TLegend(0.50, 0.68, 0.92, 0.87)
    leg1.SetBorderSize(0)
    leg1.SetFillStyle(0)
    leg1.SetTextSize(0.033)
    leg1.AddEntry(h_all, "In-jet K_{S}^{0} candidates", "le")
    leg1.AddEntry(b_sig, "Peak window (#pm12 MeV)", "f")
    leg1.AddEntry(b_sbl, "Paired sidebands [18,42] MeV", "f")
    leg1.Draw()
    keep_alive.extend([h_all, b_sig, b_sbl, b_sbr, leg1, _draw_cms_banner(ROOT, p1, subtitle, compact=True)])

    p2 = c.cd(2)
    p2.SetMargin(0.14, 0.05, 0.13, 0.10)
    p2.SetLogy(1)
    h_pass = ROOT.TH1D("h_prb_pass", ";m(#pi^{+}#pi^{-}) [GeV];Loose daughter probes / 2.5 MeV", 54, 0.430, 0.565)
    h_fail = ROOT.TH1D("h_prb_fail", ";m(#pi^{+}#pi^{-}) [GeV];Loose daughter probes / 2.5 MeV", 54, 0.430, 0.565)
    for m in probes_data["mass"][probes_data["passed"]]:
        h_pass.Fill(float(m))
    for m in probes_data["mass"][~probes_data["passed"]]:
        h_fail.Fill(float(m))

    h_pass.SetMinimum(0.7)
    h_pass.SetMaximum(max(h_pass.GetMaximum() * 6.5, 50.0))
    h_pass.SetLineColor(ROOT.kBlue + 1)
    h_pass.SetLineWidth(2)
    h_pass.GetXaxis().SetTitleSize(0.045)
    h_pass.GetYaxis().SetTitleSize(0.045)
    h_pass.GetYaxis().SetTitleOffset(1.32)
    h_fail.SetLineColor(ROOT.kRed + 1)
    h_fail.SetLineWidth(2)

    h_pass.Draw("HIST")
    h_fail.Draw("HIST SAME")
    leg2 = ROOT.TLegend(0.45, 0.70, 0.93, 0.87)
    leg2.SetBorderSize(0)
    leg2.SetFillStyle(0)
    leg2.SetTextSize(0.032)
    leg2.AddEntry(h_pass, "Pass: same host-jet PF (p_{T}^{raw} > 1 GeV)", "l")
    leg2.AddEntry(h_fail, "Fail: lostTrack or non-member", "l")
    leg2.Draw()
    keep_alive.extend([h_pass, h_fail, leg2, _draw_cms_banner(ROOT, p2, subtitle, compact=True)])

    return _save_canvas(c, Path(out_dir) / "pilot_k0s_mass_and_sidebands")


def plot_measurement_a_radial(
    out_dir: str | Path,
    r_edges: np.ndarray,
    radial_nominal: list[Any],
    radial_sideband: list[Any],
    radial_reweighted: list[Any],
    subtitle: str,
) -> list[Path]:
    """Two-pad CMS step-histogram plot for Measurement A (with gap-preserving unsupported bins & fixed-ref label)."""
    import array
    import ROOT  # type: ignore

    _setup_cms_style(ROOT)
    c = ROOT.TCanvas("c_meas_a", "", 860, 760)
    pad_top = ROOT.TPad("p_top_a", "", 0.0, 0.38, 1.0, 1.0)
    pad_bot = ROOT.TPad("p_bot_a", "", 0.0, 0.0, 1.0, 0.38)
    pad_top.SetMargin(0.13, 0.05, 0.02, 0.12)
    pad_bot.SetMargin(0.13, 0.05, 0.30, 0.03)
    pad_top.SetLogx(1)
    pad_top.SetLogy(1)
    pad_bot.SetLogx(1)
    pad_top.Draw()
    pad_bot.Draw()
    keep_alive: list[Any] = [pad_top, pad_bot]

    edges_arr = array.array("d", [float(x) for x in r_edges])
    nb = len(r_edges) - 1
    h_d = ROOT.TH1D("h_rad_d", ";;(Y / Y_{ref,central}) / cm", nb, edges_arr)
    h_m = ROOT.TH1D("h_rad_m", ";;(Y / Y_{ref,central}) / cm", nb, edges_arr)

    ref_rec = next((r for r in radial_nominal if r.status == "reference_bin"), radial_nominal[1])
    yd_ref = max(abs(float(ref_rec.y_data)), 1e-12)
    ym_ref = max(abs(float(ref_rec.y_mc)), 1e-12)
    for i, r in enumerate(radial_nominal):
        bw = r.r_max_cm - r.r_min_cm
        if np.isfinite(r.y_data) and r.y_data > 0:
            h_d.SetBinContent(i + 1, (r.y_data / yd_ref) / bw)
            h_d.SetBinError(i + 1, (r.y_data_analytic_err / yd_ref) / bw)
        if np.isfinite(r.y_mc) and r.y_mc > 0:
            h_m.SetBinContent(i + 1, (r.y_mc / ym_ref) / bw)
            h_m.SetBinError(i + 1, (r.y_mc_analytic_err / ym_ref) / bw)

    pad_top.cd()
    h_m.SetMinimum(2e-3)
    h_m.SetMaximum(max(h_m.GetMaximum(), h_d.GetMaximum(), 0.02) * 5.0)
    h_m.SetLineColor(ROOT.kAzure + 2)
    h_m.SetFillColorAlpha(ROOT.kAzure - 9, 0.30)
    h_m.SetLineWidth(2)
    h_m.GetXaxis().SetLabelSize(0.0)
    h_m.GetYaxis().SetTitleSize(0.050)
    h_m.GetYaxis().SetLabelSize(0.045)
    h_m.GetYaxis().SetTitleOffset(1.15)

    h_d.SetLineColor(ROOT.kBlack)
    h_d.SetMarkerStyle(20)
    h_d.SetMarkerSize(0.95)
    h_m.Draw("HIST")
    h_d.Draw("E1 SAME")

    for r_bpix in (2.9, 6.8, 10.9, 16.0):
        ln = ROOT.TLine(r_bpix, 2e-3, r_bpix, h_m.GetMaximum() * 0.35)
        ln.SetLineStyle(2)
        ln.SetLineColor(ROOT.kGray + 2)
        ln.Draw("SAME")
        keep_alive.append(ln)

    leg = ROOT.TLegend(0.46, 0.62, 0.93, 0.85)
    leg.SetBorderSize(0)
    leg.SetFillStyle(0)
    leg.SetTextSize(0.036)
    leg.AddEntry(h_d, "Data / Target (fixed Y_{ref} norm.)", "lep")
    leg.AddEntry(h_m, "Reference DY MC (signed NLO)", "lf")
    leg.Draw()
    keep_alive.extend([h_d, h_m, leg, _draw_cms_banner(ROOT, pad_top, subtitle)])

    # Bottom pad: D(r) double ratio with true gaps in unsupported bins!
    pad_bot.cd()
    h_frame_b = ROOT.TH1D("h_dr_frame", ";PV-to-decay transverse distance r_{PV} [cm];D(r) double ratio", nb, edges_arr)
    h_frame_b.SetMinimum(0.70)
    h_frame_b.SetMaximum(1.38)
    h_frame_b.GetXaxis().SetTitleSize(0.088)
    h_frame_b.GetXaxis().SetLabelSize(0.078)
    h_frame_b.GetXaxis().SetMoreLogLabels(1)
    h_frame_b.GetXaxis().SetTitleOffset(1.18)
    h_frame_b.GetYaxis().SetTitleSize(0.082)
    h_frame_b.GetYaxis().SetLabelSize(0.072)
    h_frame_b.GetYaxis().SetTitleOffset(0.68)
    h_frame_b.GetYaxis().SetNdivisions(505)
    h_frame_b.Draw("AXIS")

    u_line = ROOT.TLine(float(r_edges[0]), 1.0, float(r_edges[-1]), 1.0)
    u_line.SetLineStyle(3)
    u_line.SetLineColor(ROOT.kGray + 2)
    u_line.Draw("SAME")

    sb_vals = [r.double_ratio if (r.valid and np.isfinite(r.double_ratio)) else np.nan for r in radial_sideband]
    rw_vals = [r.double_ratio if (r.valid and np.isfinite(r.double_ratio)) else np.nan for r in radial_reweighted]
    keep_alive.extend(_draw_step_with_gaps(ROOT, r_edges, sb_vals, ROOT.kRed + 1, style=1, width=2))
    keep_alive.extend(_draw_step_with_gaps(ROOT, r_edges, rw_vals, ROOT.kGreen + 2, style=2, width=2))

    h_dr = ROOT.TH1D("h_dr_nom", "", nb, edges_arr)
    for i, r in enumerate(radial_nominal):
        if r.valid and np.isfinite(r.double_ratio):
            h_dr.SetBinContent(i + 1, r.double_ratio)
            h_dr.SetBinError(i + 1, r.double_ratio_boot_err if np.isfinite(r.double_ratio_boot_err) else r.double_ratio_analytic_err)
    h_dr.SetLineColor(ROOT.kBlack)
    h_dr.SetMarkerStyle(20)
    h_dr.SetMarkerSize(0.95)
    h_dr.Draw("E1 SAME")

    dummy_sb = ROOT.TH1D("d_sb", "", 1, 0, 1)
    dummy_sb.SetLineColor(ROOT.kRed + 1)
    dummy_sb.SetLineWidth(2)
    dummy_rw = ROOT.TH1D("d_rw", "", 1, 0, 1)
    dummy_rw.SetLineColor(ROOT.kGreen + 2)
    dummy_rw.SetLineStyle(2)
    dummy_rw.SetLineWidth(2)

    leg_b = ROOT.TLegend(0.16, 0.74, 0.92, 0.94)
    leg_b.SetNColumns(3)
    leg_b.SetBorderSize(0)
    leg_b.SetFillStyle(0)
    leg_b.SetTextSize(0.062)
    leg_b.AddEntry(h_dr, "Nominal fit (event boot.)", "lep")
    leg_b.AddEntry(dummy_sb, "Paired sideband", "l")
    leg_b.AddEntry(dummy_rw, "Parent (p_{T},|#eta|) rwgt", "l")
    leg_b.Draw()
    keep_alive.extend([h_frame_b, h_dr, dummy_sb, dummy_rw, u_line, leg_b])

    return _save_canvas(c, Path(out_dir) / "pilot_measurement_a_radial_double_ratio")


def plot_measurement_b_retention(
    out_dir: str | Path,
    dxy_edges: np.ndarray,
    rec_dxy_untagged: list[Any],
    rec_dxy_tagged: list[Any],
    dr3_edges: np.ndarray,
    rec_dr3_untagged: list[Any],
    subtitle: str,
) -> list[Path]:
    """2-column CMS step plot for Measurement B (unclipped [0.76, 1.12] ratio range & true gaps)."""
    import array
    import ROOT  # type: ignore

    _setup_cms_style(ROOT)
    c = ROOT.TCanvas("c_meas_b", "", 1180, 740)
    p_lt = ROOT.TPad("p_lt", "", 0.00, 0.38, 0.50, 1.00)
    p_lb = ROOT.TPad("p_lb", "", 0.00, 0.00, 0.50, 0.38)
    p_rt = ROOT.TPad("p_rt", "", 0.50, 0.38, 1.00, 1.00)
    p_rb = ROOT.TPad("p_rb", "", 0.50, 0.00, 1.00, 0.38)
    for pt_pad in (p_lt, p_rt):
        pt_pad.SetMargin(0.14, 0.04, 0.02, 0.12)
        pt_pad.Draw()
    for pb_pad in (p_lb, p_rb):
        pb_pad.SetMargin(0.14, 0.04, 0.30, 0.03)
        pb_pad.Draw()
    keep_alive: list[Any] = [p_lt, p_lb, p_rt, p_rb]

    def draw_column(
        pad_t: Any,
        pad_b: Any,
        edges: np.ndarray,
        recs_u: list[Any],
        recs_t: list[Any] | None,
        x_title: str,
        tag_sfx: str,
    ) -> None:
        ea = array.array("d", [float(x) for x in edges])
        nb = len(edges) - 1
        h_ft = ROOT.TH1D(f"h_ft_{tag_sfx}", ";;Host-jet PF retention f", nb, ea)
        hd = ROOT.TH1D(f"h_fd_{tag_sfx}", "", nb, ea)
        h_fb = ROOT.TH1D(f"h_fb_{tag_sfx}", f";{x_title};f_{{Data}} / f_{{MC}}", nb, ea)
        hr_u = ROOT.TH1D(f"h_ru_{tag_sfx}", "", nb, ea)

        mc_vals = []
        rt_vals = []
        for i, r in enumerate(recs_u):
            mc_vals.append(r.f_mc if np.isfinite(r.f_mc) else np.nan)
            if np.isfinite(r.f_data):
                hd.SetBinContent(i + 1, r.f_data)
                hd.SetBinError(i + 1, r.f_data_boot_err if np.isfinite(r.f_data_boot_err) else 0.0)
            if r.valid and np.isfinite(r.ratio_data_mc):
                hr_u.SetBinContent(i + 1, r.ratio_data_mc)
                hr_u.SetBinError(i + 1, r.ratio_boot_err)
            if recs_t is not None and i < len(recs_t) and recs_t[i].valid and np.isfinite(recs_t[i].ratio_data_mc):
                rt_vals.append(recs_t[i].ratio_data_mc)
            else:
                rt_vals.append(np.nan)

        pad_t.cd()
        h_ft.SetMinimum(0.70)
        h_ft.SetMaximum(1.06)
        h_ft.GetXaxis().SetLabelSize(0.0)
        h_ft.GetYaxis().SetTitleSize(0.055)
        h_ft.GetYaxis().SetLabelSize(0.046)
        h_ft.GetYaxis().SetTitleOffset(1.18)
        h_ft.Draw("AXIS")
        keep_alive.extend(_draw_step_with_gaps(ROOT, edges, mc_vals, ROOT.kAzure + 2, style=1, width=2))
        hd.SetLineColor(ROOT.kBlack)
        hd.SetMarkerStyle(20)
        hd.SetMarkerSize(0.9)
        hd.Draw("E1 SAME")

        dm_mc = ROOT.TH1D(f"dm_mc_{tag_sfx}", "", 1, 0, 1)
        dm_mc.SetLineColor(ROOT.kAzure + 2)
        dm_mc.SetLineWidth(2)
        lg = ROOT.TLegend(0.42, 0.66, 0.94, 0.85)
        lg.SetBorderSize(0)
        lg.SetFillStyle(0)
        lg.SetTextSize(0.039)
        lg.AddEntry(hd, "f_{Data} (same host jet, p_{T}^{raw}>1 GeV)", "lep")
        lg.AddEntry(dm_mc, "f_{MC} (signed NLO DY)", "l")
        lg.Draw()
        keep_alive.extend([h_ft, hd, dm_mc, lg, _draw_cms_banner(ROOT, pad_t, subtitle)])

        pad_b.cd()
        # Unclipped [0.76, 1.12] range so [0.2, 0.4) dR_third error bars are completely visible!
        h_fb.SetMinimum(0.76)
        h_fb.SetMaximum(1.12)
        h_fb.GetXaxis().SetTitleSize(0.088)
        h_fb.GetXaxis().SetLabelSize(0.078)
        h_fb.GetXaxis().SetTitleOffset(1.18)
        h_fb.GetYaxis().SetTitleSize(0.082)
        h_fb.GetYaxis().SetLabelSize(0.072)
        h_fb.GetYaxis().SetTitleOffset(0.72)
        h_fb.GetYaxis().SetNdivisions(505)
        h_fb.Draw("AXIS")

        ul = ROOT.TLine(float(edges[0]), 1.0, float(edges[-1]), 1.0)
        ul.SetLineStyle(3)
        ul.SetLineColor(ROOT.kGray + 2)
        ul.Draw("SAME")
        hr_u.SetLineColor(ROOT.kBlack)
        hr_u.SetMarkerStyle(20)
        hr_u.SetMarkerSize(0.9)
        keep_alive.extend([h_fb, hr_u, ul])

        if recs_t is not None:
            keep_alive.extend(_draw_step_with_gaps(ROOT, edges, rt_vals, ROOT.kMagenta + 2, style=1, width=2))
            hr_u.Draw("E1 SAME")
            dm_t = ROOT.TH1D(f"dm_t_{tag_sfx}", "", 1, 0, 1)
            dm_t.SetLineColor(ROOT.kMagenta + 2)
            dm_t.SetLineWidth(2)
            lgb = ROOT.TLegend(0.18, 0.74, 0.93, 0.94)
            lgb.SetNColumns(2)
            lgb.SetBorderSize(0)
            lgb.SetFillStyle(0)
            lgb.SetTextSize(0.064)
            lgb.AddEntry(hr_u, "Untagged loose partner", "lep")
            lgb.AddEntry(dm_t, "Partner required Pass", "l")
            lgb.Draw()
            keep_alive.extend([dm_t, lgb])
        else:
            hr_u.Draw("E1 SAME")

    draw_column(p_lt, p_lb, dxy_edges, rec_dxy_untagged, rec_dxy_tagged, "Daughter reconstructed |d_{xy}| [cm]", "dxy")
    draw_column(p_rt, p_rb, dr3_edges, rec_dr3_untagged, None, "3rd charged jet constituent #DeltaR_{third}", "dr3")

    return _save_canvas(c, Path(out_dir) / "pilot_measurement_b_hostjet_retention")


def plot_mc_injection_suite(
    out_dir: str | Path,
    injection_results: list[Any],
    subtitle: str,
) -> list[Path]:
    """Summary validation figure comparing Paired causal shift AND Unpaired 2-sample ratio vs. target."""
    import ROOT  # type: ignore

    _setup_cms_style(ROOT)
    c = ROOT.TCanvas("c_inj", "", 980, 580)
    c.SetMargin(0.14, 0.04, 0.17, 0.12)
    keep_alive: list[Any] = []

    h_frame = ROOT.TH1D("h_inj_frame", ";;Ratio (Injected Held-Out / Baseline or Reference MC)", 9, 0.0, 9.0)
    labels = [
        "Inj1: B(f)", "Inj1: A(r#geq1)", "Inj1: Pair<0.15",
        "Inj2: B(f)", "Inj2: A(r#geq1)", "Inj2: Pair<0.15",
        "Inj3: B(f)", "Inj3: A(r#geq1)", "Inj3: Pair<0.15",
    ]
    for i, lb in enumerate(labels):
        h_frame.GetXaxis().SetBinLabel(i + 1, lb)

    h_frame.SetMinimum(0.60)
    h_frame.SetMaximum(1.26)
    h_frame.GetXaxis().SetLabelSize(0.040)
    h_frame.GetYaxis().SetTitleSize(0.043)
    h_frame.GetYaxis().SetTitleOffset(1.25)
    h_frame.Draw("AXIS")

    h_exp = ROOT.TH1D("h_inj_exp", "", 9, 0.0, 9.0)
    h_unp = ROOT.TH1D("h_inj_unp", "", 9, 0.0, 9.0)
    g_pair = ROOT.TGraphErrors(3)

    for k, res in enumerate(injection_results[:3]):
        base = 3 * k
        exps = [
            res.expected_target_ratio if k == 0 else 1.0,
            res.expected_target_ratio if k == 1 else 1.0,
            res.expected_target_ratio if k == 2 else 1.0,
        ]
        unps = [res.unpaired_b_ratio, res.unpaired_a_high_r, res.unpaired_close_pair]
        uerrs = [res.unpaired_b_boot_err, res.unpaired_a_high_r_boot_err, res.unpaired_close_pair_boot_err]
        for j in range(3):
            h_exp.SetBinContent(base + j + 1, exps[j])
            if np.isfinite(unps[j]):
                h_unp.SetBinContent(base + j + 1, unps[j])
                h_unp.SetBinError(base + j + 1, uerrs[j] if np.isfinite(uerrs[j]) else 0.0)
        target_slot = base + k + 0.35
        g_pair.SetPoint(k, target_slot, float(res.paired_target_ratio))
        g_pair.SetPointError(k, 0.0, float(res.paired_target_boot_err if np.isfinite(res.paired_target_boot_err) else 0.0))

    h_exp.SetLineColor(ROOT.kRed + 1)
    h_exp.SetLineWidth(3)
    h_exp.SetLineStyle(2)
    h_unp.SetLineColor(ROOT.kAzure + 2)
    h_unp.SetMarkerColor(ROOT.kAzure + 2)
    h_unp.SetMarkerStyle(24)
    h_unp.SetMarkerSize(1.05)

    g_pair.SetLineColor(ROOT.kGreen + 3)
    g_pair.SetMarkerColor(ROOT.kGreen + 3)
    g_pair.SetMarkerStyle(20)
    g_pair.SetMarkerSize(1.15)
    g_pair.SetLineWidth(2)

    ul = ROOT.TLine(0.0, 1.0, 9.0, 1.0)
    ul.SetLineStyle(3)
    ul.SetLineColor(ROOT.kGray + 2)
    ul.Draw("SAME")
    for sep in (3.0, 6.0):
        vl = ROOT.TLine(sep, 0.60, sep, 1.26)
        vl.SetLineStyle(2)
        vl.SetLineColor(ROOT.kGray + 1)
        vl.Draw("SAME")
        keep_alive.append(vl)

    h_exp.Draw("HIST SAME")
    h_unp.Draw("E1 SAME")
    g_pair.Draw("P SAME")

    leg = ROOT.TLegend(0.15, 0.76, 0.94, 0.88)
    leg.SetNColumns(3)
    leg.SetBorderSize(0)
    leg.SetFillStyle(0)
    leg.SetTextSize(0.032)
    leg.AddEntry(h_exp, "Injected target", "l")
    leg.AddEntry(g_pair, "Paired shift (same events)", "p")
    leg.AddEntry(h_unp, "Unpaired 2-sample (vs Ref MC)", "lep")
    leg.Draw()

    txt = ROOT.TLatex()
    txt.SetNDC()
    txt.SetTextFont(42)
    txt.SetTextSize(0.029)
    txt.DrawLatex(0.16, 0.21, "Inj 1: -6% PF link")
    txt.DrawLatex(0.44, 0.21, "Inj 2: -14% V0 vtx (r#geq1 cm)")
    txt.DrawLatex(0.70, 0.21, "Inj 3: -15% close pair (#DeltaR<0.15)")

    keep_alive.extend([h_frame, h_exp, h_unp, g_pair, ul, leg, txt, _draw_cms_banner(ROOT, c, subtitle)])
    return _save_canvas(c, Path(out_dir) / "pilot_mc_injection_tests")
```

### `src/preprocess/__init__.py`
```python
from .dedup_and_weights import (
    MCWeightSummary,
    apply_golden_json_mask,
    compute_mc_event_weights,
    deduplicate_muon_streams,
    in_2024_affected_pixel_windows,
)
from .root_io import (
    CAND_COLS,
    EVENT_COLS,
    PilotSampleData,
    cand_col_dtype,
    coerce_pilot_sample_dtypes,
    deduplicate_pilot_sample,
    default_event_audit,
    default_pf_identity_audit,
    default_vtx_pair_audit,
    event_col_dtype,
    filter_pilot_sample_by_events,
    filter_pilot_sample_by_golden_json,
    load_pilot_ntuple_root,
    merge_and_deduplicate_streams,
    validate_shard_engineering_integrity,
    write_pilot_ntuple_root,
)
from .splot_reweight import (
    CoarseParentReweighter,
    build_coarse_sideband_parent_reweighter,
    compute_analytic_sweights,
)

__all__ = [
    "MCWeightSummary",
    "apply_golden_json_mask",
    "compute_mc_event_weights",
    "deduplicate_muon_streams",
    "in_2024_affected_pixel_windows",
    "CAND_COLS",
    "EVENT_COLS",
    "PilotSampleData",
    "cand_col_dtype",
    "coerce_pilot_sample_dtypes",
    "deduplicate_pilot_sample",
    "default_event_audit",
    "default_pf_identity_audit",
    "default_vtx_pair_audit",
    "event_col_dtype",
    "filter_pilot_sample_by_events",
    "filter_pilot_sample_by_golden_json",
    "merge_and_deduplicate_streams",
    "load_pilot_ntuple_root",
    "validate_shard_engineering_integrity",
    "write_pilot_ntuple_root",
    "CoarseParentReweighter",
    "build_coarse_sideband_parent_reweighter",
    "compute_analytic_sweights",
]
```

### `src/preprocess/dedup_and_weights.py`
```python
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
```

### `src/preprocess/root_io.py`
```python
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
        vis_pairs: list[tuple[int, int]] = []
        if t_lum:
            for lrow in t_lum:
                vis_pairs.append((int(lrow.run), int(lrow.luminosityBlock)))

        tree = f.Get(f"{prefix}Events")
        ev_branch_map = {k: ("luminosityBlock" if k == "lumi" else k) for k in EVENT_COLS}
        for br_name in list(ev_branch_map.values()) + list(CAND_COLS[1:]):
            if not tree.GetBranch(br_name):
                raise KeyError(f"Missing required TTree branch '{br_name}' in {p}")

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
    finally:
        f.Close()

    events_np = {k: np.asarray(v, dtype=event_col_dtype(k)) for k, v in ev_buf.items()}
    cands_np = {k: np.asarray(v, dtype=cand_col_dtype(k)) for k, v in cand_buf.items()}
    vis_np = _dedup_run_lumi_pairs(np.array(vis_pairs, dtype=np.uint32)) if vis_pairs else np.zeros((0, 2), dtype=np.uint32)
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
```

### `src/preprocess/splot_reweight.py`
```python
"""Coarse sideband-subtracted parent (pT, |eta|) reweighting & verified PDF sWeights."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


def compute_analytic_sweights(
    masses: np.ndarray,
    weights: np.ndarray,
    f_sig_pdf: np.ndarray,
    f_bkg_pdf: np.ndarray,
    n_sig: float,
    n_bkg: float,
) -> np.ndarray:
    """Exact Pivk & Le Diberder (2005) sWeights evaluated strictly from the fitted component PDFs."""
    if len(masses) == 0 or n_sig <= 0.0:
        return np.zeros_like(masses, dtype=np.float64)

    denom = np.maximum(n_sig * f_sig_pdf + n_bkg * f_bkg_pdf, 1e-15)
    w_d2 = weights / (denom * denom)
    inv_v = np.array([
        [np.sum(w_d2 * f_sig_pdf * f_sig_pdf), np.sum(w_d2 * f_sig_pdf * f_bkg_pdf)],
        [np.sum(w_d2 * f_bkg_pdf * f_sig_pdf), np.sum(w_d2 * f_bkg_pdf * f_bkg_pdf)],
    ], dtype=np.float64)
    cov_v = np.linalg.pinv(inv_v)
    return weights * (cov_v[0, 0] * f_sig_pdf + cov_v[0, 1] * f_bkg_pdf) / denom


@dataclass
class CoarseParentReweighter:
    """Coarse sideband-subtracted (pT_K0s, |eta_K0s|) parent reweighter (preserves signed weights)."""

    pt_edges: np.ndarray
    abseta_edges: np.ndarray
    ratio_grid: np.ndarray

    def evaluate(self, v0_pt: np.ndarray, v0_abseta: np.ndarray) -> np.ndarray:
        ipt = np.searchsorted(self.pt_edges, v0_pt, side="right") - 1
        ieta = np.searchsorted(self.abseta_edges, v0_abseta, side="right") - 1
        valid = (ipt >= 0) & (ipt < len(self.pt_edges) - 1) & (ieta >= 0) & (ieta < len(self.abseta_edges) - 1)
        out = np.ones_like(v0_pt, dtype=np.float64)
        out[valid] = self.ratio_grid[ipt[valid], ieta[valid]]
        return out


def build_coarse_sideband_parent_reweighter(
    data_mass: np.ndarray,
    data_pt: np.ndarray,
    data_abseta: np.ndarray,
    mc_mass: np.ndarray,
    mc_pt: np.ndarray,
    mc_abseta: np.ndarray,
    mc_weights: np.ndarray,
    pt_edges: np.ndarray,
    abseta_edges: np.ndarray,
    m_ks: float = 0.497611,
) -> CoarseParentReweighter:
    """Derive coarse parent (pT, |eta|) shape weights using paired sideband subtraction.

    Paired sidebands [18, 42] MeV on each side have total width 48 MeV = 2 x signal window (+-12 MeV = 24 MeV),
    so w_sb = -0.5 cancels any linear background without requiring unbinned mass-kinematics independence!
    """
    def sb_weights(mass: np.ndarray, base_w: np.ndarray) -> np.ndarray:
        dm = np.abs(mass - m_ks)
        in_sig = dm < 0.012
        in_sb = (dm >= 0.018) & (dm < 0.042)
        return np.where(in_sig, base_w, np.where(in_sb, -0.5 * base_w, 0.0))

    wd = sb_weights(data_mass, np.ones_like(data_mass))
    wm = sb_weights(mc_mass, mc_weights)

    hd, _, _ = np.histogram2d(data_pt, data_abseta, bins=[pt_edges, abseta_edges], weights=wd)
    hm, _, _ = np.histogram2d(mc_pt, mc_abseta, bins=[pt_edges, abseta_edges], weights=wm)

    sum_d = float(np.sum(hd))
    sum_m = float(np.sum(hm))
    if sum_d <= 0.0 or sum_m <= 0.0:
        return CoarseParentReweighter(pt_edges, abseta_edges, np.ones_like(hd))

    pd = hd / sum_d
    pm = hm / sum_m
    # Only reweight cells with well-resolved positive subtracted yield in both Data and MC; else keep 1.0
    ratio = np.where((hd > 5.0) & (hm > 0.0) & (pm > 1e-4), np.clip(pd / np.maximum(pm, 1e-6), 0.4, 2.5), 1.0)
    return CoarseParentReweighter(pt_edges=pt_edges, abseta_edges=abseta_edges, ratio_grid=ratio)
```

### `src/unfolding/__init__.py`
```python
from .pilot_estimators import (
    RadialBinRecord,
    RetentionBinRecord,
    audit_probe_momentum_migrations,
    build_daughter_probes,
    evaluate_measurement_a_radial,
    evaluate_measurement_b_1d,
    select_control_k0s_candidates,
)

__all__ = [
    "RadialBinRecord",
    "RetentionBinRecord",
    "audit_probe_momentum_migrations",
    "build_daughter_probes",
    "evaluate_measurement_a_radial",
    "evaluate_measurement_b_1d",
    "select_control_k0s_candidates",
]
```

### `src/unfolding/pilot_estimators.py`
```python
"""Review-compliant Pilot Estimators (v6):
  - Measurement A: Candidate-level relative radial double ratio D(r)
  - Measurement B: Conditional host-jet constituent retention with nominal disjoint-track
    arbitration (`deduplicate_shared_tracks=True` default, closing Agent A Q2 / M5), symmetric
    Data/MC geometric pixel-window exclusion (closing Agent B Method #6), and category-free widths.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from src.fitting.mass_fitter import fit_joint_pass_fail_retention, fit_k0s_mass_spectrum
from src.preprocess.root_io import PilotSampleData
from src.preprocess.splot_reweight import build_coarse_sideband_parent_reweighter
from src.utils.config_loader import PilotGrid


@dataclass
class RadialBinRecord:
    bin_index: int
    r_min_cm: float
    r_max_cm: float
    valid: bool
    status: str
    raw_data: int
    raw_mc: int
    y_data: float
    y_data_analytic_err: float
    y_mc: float
    y_mc_analytic_err: float
    double_ratio: float
    double_ratio_analytic_err: float
    double_ratio_boot_err: float = np.nan
    valid_boot_fraction: float = np.nan


@dataclass
class RetentionBinRecord:
    axis_name: str
    bin_index: int
    low_edge: float
    high_edge: float
    valid: bool
    status: str
    raw_data_pass: int
    raw_data_fail: int
    raw_mc_pass: int
    raw_mc_fail: int
    y_data_pass: float
    y_data_fail: float
    f_data: float
    f_data_analytic_err: float
    y_mc_pass: float
    y_mc_fail: float
    f_mc: float
    f_mc_analytic_err: float
    ratio_data_mc: float
    ratio_analytic_err: float
    f_data_boot_err: float = np.nan
    f_mc_boot_err: float = np.nan
    ratio_boot_err: float = np.nan
    sigma_data_pass: float = np.nan
    sigma_data_fail: float = np.nan
    sigma_mc_pass: float = np.nan
    sigma_mc_fail: float = np.nan
    hit_data_fail_sigma_bound: bool = False
    hit_mc_fail_sigma_bound: bool = False
    est_gate_truncation_bias_f_data: float = np.nan
    est_gate_truncation_bias_f_mc: float = np.nan
    gate_bias_warning: bool = False
    f_data_diag_lb: float = np.nan
    f_mc_diag_lb: float = np.nan
    valid_boot_fraction: float = np.nan


def select_control_k0s_candidates(
    sample: PilotSampleData,
    cand_event_weights: np.ndarray,
    cos_pointing_min: float = 0.998,
    chi2_max: float = 5.0,
    region: str = "in_jet",
    use_upart_bveto: bool = True,
    require_tight_muons: bool = True,
    deduplicate_shared_tracks: bool = True,
) -> tuple[np.ndarray, np.ndarray]:
    """Enforce ALL nominal control selections explicitly before any counting or fitting.

    By default (`deduplicate_shared_tracks=True`), applies deterministic, mass-independent greedy
    arbitration by ascending vertex chi2/ndof so each physical track `(event_idx, src, key)` enters
    at most one selected candidate in the nominal estimator!
    """
    ev = sample.events
    c = sample.candidates
    n_c = len(c["event_idx"])
    if n_c == 0:
        return np.zeros(0, dtype=bool), np.zeros(0, dtype=np.float64)

    eidx = c["event_idx"]
    bveto_ev = ev["passUParTBVeto"] if use_upart_bveto else ev["passDeepJetBVeto"]
    met_ok = ev["passMetFilters"] & ev.get("metFiltersAllPresent", np.ones_like(ev["passMetFilters"], dtype=bool))
    mu_ok = ev["bothMuonsTight"] if require_tight_muons else np.ones_like(ev["passTightZWindow10"], dtype=bool)
    ev_ok = met_ok[eidx] & ev["passTightZWindow10"][eidx] & mu_ok[eidx] & bveto_ev[eidx]
    v0_ok = (c["v0_type"] == 1) & (c["v0_chi2ndof"] < chi2_max) & (c["v0_cosPointPV"] > cos_pointing_min)

    if region == "in_jet":
        reg_ok = c["v0_jetIdx"] >= 0
    elif region == "out_of_jet":
        reg_ok = c["v0_minDrJet20"] > 0.6
    else:
        reg_ok = np.ones(n_c, dtype=bool)

    mask = ev_ok & v0_ok & reg_ok
    if deduplicate_shared_tracks and np.any(mask):
        sel_idx = np.flatnonzero(mask)
        order = sel_idx[np.argsort(c["v0_chi2ndof"][sel_idx], kind="mergesort")]
        used_tracks: set[tuple[int, int, int]] = set()
        keep_disjoint = np.zeros(n_c, dtype=bool)
        for ic in order:
            t1 = (int(eidx[ic]), int(c["d1_src"][ic]), int(c["d1_key"][ic]))
            t2 = (int(eidx[ic]), int(c["d2_src"][ic]), int(c["d2_key"][ic]))
            if (t1 in used_tracks) or (t2 in used_tracks):
                continue
            used_tracks.add(t1)
            used_tracks.add(t2)
            keep_disjoint[ic] = True
        mask = keep_disjoint

    return mask, cand_event_weights[mask]


def evaluate_measurement_a_radial(
    data_sample: PilotSampleData,
    mc_sample: PilotSampleData,
    mc_event_weights: np.ndarray,
    grid: PilotGrid,
    ref_bin_idx: int | None = None,
    fit_method: str = "nominal",
    cos_pointing_min: float = 0.998,
    reweight_parent_kinematics: bool = False,
    data_event_weights: np.ndarray | None = None,
) -> list[RadialBinRecord]:
    """Measurement A: Candidate-level relative radial double ratio D(r) (each physical Ks counted once)."""
    r_ref = grid.ref_r_bin if ref_bin_idx is None else ref_bin_idx
    w_d_ev = np.ones(len(data_sample.events["run"]), dtype=np.float64) if data_event_weights is None else np.asarray(data_event_weights, dtype=np.float64)
    d_cand_w_all = w_d_ev[data_sample.candidates["event_idx"]] if len(data_sample.candidates["event_idx"]) else np.zeros(0, dtype=np.float64)
    m_cand_w_all = mc_event_weights[mc_sample.candidates["event_idx"]] if len(mc_sample.candidates["event_idx"]) else np.zeros(0, dtype=np.float64)

    d_mask, d_w = select_control_k0s_candidates(data_sample, d_cand_w_all, cos_pointing_min=cos_pointing_min, region="in_jet")
    m_mask, m_w = select_control_k0s_candidates(mc_sample, m_cand_w_all, cos_pointing_min=cos_pointing_min, region="in_jet")

    dm = data_sample.candidates["v0_mass"][d_mask]
    dr = data_sample.candidates["v0_r2d_pv"][d_mask]
    dpt = data_sample.candidates["v0_pt"][d_mask]
    deta = np.abs(data_sample.candidates["v0_eta"][d_mask])

    mm = mc_sample.candidates["v0_mass"][m_mask]
    mr = mc_sample.candidates["v0_r2d_pv"][m_mask]
    mpt = mc_sample.candidates["v0_pt"][m_mask]
    meta = np.abs(mc_sample.candidates["v0_eta"][m_mask])

    if reweight_parent_kinematics and len(dm) > 0 and len(mm) > 0:
        rw = build_coarse_sideband_parent_reweighter(
            dm, dpt, deta, mm, mpt, meta, m_w, grid.parent_pt_edges, grid.parent_abseta_edges
        )
        m_w = m_w * rw.evaluate(mpt, meta)

    ir_d = PilotGrid.digitize_strict(dr, grid.r_pv_edges)
    ir_m = PilotGrid.digitize_strict(mr, grid.r_pv_edges)
    n_bins = len(grid.r_pv_edges) - 1

    deidx = data_sample.candidates["event_idx"][d_mask]
    meidx = mc_sample.candidates["event_idx"][m_mask]
    fits_d = []
    fits_m = []
    for b in range(n_bins):
        bd = ir_d == b
        bm = ir_m == b
        fits_d.append(fit_k0s_mass_spectrum(dm[bd], d_w[bd], model=fit_method, cluster_ids=deidx[bd]))
        fits_m.append(fit_k0s_mass_spectrum(mm[bm], m_w[bm], model=fit_method, cluster_ids=meidx[bm]))

    dw_rms = float(np.sqrt(np.mean(d_w * d_w))) if len(d_w) > 0 else 1.0
    mw_rms = float(np.sqrt(np.mean(m_w * m_w))) if len(m_w) > 0 else 1.0

    fd_ref = fits_d[r_ref]
    fm_ref = fits_m[r_ref]
    ref_ok = (
        fd_ref.converged and fm_ref.converged
        and fd_ref.raw_entries >= grid.min_raw_per_bin
        and fm_ref.raw_entries >= grid.min_raw_per_bin
        and (fd_ref.n_sig / max(dw_rms, 1e-15)) >= grid.min_fitted_sig
        and (fm_ref.n_sig / max(mw_rms, 1e-15)) >= grid.min_fitted_sig
    )

    records: list[RadialBinRecord] = []
    for b in range(n_bins):
        fd, fm = fits_d[b], fits_m[b]
        r_lo, r_hi = float(grid.r_pv_edges[b]), float(grid.r_pv_edges[b + 1])
        bin_ok = (
            ref_ok and fd.converged and fm.converged
            and fd.raw_entries >= grid.min_raw_per_bin
            and fm.raw_entries >= grid.min_raw_per_bin
            and (fd.n_sig / max(dw_rms, 1e-15)) >= grid.min_fitted_sig
            and (fm.n_sig / max(mw_rms, 1e-15)) >= grid.min_fitted_sig
        )
        if not bin_ok:
            reason = "insufficient_data_unrenormalizable_ref" if not ref_ok else f"insufficient_data(d:{fd.status},m:{fm.status})"
            records.append(RadialBinRecord(b, r_lo, r_hi, False, reason, fd.raw_entries, fm.raw_entries, fd.n_sig, fd.n_sig_err, fm.n_sig, fm.n_sig_err, np.nan, np.nan))
            continue

        if b == r_ref:
            records.append(RadialBinRecord(b, r_lo, r_hi, True, "reference_bin", fd.raw_entries, fm.raw_entries, fd.n_sig, fd.n_sig_err, fm.n_sig, fm.n_sig_err, 1.0, 0.0, 0.0, np.nan))
        else:
            d_val = (fd.n_sig / fd_ref.n_sig) / (fm.n_sig / fm_ref.n_sig)
            rel_v = (
                (fd.n_sig_err / fd.n_sig) ** 2
                + (fd_ref.n_sig_err / fd_ref.n_sig) ** 2
                + (fm.n_sig_err / fm.n_sig) ** 2
                + (fm_ref.n_sig_err / fm_ref.n_sig) ** 2
            )
            d_err = float(abs(d_val) * np.sqrt(rel_v))
            supported = (d_err / max(abs(d_val), 1e-9)) <= grid.max_rel_err
            records.append(RadialBinRecord(
                b, r_lo, r_hi, supported, "ok" if supported else "rel_err_exceeds_gate",
                fd.raw_entries, fm.raw_entries, fd.n_sig, fd.n_sig_err, fm.n_sig, fm.n_sig_err,
                d_val if supported else np.nan, d_err if supported else np.nan,
            ))
    return records


def build_daughter_probes(
    sample: PilotSampleData,
    event_weights: np.ndarray,
    require_partner_pass: bool = False,
    min_raw_pt_gev: float = 1.00,
    exclude_affected_2024_pixel: bool = False,
    cos_pointing_min: float = 0.998,
    deduplicate_shared_tracks: bool = True,
    probe_leg_mode: str = "both",
) -> dict[str, np.ndarray]:
    """Construct Measurement-B loose daughter probes (disjoint physical tracks by default!).

    When `exclude_affected_2024_pixel=True`, applies the exact same geometric BPix + FPix `(eta, phi)`
    veto symmetrically to BOTH Data and MC so Data/MC ratios compare identical fiducial acceptance!
    """
    c_w_all = event_weights[sample.candidates["event_idx"]] if len(sample.candidates["event_idx"]) else np.zeros(0, dtype=np.float64)
    mask, cw = select_control_k0s_candidates(
        sample, c_w_all, cos_pointing_min=cos_pointing_min, region="in_jet",
        deduplicate_shared_tracks=deduplicate_shared_tracks,
    )
    c = {k: v[mask] for k, v in sample.candidates.items()}

    elig1 = (c["d1_pt_raw"] > min_raw_pt_gev) & (np.abs(c["d1_eta"]) < 2.40)
    elig2 = (c["d2_pt_raw"] > min_raw_pt_gev) & (np.abs(c["d2_eta"]) < 2.40)
    if probe_leg_mode == "pos_only":
        elig2 = np.zeros_like(elig2, dtype=bool)
    elif probe_leg_mode == "neg_only":
        elig1 = np.zeros_like(elig1, dtype=bool)

    if require_partner_pass:
        elig1 = elig1 & c["d2_passSameJetRaw1p0"].astype(bool)
        elig2 = elig2 & c["d1_passSameJetRaw1p0"].astype(bool)
    if exclude_affected_2024_pixel:
        elig1 = elig1 & (~c["d1_inBPixWin24"].astype(bool)) & (~c["d1_inFPixWin24"].astype(bool))
        elig2 = elig2 & (~c["d2_inBPixWin24"].astype(bool)) & (~c["d2_inFPixWin24"].astype(bool))

    pt_trk1 = c["d1_pt_trk"] if "d1_pt_trk" in c else c["d1_pt_raw"]
    pt_trk2 = c["d2_pt_trk"] if "d2_pt_trk" in c else c["d2_pt_raw"]

    return {
        "event_idx": np.concatenate([c["event_idx"][elig1], c["event_idx"][elig2]]).astype(np.int64, copy=False),
        "src": np.concatenate([c["d1_src"][elig1], c["d2_src"][elig2]]).astype(np.int32, copy=False),
        "key": np.concatenate([c["d1_key"][elig1], c["d2_key"][elig2]]).astype(np.int32, copy=False),
        "mass": np.concatenate([c["v0_mass"][elig1], c["v0_mass"][elig2]]).astype(np.float64, copy=False),
        "weight": np.concatenate([cw[elig1], cw[elig2]]).astype(np.float64, copy=False),
        "r2d_pv": np.concatenate([c["v0_r2d_pv"][elig1], c["v0_r2d_pv"][elig2]]).astype(np.float64, copy=False),
        "pt_raw": np.concatenate([c["d1_pt_raw"][elig1], c["d2_pt_raw"][elig2]]).astype(np.float64, copy=False),
        "pt_trk": np.concatenate([pt_trk1[elig1], pt_trk2[elig2]]).astype(np.float64, copy=False),
        "pt_refit": np.concatenate([c["d1_pt_refit"][elig1], c["d2_pt_refit"][elig2]]).astype(np.float64, copy=False),
        "abseta": np.abs(np.concatenate([c["d1_eta"][elig1], c["d2_eta"][elig2]])).astype(np.float64, copy=False),
        "abs_dxy": np.abs(np.concatenate([c["d1_dxy"][elig1], c["d2_dxy"][elig2]])).astype(np.float64, copy=False),
        "dr_partner": np.concatenate([c["d1_drPartner"][elig1], c["d2_drPartner"][elig2]]).astype(np.float64, copy=False),
        "dr_third": np.concatenate([c["d1_drThirdJetChg"][elig1], c["d2_drThirdJetChg"][elig2]]).astype(np.float64, copy=False),
        "third_status": np.concatenate([c["d1_thirdStatus"][elig1], c["d2_thirdStatus"][elig2]]).astype(np.int32, copy=False),
        "puppi_w": np.concatenate([c["d1_puppiW"][elig1], c["d2_puppiW"][elig2]]).astype(np.float64, copy=False),
        "is_pf": np.concatenate([c["d1_isPFCand"][elig1], c["d2_isPFCand"][elig2]]).astype(bool, copy=False),
        "is_same_jet": np.concatenate([c["d1_isSameHostJet"][elig1], c["d2_isSameHostJet"][elig2]]).astype(bool, copy=False),
        "passed": np.concatenate([c["d1_passSameJetRaw1p0"][elig1], c["d2_passSameJetRaw1p0"][elig2]]).astype(bool, copy=False),
        "passed_raw0p5": np.concatenate([c["d1_passSameJetRaw0p5"][elig1], c["d2_passSameJetRaw0p5"][elig2]]).astype(bool, copy=False),
    }


def audit_probe_momentum_migrations(
    sample: PilotSampleData,
    event_weights: np.ndarray,
    threshold_gev: float = 1.00,
) -> dict[str, float]:
    """Audit probe momentum migrations & pre-arbitration track multiplicity safely."""
    probes_raw_all = build_daughter_probes(sample, event_weights, min_raw_pt_gev=0.50, deduplicate_shared_tracks=False)
    probes_0p5 = build_daughter_probes(sample, event_weights, min_raw_pt_gev=0.50, deduplicate_shared_tracks=True)
    m = probes_0p5["mass"]
    w = probes_0p5["weight"]
    dm = np.abs(m - 0.497611)
    sb_w = np.where(dm < 0.012, w, np.where((dm >= 0.018) & (dm < 0.042), -0.5 * w, 0.0))

    pass_raw = probes_0p5["pt_raw"] > threshold_gev
    pass_trk = probes_0p5["pt_trk"] > threshold_gev
    pass_ref = probes_0p5["pt_refit"] > threshold_gev
    pass_samejet_pf = probes_0p5["passed"]
    pass_puppi = (probes_0p5["pt_raw"] * probes_0p5["puppi_w"]) > threshold_gev

    denom_raw = float(np.sum(sb_w[pass_raw]))
    denom_samejet_pf = float(np.sum(sb_w[pass_samejet_pf]))

    def safe_frac(num_mask: np.ndarray, den: float) -> float:
        return (float(np.sum(sb_w[num_mask])) / den) if den > 1e-6 else np.nan

    raw_all_gt1 = probes_raw_all["pt_raw"] > threshold_gev
    n_pre_dedup_raw1 = int(np.sum(raw_all_gt1))
    if n_pre_dedup_raw1 > 0:
        trk_keys = np.empty(n_pre_dedup_raw1, dtype=[("e", "<i8"), ("s", "<i4"), ("k", "<i4")])
        trk_keys["e"] = probes_raw_all["event_idx"][raw_all_gt1]
        trk_keys["s"] = probes_raw_all["src"][raw_all_gt1]
        trk_keys["k"] = probes_raw_all["key"][raw_all_gt1]
        n_distinct_raw1 = int(len(np.unique(trk_keys)))
        rep_frac_pre = (n_pre_dedup_raw1 - n_distinct_raw1) / n_pre_dedup_raw1
    else:
        n_distinct_raw1 = 0
        rep_frac_pre = np.nan

    return {
        "signal_daughters_raw_gt_1p0": denom_raw,
        "frac_raw_gt1_but_trk_le1": safe_frac(pass_raw & (~pass_trk), denom_raw),
        "frac_raw_le1_but_trk_gt1": safe_frac((~pass_raw) & pass_trk, denom_raw),
        "frac_raw_gt1_but_refit_le1": safe_frac(pass_raw & (~pass_ref), denom_raw),
        "frac_raw_le1_but_refit_gt1": safe_frac((~pass_raw) & pass_ref, denom_raw),
        "frac_raw_gt1_lost_or_nonmember": safe_frac(pass_raw & (~pass_samejet_pf), denom_raw),
        "frac_passing_samejet_pf_with_puppi_pt_le1": safe_frac(pass_samejet_pf & (~pass_puppi), denom_samejet_pf),
        "frac_missing_third_track_among_raw_gt1": safe_frac(pass_raw & (probes_0p5["third_status"] == 0), denom_raw),
        "frac_third_track_gt_0p4_among_raw_gt1": safe_frac(
            pass_raw & (probes_0p5["third_status"] == 1) & (probes_0p5["dr_third"] >= 0.40), denom_raw
        ),
        "pre_arbitration_probe_entries_raw_gt1": float(n_pre_dedup_raw1),
        "distinct_physical_tracks_raw_gt1": float(n_distinct_raw1),
        "nominal_arbitrated_probe_entries_raw_gt1": float(int(np.sum(pass_raw))),
        "pre_arbitration_repeated_track_fraction": float(rep_frac_pre),
    }


def evaluate_measurement_b_1d(
    probes_data: dict[str, np.ndarray],
    probes_mc: dict[str, np.ndarray],
    axis_name: str,
    edges: np.ndarray,
    grid: PilotGrid,
    fit_method: str = "joint_fit",
    allow_independent_sigma: bool = True,
) -> list[RetentionBinRecord]:
    """Evaluate Measurement B conditional host-jet retention along a 1D axis."""
    val_d = probes_data[axis_name]
    val_m = probes_mc[axis_name]
    valid_coord_d = (probes_data["third_status"] == 1) if axis_name == "dr_third" else np.ones(len(val_d), dtype=bool)
    valid_coord_m = (probes_mc["third_status"] == 1) if axis_name == "dr_third" else np.ones(len(val_m), dtype=bool)

    ib_d = np.where(valid_coord_d, PilotGrid.digitize_strict(val_d, edges), -1) if len(val_d) else np.zeros(0, dtype=np.int64)
    ib_m = np.where(valid_coord_m, PilotGrid.digitize_strict(val_m, edges), -1) if len(val_m) else np.zeros(0, dtype=np.int64)

    passed_d = probes_data["passed"].astype(bool, copy=False)
    passed_m = probes_mc["passed"].astype(bool, copy=False)

    records: list[RetentionBinRecord] = []
    for b in range(len(edges) - 1):
        lo, hi = float(edges[b]), float(edges[b + 1])
        cd = ib_d == b
        cm = ib_m == b
        dp_m = cd & passed_d
        df_m = cd & (~passed_d)
        mp_m = cm & passed_m
        mf_m = cm & (~passed_m)

        res_d = fit_joint_pass_fail_retention(
            probes_data["mass"][dp_m], probes_data["weight"][dp_m],
            probes_data["mass"][df_m], probes_data["weight"][df_m],
            method=fit_method, allow_independent_sigma=allow_independent_sigma,
            min_raw_total=grid.min_raw_per_bin, min_raw_fail=grid.min_fail_raw, min_sig_total=grid.min_fitted_sig,
            cluster_ids_pass=probes_data["event_idx"][dp_m],
            cluster_ids_fail=probes_data["event_idx"][df_m],
        )
        res_m = fit_joint_pass_fail_retention(
            probes_mc["mass"][mp_m], probes_mc["weight"][mp_m],
            probes_mc["mass"][mf_m], probes_mc["weight"][mf_m],
            method=fit_method, allow_independent_sigma=allow_independent_sigma,
            min_raw_total=grid.min_raw_per_bin, min_raw_fail=grid.min_fail_raw, min_sig_total=grid.min_fitted_sig,
            cluster_ids_pass=probes_mc["event_idx"][mp_m],
            cluster_ids_fail=probes_mc["event_idx"][mf_m],
        )

        both_ok = res_d.valid and res_m.valid and res_m.f_ret > 1e-4
        ratio = (res_d.f_ret / res_m.f_ret) if both_ok else np.nan
        ratio_an_err = (
            float(ratio * np.hypot(res_d.f_ret_analytic_err / max(res_d.f_ret, 1e-6), res_m.f_ret_analytic_err / max(res_m.f_ret, 1e-6)))
            if both_ok else np.nan
        )
        bias_warn = bool(
            (np.isfinite(res_d.est_gate_truncation_bias) and abs(res_d.est_gate_truncation_bias) > 0.015)
            or (np.isfinite(res_m.est_gate_truncation_bias) and abs(res_m.est_gate_truncation_bias) > 0.015)
        )
        status = "ok" if both_ok else f"insufficient_data(d:{res_d.status}|m:{res_m.status})"
        records.append(RetentionBinRecord(
            axis_name=axis_name, bin_index=b, low_edge=lo, high_edge=hi,
            valid=both_ok, status=status,
            raw_data_pass=res_d.raw_pass, raw_data_fail=res_d.raw_fail,
            raw_mc_pass=res_m.raw_pass, raw_mc_fail=res_m.raw_fail,
            y_data_pass=res_d.y_pass, y_data_fail=res_d.y_fail,
            f_data=res_d.f_ret if res_d.valid else np.nan,
            f_data_analytic_err=res_d.f_ret_analytic_err if res_d.valid else np.nan,
            y_mc_pass=res_m.y_pass, y_mc_fail=res_m.y_fail,
            f_mc=res_m.f_ret if res_m.valid else np.nan,
            f_mc_analytic_err=res_m.f_ret_analytic_err if res_m.valid else np.nan,
            ratio_data_mc=ratio,
            ratio_analytic_err=ratio_an_err,
            sigma_data_pass=res_d.sigma_pass,
            sigma_data_fail=res_d.sigma_fail,
            sigma_mc_pass=res_m.sigma_pass,
            sigma_mc_fail=res_m.sigma_fail,
            hit_data_fail_sigma_bound=bool(res_d.hit_fail_sigma_bound),
            hit_mc_fail_sigma_bound=bool(res_m.hit_fail_sigma_bound),
            est_gate_truncation_bias_f_data=res_d.est_gate_truncation_bias,
            est_gate_truncation_bias_f_mc=res_m.est_gate_truncation_bias,
            gate_bias_warning=bias_warn,
            f_data_diag_lb=res_d.f_ret_diag_lb,
            f_mc_diag_lb=res_m.f_ret_diag_lb,
        ))
    return records
```

### `src/utils/__init__.py`
```python
from .config_loader import PilotGrid, load_yaml_config

__all__ = ["PilotGrid", "load_yaml_config"]
```

### `src/utils/config_loader.py`
```python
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

    @classmethod
    def from_config(cls, cfg: dict[str, Any]) -> "PilotGrid":
        pb = cfg["pilot_binning"]
        vg = cfg["validity_gates"]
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
        )

    @staticmethod
    def digitize_strict(values: np.ndarray, edges: np.ndarray) -> np.ndarray:
        """Return bin index in [0 .. len(edges)-2], or -1 if outside [edges[0], edges[-1]) (never clamp!)."""
        idx = np.searchsorted(edges, values, side="right") - 1
        return np.where((idx >= 0) & (idx < len(edges) - 1), idx, -1)
```

### `tests/fixtures/target_tracks_fixture.csv`
```csv
event,lumi,jet,jet_pt,jet_eta,pileup_pv,gen_weight,pdg,b,c,pt,eta,phi,dr_jet,nearest_gen_dr,nearby_gen_01,truth_origin_radius,pf_matches,dxy,dz,nearest_pf_dr,nominal_keep,nominal_pass03,projection,zb_contribution,xb_contribution
1001,10,0,50.0,0.2,25,10.0,211,0,0,2.5,0.2,0.1,0.1,0.1,0,0.0,1,0.01,0.01,0.08,1,1,2.5,0.0,0.0
1002,10,0,50.0,0.2,25,10.0,211,1,0,0.8,0.2,0.1,0.1,0.1,0,0.1,1,0.02,0.01,0.08,1,1,0.8,0.02,0.03
1003,10,0,50.0,0.2,25,10.0,211,1,0,1.4,0.3,0.5,0.1,0.1,0,0.2,1,0.03,0.01,0.09,1,1,1.4,0.05,0.06
1004,10,0,50.0,0.2,25,-2.0,-211,1,0,1.7,-0.4,0.6,0.1,0.1,0,0.3,1,-0.04,0.01,0.07,1,1,1.7,0.04,0.05
1005,10,0,50.0,0.2,25,10.0,211,1,0,2.8,0.5,-0.5,0.1,0.1,0,0.5,1,0.12,0.02,0.06,1,1,2.8,0.09,0.11
1006,10,0,50.0,0.2,25,10.0,-211,1,0,4.5,-0.8,-1.0,0.1,0.1,1,1.2,1,0.25,0.03,0.04,1,1,4.5,0.14,0.16
1007,10,0,50.0,0.2,25,10.0,211,1,0,7.2,0.9,1.2,0.1,0.1,0,0.8,1,-0.35,-0.02,0.11,1,1,7.2,0.20,0.22
1008,10,0,50.0,0.2,25,10.0,211,1,0,3.1,-1.8,2.7,0.2,0.1,0,0.4,1,0.08,0.01,0.15,1,1,3.1,0.08,0.09
1009,10,0,50.0,0.2,25,10.0,211,1,0,2.2,0.4,0.3,0.2,0.1,0,4.0,0,,,0.22,0,0,2.2,0.06,0.07
1010,10,0,50.0,0.2,25,10.0,211,1,0,5.0,0.6,0.8,0.1,0.1,0,2.1,1,1.45,0.20,,1,0,5.0,0.12,0.13
1011,10,0,50.0,0.2,25,10.0,211,1,0,14.5,0.2,-0.3,0.05,0.08,1,0.3,1,0.02,0.01,0.05,1,1,14.5,0.38,0.35
1012,10,0,50.0,0.2,25,10.0,321,1,0,6.0,0.3,0.4,0.08,0.09,0,0.2,1,0.03,0.01,0.09,1,1,6.0,0.18,0.17
```

### `tests/test_fast_circle_filter.cpp`
```cpp
#include <cassert>
#include <cmath>
#include <iostream>

#include "../cmssw_ntuplizer/plugins/FastCircleFilter.h"

namespace {

struct Vec3 {
  double x, y, z;
};

// Independent 4th-order Runge-Kutta integrator of the physical Lorentz equation in a uniform +Bz field:
//   dr/ds = u_hat,   du_hat/ds = (q * 0.00299792458 * Bz / p_GeV) * (u_hat x z_hat)
// Uses ZERO circle-center formulas from FastCircleFilter.h so charge/field sign errors cannot cancel!
displaced_trk::Helix2D integrateLorentzRK4ToBeamlinePCA(
    Vec3 r_sv, Vec3 p_sv, int q, double bz_t) {
  const double p_mag = std::sqrt(p_sv.x * p_sv.x + p_sv.y * p_sv.y + p_sv.z * p_sv.z);
  const double k = static_cast<double>(q) * 0.00299792458 * bz_t / p_mag;  // [cm^-1]

  // Step backwards in arc length s < 0 from SV toward beamline (x=0, y=0) until r_perp is minimized
  Vec3 r = r_sv;
  Vec3 u = {p_sv.x / p_mag, p_sv.y / p_mag, p_sv.z / p_mag};
  const double h = -0.0005;  // -5 micron RK4 step

  auto deriv_u = [&](const Vec3& u_in) -> Vec3 {
    // u x z_hat = (u_y, -u_x, 0)
    return {k * u_in.y, -k * u_in.x, 0.0};
  };

  double prev_r2 = r.x * r.x + r.y * r.y;
  for (int step = 0; step < 80000; ++step) {
    Vec3 kr1 = u;
    Vec3 ku1 = deriv_u(u);

    Vec3 u2 = {u.x + 0.5 * h * ku1.x, u.y + 0.5 * h * ku1.y, u.z + 0.5 * h * ku1.z};
    Vec3 kr2 = u2;
    Vec3 ku2 = deriv_u(u2);

    Vec3 u3 = {u.x + 0.5 * h * ku2.x, u.y + 0.5 * h * ku2.y, u.z + 0.5 * h * ku2.z};
    Vec3 kr3 = u3;
    Vec3 ku3 = deriv_u(u3);

    Vec3 u4 = {u.x + h * ku3.x, u.y + h * ku3.y, u.z + h * ku3.z};
    Vec3 kr4 = u4;
    Vec3 ku4 = deriv_u(u4);

    Vec3 r_next = {
        r.x + (h / 6.0) * (kr1.x + 2.0 * kr2.x + 2.0 * kr3.x + kr4.x),
        r.y + (h / 6.0) * (kr1.y + 2.0 * kr2.y + 2.0 * kr3.y + kr4.y),
        r.z + (h / 6.0) * (kr1.z + 2.0 * kr2.z + 2.0 * kr3.z + kr4.z),
    };
    Vec3 u_next = {
        u.x + (h / 6.0) * (ku1.x + 2.0 * ku2.x + 2.0 * ku3.x + ku4.x),
        u.y + (h / 6.0) * (ku1.y + 2.0 * ku2.y + 2.0 * ku3.y + ku4.y),
        u.z + (h / 6.0) * (ku1.z + 2.0 * ku2.z + 2.0 * ku3.z + ku4.z),
    };
    const double unorm = std::sqrt(u_next.x * u_next.x + u_next.y * u_next.y + u_next.z * u_next.z);
    u_next = {u_next.x / unorm, u_next.y / unorm, u_next.z / unorm};

    const double next_r2 = r_next.x * r_next.x + r_next.y * r_next.y;
    if (next_r2 > prev_r2) break;
    r = r_next;
    u = u_next;
    prev_r2 = next_r2;
  }
  return {r.x, r.y, r.z, u.x * p_mag, u.y * p_mag, u.z * p_mag, q};
}

}  // namespace

int main() {
  constexpr double bz = 3.8;
  constexpr double m_pi = 0.13957039;
  constexpr double m_ks = 0.497611;

  // Test 1: Strongly asymmetric, off-axis Ks -> pi+ pi- decay integrated by independent Lorentz RK4!
  // Compute exact 2-body kinematics with unequal lab momenta at SV = (7.2, 6.9, 4.3) cm (~9.97 cm radius)
  const double phi0 = 0.765;
  const Vec3 r_sv = {9.97 * std::cos(phi0), 9.97 * std::sin(phi0), 4.30};

  // Boost Ks rest-frame back-to-back pions (p* = 0.206022 GeV) asymmetrically along Ks flight direction
  const double p_star = std::sqrt(0.25 * m_ks * m_ks - m_pi * m_pi);
  const double cos_th = 0.62;  // Asymmetric decay angle -> p1 != p2!
  const double sin_th = std::sqrt(1.0 - cos_th * cos_th);
  const double p_ks = 5.40;
  const double e_ks = std::sqrt(p_ks * p_ks + m_ks * m_ks);
  const double beta = p_ks / e_ks;
  const double gamma = e_ks / m_ks;
  const double e_star = 0.5 * m_ks;

  const double pl1 = gamma * (p_star * cos_th + beta * e_star);
  const double pt1 = p_star * sin_th;
  const double pl2 = gamma * (-p_star * cos_th + beta * e_star);
  const double pt2 = -p_star * sin_th;

  // Rotate transverse plane by phi0 and add realistic longitudinal dip
  const Vec3 p1_sv = {pl1 * std::cos(phi0) - pt1 * std::sin(phi0),
                      pl1 * std::sin(phi0) + pt1 * std::cos(phi0), 1.35};
  // Adjust m_ks with common z boost? Wait: keep exact 3D boost along (cos(phi0)*cos(dip), sin(phi0)*cos(dip), sin(dip))!
  const double dip = 0.28;
  const Vec3 dir_l = {std::cos(dip) * std::cos(phi0), std::cos(dip) * std::sin(phi0), std::sin(dip)};
  const Vec3 dir_t = {-std::sin(phi0), std::cos(phi0), 0.0};
  const Vec3 p_pos_sv = {pl1 * dir_l.x + pt1 * dir_t.x, pl1 * dir_l.y + pt1 * dir_t.y, pl1 * dir_l.z + pt1 * dir_t.z};
  const Vec3 p_neg_sv = {pl2 * dir_l.x + pt2 * dir_t.x, pl2 * dir_l.y + pt2 * dir_t.y, pl2 * dir_l.z + pt2 * dir_t.z};
  (void)p1_sv;

  const Vec3 sv_3d = {9.97 * dir_l.x / std::cos(dip), 9.97 * dir_l.y / std::cos(dip), 9.97 * std::tan(dip)};
  (void)r_sv;

  const auto h_pos = integrateLorentzRK4ToBeamlinePCA(sv_3d, p_pos_sv, +1, bz);
  const auto h_neg = integrateLorentzRK4ToBeamlinePCA(sv_3d, p_neg_sv, -1, bz);

  // Verify strong momentum asymmetry (p_pos ~ 4.4 GeV vs p_neg ~ 1.4 GeV)
  assert(std::hypot(h_pos.px, h_pos.py) > 2.5 * std::hypot(h_neg.px, h_neg.py));

  const auto res = displaced_trk::evaluateFastCirclePair(h_pos, h_neg, bz, 0.20, 2.0, 62.0);
  assert(res.passed);
  assert(std::abs(res.x_vtx_cm - sv_3d.x) < 0.02);
  assert(std::abs(res.y_vtx_cm - sv_3d.y) < 0.02);
  assert(std::abs(res.z_vtx_cm - sv_3d.z) < 0.02);
  assert(std::abs(res.mass_pipi_gev - m_ks) < 0.002);

  // Verify sign sensitivity: flipping Bz -> -Bz on this asymmetric off-axis pair MUST fail vertex recovery!
  const auto res_wrong_sign = displaced_trk::evaluateFastCirclePair(h_pos, h_neg, -bz, 0.20, 2.0, 62.0);
  const bool wrong_recovered_sv =
      res_wrong_sign.passed &&
      (std::hypot(res_wrong_sign.x_vtx_cm - sv_3d.x, res_wrong_sign.y_vtx_cm - sv_3d.y) < 0.5);
  assert(!wrong_recovered_sv);

  // Test 2: Diverging circles curving away from each other (dca2d = 10.0 cm > 0.20 cm) must be rejected
  displaced_trk::Helix2D h_far1{0.0, -5.0, 0.0, 4.0, 0.0, 0.0, +1};
  displaced_trk::Helix2D h_far2{0.0, 5.0, 0.0, 4.0, 0.0, 0.0, -1};
  const auto res_rej = displaced_trk::evaluateFastCirclePair(h_far1, h_far2, bz, 0.20, 2.0, 62.0);
  assert(!res_rej.passed);
  assert(res_rej.dca2d_cm > 9.9);

  const double r2d_rec = std::hypot(res.x_vtx_cm, res.y_vtx_cm);
  std::cout << "[OK] C++17 FastCircleFilter RK4 asymmetric & wrong-sign sensitivity tests passed (SV r2d="
            << r2d_rec << " cm, m_pipi=" << res.mass_pipi_gev << " GeV).\n";
  return 0;
}
```

### `tests/test_jet_and_cov_helpers.cpp`
```cpp
// Local C++17 unit test compiling cmssw_ntuplizer/plugins/AnalyzerHelpers.h against:
//   1. Verbatim CMSSW_15_0_6 pat::Jet::getPairDiscri() return type
//      (`const std::vector<std::pair<std::string, float>>&`, Jet.h:203 — no PairDiscriVector alias!).
//   2. Single-precision float32 15-element symmetric covariance packing (matching reco::TrackBase)
//      including GPT's rank-1 10000.0 block stress test where fixed +1e-4 underflows float32 ULP,
//      NaN recovery, and unrecoverable float32 overflow rejection (`valid == false`).

#include <array>
#include <cassert>
#include <cmath>
#include <iostream>
#include <limits>
#include <string>
#include <utility>
#include <vector>

#include "Math/SMatrix.h"
#include "../cmssw_ntuplizer/plugins/AnalyzerHelpers.h"

namespace mock_cmssw {

using CovMat5 = ROOT::Math::SMatrix<double, 5, 5, ROOT::Math::MatRepSym<double, 5>>;

// Mirrors CMSSW_15_0_6 DataFormats/PatCandidates/interface/Jet.h:203 & Jet.cc:353
class MockPatJet {
public:
  explicit MockPatJet(std::vector<std::pair<std::string, float>> pairs)
      : pairDiscriVector_(std::move(pairs)) {}

  const std::vector<std::pair<std::string, float> > & getPairDiscri() const {
    return pairDiscriVector_;
  }

  float bDiscriminator(const std::string& theLabel) const {
    float ret = -1000.f;
    for (int i = static_cast<int>(pairDiscriVector_.size()) - 1; i >= 0; --i) {
      if (pairDiscriVector_[i].first == theLabel) {
        ret = pairDiscriVector_[i].second;
        break;
      }
    }
    return ret;
  }

private:
  std::vector<std::pair<std::string, float>> pairDiscriVector_;
};

// Mirrors DataFormats/TrackReco/interface/TrackBase.h float cov_[15] packing
class MockRecoTrack {
public:
  MockRecoTrack() = default;
  explicit MockRecoTrack(const CovMat5& cov, bool force_nan_pack = false) {
    unsigned int idx = 0;
    for (unsigned int i = 0; i < 5; ++i) {
      for (unsigned int j = 0; j <= i; ++j) {
        cov_f32_[idx++] = force_nan_pack
                              ? std::numeric_limits<float>::quiet_NaN()
                              : static_cast<float>(cov(i, j));
      }
    }
  }

  CovMat5 covariance() const {
    CovMat5 m;
    unsigned int idx = 0;
    for (unsigned int i = 0; i < 5; ++i) {
      for (unsigned int j = 0; j <= i; ++j) {
        m(i, j) = static_cast<double>(cov_f32_[idx++]);
      }
    }
    return m;
  }

private:
  std::array<float, 15> cov_f32_{};
};

}  // namespace mock_cmssw

int main() {
  using mock_cmssw::CovMat5;
  using mock_cmssw::MockPatJet;
  using mock_cmssw::MockRecoTrack;

  // 1. Reverse BvsAll lookup parity with CMSSW_15_0_6 pat::Jet::getPairDiscri() & bDiscriminator()
  const std::string lbl = "pfUnifiedParticleTransformerAK4DiscriminatorsJetTags:BvsAll";
  MockPatJet jet_dup({
      {"otherTag:prob", 0.42f},
      {lbl, 0.05f},   // stale earlier tag
      {lbl, 0.83f},   // updated appended tag (CMSSW bDiscriminator returns this last match)
  });
  const auto res_dup = displaced_trk::lookupJetBDiscriminatorReverse(jet_dup.getPairDiscri(), lbl);
  assert(res_dup.found);
  assert(res_dup.match_count == 2);
  assert(std::abs(res_dup.value - static_cast<double>(jet_dup.bDiscriminator(lbl))) < 1e-7);
  assert(std::abs(res_dup.value - 0.83) < 1e-6);

  MockPatJet jet_miss({{"pfDeepFlavourJetTags:probb", 0.12f}});
  const auto res_miss = displaced_trk::lookupJetBDiscriminatorReverse(jet_miss.getPairDiscri(), lbl);
  assert(!res_miss.found);
  assert(res_miss.match_count == 0);

  // 2. Clean well-conditioned covariance passes untouched (`repaired == false`, `valid == true`)
  CovMat5 good_cov;
  for (unsigned int i = 0; i < 5; ++i) good_cov(i, i) = 1.0e-2 * (i + 1);
  auto clean_res = displaced_trk::regularizePackedTrackCovariance<MockRecoTrack>(
      good_cov, [](const CovMat5& c) { return MockRecoTrack(c); });
  assert(clean_res.valid);
  assert(!clean_res.repaired);

  // 3. GPT's exact float32 ULP underflow stress case:
  //    Rank-1 2x2 block of 10000.0 with unit spectator diagonals (ulp(10000.0f) = 9.765625e-4 > 1e-4!).
  CovMat5 rank1_10k;
  rank1_10k(0, 0) = 10000.0;
  rank1_10k(0, 1) = 10000.0;
  rank1_10k(1, 1) = 10000.0;
  rank1_10k(2, 2) = 1.0;
  rank1_10k(3, 3) = 1.0;
  rank1_10k(4, 4) = 1.0;
  auto r1_res = displaced_trk::regularizePackedTrackCovariance<MockRecoTrack>(
      rank1_10k, [](const CovMat5& c) { return MockRecoTrack(c); });
  assert(r1_res.repaired);
  assert(r1_res.valid);
  double min_eig_after = 0.0;
  assert(displaced_trk::checkSymMatrix5x5Eigen(r1_res.track.covariance(), min_eig_after));
  assert(min_eig_after > 0.0);

  // 4. NaN off-diagonal + negative eigenvalue recovery
  CovMat5 nan_cov = good_cov;
  nan_cov(0, 2) = std::numeric_limits<double>::quiet_NaN();
  nan_cov(3, 3) = -0.5;
  auto nan_res = displaced_trk::regularizePackedTrackCovariance<MockRecoTrack>(
      nan_cov, [](const CovMat5& c) { return MockRecoTrack(c); });
  assert(nan_res.repaired);
  assert(nan_res.valid);
  assert(displaced_trk::checkSymMatrix5x5Eigen(nan_res.track.covariance(), min_eig_after) && min_eig_after > 0.0);

  // 5. Unrecoverable broken packing (e.g. float32 overflow to Inf or persistent NaN) MUST return `valid == false`!
  CovMat5 huge_cov;
  for (unsigned int i = 0; i < 5; ++i) huge_cov(i, i) = 1.0e300;  // overflows float32 (max ~3.4e38) to +Inf!
  auto overflow_res = displaced_trk::regularizePackedTrackCovariance<MockRecoTrack>(
      huge_cov, [](const CovMat5& c) { return MockRecoTrack(c); });
  assert(!overflow_res.valid);

  auto forced_bad = displaced_trk::regularizePackedTrackCovariance<MockRecoTrack>(
      good_cov, [](const CovMat5& c) { return MockRecoTrack(c, true); });
  assert(!forced_bad.valid);

  std::cout << "[PASS] AnalyzerHelpers C++17 jet reverse-lookup & float32 covariance repair tests passed." << std::endl;
  return 0;
}
```

### `tests/test_pipeline_and_math.py`
```python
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
    evaluate_measurement_b_1d,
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
    def __init__(self, names: list[str]) -> None:
        self.names = names

    def size(self) -> int:
        return len(self.names)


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
    def __init__(self, hlt_names: list[str], met_names: list[str], jets: list[_MockJet]) -> None:
        self._hlt = _MockTrigProd(hlt_names)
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


if __name__ == "__main__":
    unittest.main()
```

### `outputs/tracking/synthetic_validation/toy_estimator_benchmarks.json`
```json
{
  "seed_manifest": "deterministic per-toy seeds in scripts/run_v7_toy_benchmarks.py",
  "width_bias_benchmarks": [
    {
      "truth_signal_model": "double_gaussian_truth",
      "signed_20pct_neg": false,
      "fail_over_pass_sigma": 0.5,
      "n_toys": 200,
      "true_f_ret": 0.9,
      "frozen_n_valid": 200,
      "frozen_mean": 0.8917,
      "frozen_sd": 0.0053,
      "frozen_bias": -0.0083,
      "free_n_valid": 200,
      "free_hit_fail_sigma_bound_count": 49,
      "free_mean": 0.89975,
      "free_sd": 0.00428,
      "free_bias": -0.00025
    },
    {
      "truth_signal_model": "double_gaussian_truth",
      "signed_20pct_neg": false,
      "fail_over_pass_sigma": 1.0,
      "n_toys": 200,
      "true_f_ret": 0.9,
      "frozen_n_valid": 200,
      "frozen_mean": 0.90054,
      "frozen_sd": 0.00534,
      "frozen_bias": 0.00054,
      "free_n_valid": 200,
      "free_hit_fail_sigma_bound_count": 0,
      "free_mean": 0.89975,
      "free_sd": 0.00717,
      "free_bias": -0.00025
    },
    {
      "truth_signal_model": "double_gaussian_truth",
      "signed_20pct_neg": false,
      "fail_over_pass_sigma": 2.0,
      "n_toys": 200,
      "true_f_ret": 0.9,
      "frozen_n_valid": 200,
      "frozen_mean": 0.93825,
      "frozen_sd": 0.00784,
      "frozen_bias": 0.03825,
      "free_n_valid": 200,
      "free_hit_fail_sigma_bound_count": 0,
      "free_mean": 0.89957,
      "free_sd": 0.01633,
      "free_bias": -0.00043
    },
    {
      "truth_signal_model": "double_gaussian_truth",
      "signed_20pct_neg": false,
      "fail_over_pass_sigma": 4.0,
      "n_toys": 200,
      "true_f_ret": 0.9,
      "frozen_n_valid": 106,
      "frozen_mean": 0.97434,
      "frozen_sd": 0.0042,
      "frozen_bias": 0.07434,
      "free_n_valid": 192,
      "free_hit_fail_sigma_bound_count": 99,
      "free_mean": 0.90186,
      "free_sd": 0.02833,
      "free_bias": 0.00186
    },
    {
      "truth_signal_model": "double_gaussian_truth",
      "signed_20pct_neg": true,
      "fail_over_pass_sigma": 0.5,
      "n_toys": 200,
      "true_f_ret": 0.9,
      "frozen_n_valid": 200,
      "frozen_mean": 0.89807,
      "frozen_sd": 0.01058,
      "frozen_bias": -0.00193,
      "free_n_valid": 200,
      "free_hit_fail_sigma_bound_count": 57,
      "free_mean": 0.89897,
      "free_sd": 0.00876,
      "free_bias": -0.00103
    },
    {
      "truth_signal_model": "double_gaussian_truth",
      "signed_20pct_neg": true,
      "fail_over_pass_sigma": 1.0,
      "n_toys": 200,
      "true_f_ret": 0.9,
      "frozen_n_valid": 200,
      "frozen_mean": 0.89908,
      "frozen_sd": 0.00897,
      "frozen_bias": -0.00092,
      "free_n_valid": 200,
      "free_hit_fail_sigma_bound_count": 0,
      "free_mean": 0.89823,
      "free_sd": 0.0111,
      "free_bias": -0.00177
    },
    {
      "truth_signal_model": "double_gaussian_truth",
      "signed_20pct_neg": true,
      "fail_over_pass_sigma": 2.0,
      "n_toys": 200,
      "true_f_ret": 0.9,
      "frozen_n_valid": 200,
      "frozen_mean": 0.93797,
      "frozen_sd": 0.01071,
      "frozen_bias": 0.03797,
      "free_n_valid": 200,
      "free_hit_fail_sigma_bound_count": 0,
      "free_mean": 0.89692,
      "free_sd": 0.02141,
      "free_bias": -0.00308
    },
    {
      "truth_signal_model": "double_gaussian_truth",
      "signed_20pct_neg": true,
      "fail_over_pass_sigma": 4.0,
      "n_toys": 200,
      "true_f_ret": 0.9,
      "frozen_n_valid": 85,
      "frozen_mean": 0.96934,
      "frozen_sd": 0.00514,
      "frozen_bias": 0.06934,
      "free_n_valid": 167,
      "free_hit_fail_sigma_bound_count": 81,
      "free_mean": 0.90317,
      "free_sd": 0.03828,
      "free_bias": 0.00317
    },
    {
      "truth_signal_model": "single_gaussian_truth",
      "signed_20pct_neg": false,
      "fail_over_pass_sigma": 1.0,
      "n_toys": 200,
      "true_f_ret": 0.9,
      "frozen_n_valid": 200,
      "frozen_mean": 0.89914,
      "frozen_sd": 0.00492,
      "frozen_bias": -0.00086,
      "free_n_valid": 200,
      "free_hit_fail_sigma_bound_count": 0,
      "free_mean": 0.89763,
      "free_sd": 0.00613,
      "free_bias": -0.00237
    },
    {
      "truth_signal_model": "single_gaussian_truth",
      "signed_20pct_neg": false,
      "fail_over_pass_sigma": 2.0,
      "n_toys": 200,
      "true_f_ret": 0.9,
      "frozen_n_valid": 200,
      "frozen_mean": 0.93533,
      "frozen_sd": 0.00648,
      "frozen_bias": 0.03533,
      "free_n_valid": 200,
      "free_hit_fail_sigma_bound_count": 0,
      "free_mean": 0.89209,
      "free_sd": 0.01429,
      "free_bias": -0.00791
    },
    {
      "truth_signal_model": "single_gaussian_truth",
      "signed_20pct_neg": true,
      "fail_over_pass_sigma": 1.0,
      "n_toys": 200,
      "true_f_ret": 0.9,
      "frozen_n_valid": 200,
      "frozen_mean": 0.89833,
      "frozen_sd": 0.00888,
      "frozen_bias": -0.00167,
      "free_n_valid": 200,
      "free_hit_fail_sigma_bound_count": 0,
      "free_mean": 0.89623,
      "free_sd": 0.01043,
      "free_bias": -0.00377
    },
    {
      "truth_signal_model": "single_gaussian_truth",
      "signed_20pct_neg": true,
      "fail_over_pass_sigma": 2.0,
      "n_toys": 200,
      "true_f_ret": 0.9,
      "frozen_n_valid": 200,
      "frozen_mean": 0.93493,
      "frozen_sd": 0.00883,
      "frozen_bias": 0.03493,
      "free_n_valid": 200,
      "free_hit_fail_sigma_bound_count": 0,
      "free_mean": 0.88927,
      "free_sd": 0.01817,
      "free_bias": -0.01073
    }
  ],
  "zero_fail_and_duplication_check": {
    "n_toys": 300,
    "true_f_ret": 1.0,
    "pass_sig": 180,
    "pass_bkg": 700,
    "fail_sig": 0,
    "fail_uniform_bkg": 100,
    "independent_false_valid_count": 1,
    "independent_false_valid_rate": 0.00333,
    "independent_wilson_ci95": [
      0.00059,
      0.01864
    ],
    "duplicated_legs_unclustered_false_valid_count": 11,
    "duplicated_legs_unclustered_rate": 0.03667,
    "duplicated_legs_v7_clustered_false_valid_count": 1,
    "duplicated_legs_v7_clustered_rate": 0.00333,
    "duplicated_legs_v7_clustered_wilson_ci95": [
      0.00059,
      0.01864
    ],
    "diag_lb_le_truth_count": 300
  },
  "sparse_bin_truncation_bias_check": {
    "n_toys": 120,
    "true_f_ret": 0.9,
    "scenario": "180_pass_20_fail_sig_700_100_bkg_2x_fail_sigma",
    "ungated_2p5sd_only_valid_count": 40,
    "ungated_2p5sd_only_mean_f_ret": 0.84676,
    "ungated_2p5sd_only_selection_bias": -0.05324,
    "mean_diagnostic_est_gate_truncation_bias": -0.05227,
    "v7_precision_gated_valid_count": 8,
    "v7_rejected_underpowered_sparse_fail_count": 32
  },
  "two_leg_vs_single_leg_benchmark": {
    "n_requested_toys": 1000,
    "n_valid_toys": 1000,
    "n_bootstrap_per_toy": 40,
    "true_f_ret": 0.9,
    "threshold_norm_ppf": 1.2815516,
    "latent_gaussian_rho_injected": 0.1444,
    "empirical_binary_pass_pearson_rho_mean": 0.05468,
    "both_legs_mean": 0.8988,
    "both_legs_sd": 0.00905,
    "both_legs_bias": -0.0012,
    "both_legs_unclustered_analytic_68pct_coverage": 0.624,
    "both_legs_unclustered_analytic_wilson_ci95": [
      0.59356,
      0.65349
    ],
    "both_legs_v7_clustered_analytic_68pct_coverage": 0.673,
    "both_legs_v7_clustered_analytic_wilson_ci95": [
      0.64331,
      0.70137
    ],
    "both_legs_cluster_bootstrap_68pct_coverage": 0.667,
    "both_legs_cluster_bootstrap_wilson_ci95": [
      0.6372,
      0.69552
    ],
    "pos_leg_only_mean": 0.89938,
    "pos_leg_only_sd": 0.01237,
    "pos_leg_only_bias": -0.00062,
    "pos_leg_only_bootstrap_68pct_coverage": 0.649,
    "pos_leg_only_bootstrap_wilson_ci95": [
      0.6189,
      0.67796
    ]
  },
  "shared_track_arbitration_source_bias_benchmark": {
    "n_toys": 200,
    "lost_track_chi2_inflation_factor": 1.5,
    "shared_track_event_fraction": 0.3,
    "true_f_mc": 0.9,
    "true_ratio_data_mc": 0.98,
    "arbitrated_f_mc_mean": 0.9018,
    "arbitrated_f_mc_bias": 0.0018,
    "unarbitrated_f_mc_mean": 0.89832,
    "arbitrated_ratio_mean": 0.98004,
    "arbitrated_ratio_sd": 0.01498,
    "arbitrated_ratio_bias": 4e-05,
    "unarbitrated_ratio_mean": 0.98098,
    "unarbitrated_ratio_bias": 0.00098
  },
  "diag_lb_coverage_benchmarks": {
    "sub5_poisson_and_tail_grids": [
      {
        "y_pass_true": 500,
        "signed_20pct_neg": false,
        "mean_fail_sig": 0.0,
        "true_f_ret": 1.0,
        "n_toys": 200,
        "sub5_branch_fraction": 0.995,
        "bound_available_fraction": 1.0,
        "conditional_coverage_given_available": 1.0
      },
      {
        "y_pass_true": 500,
        "signed_20pct_neg": false,
        "mean_fail_sig": 0.8,
        "true_f_ret": 0.998403,
        "n_toys": 200,
        "sub5_branch_fraction": 0.98,
        "bound_available_fraction": 1.0,
        "conditional_coverage_given_available": 1.0
      },
      {
        "y_pass_true": 500,
        "signed_20pct_neg": false,
        "mean_fail_sig": 2.0,
        "true_f_ret": 0.996016,
        "n_toys": 200,
        "sub5_branch_fraction": 0.87,
        "bound_available_fraction": 1.0,
        "conditional_coverage_given_available": 1.0
      },
      {
        "y_pass_true": 500,
        "signed_20pct_neg": false,
        "mean_fail_sig": 3.2,
        "true_f_ret": 0.993641,
        "n_toys": 200,
        "sub5_branch_fraction": 0.605,
        "bound_available_fraction": 1.0,
        "conditional_coverage_given_available": 0.97
      },
      {
        "y_pass_true": 500,
        "signed_20pct_neg": true,
        "mean_fail_sig": 0.0,
        "true_f_ret": 1.0,
        "n_toys": 200,
        "sub5_branch_fraction": 0.995,
        "bound_available_fraction": 1.0,
        "conditional_coverage_given_available": 1.0
      },
      {
        "y_pass_true": 500,
        "signed_20pct_neg": true,
        "mean_fail_sig": 0.8,
        "true_f_ret": 0.998403,
        "n_toys": 200,
        "sub5_branch_fraction": 0.92,
        "bound_available_fraction": 1.0,
        "conditional_coverage_given_available": 1.0
      },
      {
        "y_pass_true": 500,
        "signed_20pct_neg": true,
        "mean_fail_sig": 2.0,
        "true_f_ret": 0.996016,
        "n_toys": 200,
        "sub5_branch_fraction": 0.58,
        "bound_available_fraction": 1.0,
        "conditional_coverage_given_available": 1.0
      },
      {
        "y_pass_true": 500,
        "signed_20pct_neg": true,
        "mean_fail_sig": 3.2,
        "true_f_ret": 0.993641,
        "n_toys": 200,
        "sub5_branch_fraction": 0.25,
        "bound_available_fraction": 1.0,
        "conditional_coverage_given_available": 0.995
      },
      {
        "y_pass_true": 35,
        "signed_20pct_neg": false,
        "mean_fail_sig": 0.0,
        "true_f_ret": 1.0,
        "n_toys": 200,
        "sub5_branch_fraction": 1.0,
        "bound_available_fraction": 1.0,
        "conditional_coverage_given_available": 1.0
      },
      {
        "y_pass_true": 35,
        "signed_20pct_neg": false,
        "mean_fail_sig": 0.8,
        "true_f_ret": 0.977654,
        "n_toys": 200,
        "sub5_branch_fraction": 0.99,
        "bound_available_fraction": 1.0,
        "conditional_coverage_given_available": 1.0
      },
      {
        "y_pass_true": 35,
        "signed_20pct_neg": false,
        "mean_fail_sig": 2.0,
        "true_f_ret": 0.945946,
        "n_toys": 200,
        "sub5_branch_fraction": 0.875,
        "bound_available_fraction": 1.0,
        "conditional_coverage_given_available": 1.0
      },
      {
        "y_pass_true": 35,
        "signed_20pct_neg": false,
        "mean_fail_sig": 3.2,
        "true_f_ret": 0.91623,
        "n_toys": 200,
        "sub5_branch_fraction": 0.655,
        "bound_available_fraction": 1.0,
        "conditional_coverage_given_available": 1.0
      },
      {
        "y_pass_true": 35,
        "signed_20pct_neg": true,
        "mean_fail_sig": 0.0,
        "true_f_ret": 1.0,
        "n_toys": 200,
        "sub5_branch_fraction": 0.995,
        "bound_available_fraction": 1.0,
        "conditional_coverage_given_available": 1.0
      },
      {
        "y_pass_true": 35,
        "signed_20pct_neg": true,
        "mean_fail_sig": 0.8,
        "true_f_ret": 0.977654,
        "n_toys": 200,
        "sub5_branch_fraction": 0.915,
        "bound_available_fraction": 1.0,
        "conditional_coverage_given_available": 1.0
      },
      {
        "y_pass_true": 35,
        "signed_20pct_neg": true,
        "mean_fail_sig": 2.0,
        "true_f_ret": 0.945946,
        "n_toys": 200,
        "sub5_branch_fraction": 0.56,
        "bound_available_fraction": 1.0,
        "conditional_coverage_given_available": 1.0
      },
      {
        "y_pass_true": 35,
        "signed_20pct_neg": true,
        "mean_fail_sig": 3.2,
        "true_f_ret": 0.91623,
        "n_toys": 200,
        "sub5_branch_fraction": 0.29,
        "bound_available_fraction": 1.0,
        "conditional_coverage_given_available": 1.0
      }
    ],
    "four_in_peak_fail_check": {
      "status": "insufficient_fail_probes",
      "y_fail_diag_ub": 9.05087,
      "f_ret_diag_lb": 0.980705,
      "true_f_ret": 0.992063,
      "is_conservative_le_truth": true
    },
    "four_in_tail_0p5236_fail_check": {
      "status": "insufficient_fail_probes",
      "y_fail_diag_ub": 9.05087,
      "f_ret_diag_lb": 0.980705,
      "true_f_ret": 0.992063,
      "is_conservative_le_truth": true
    }
  },
  "elapsed_seconds": 76.51
}
```

### `outputs/tracking/synthetic_validation/pilot_cutflow_summary.csv`
```csv
step,data_count,mc_raw_unweighted_count,mc_prefilter_gen_sumw,mc_shape_norm_sumw
0_sum_of_shard_visited_input_events_pre_dedup,280406,532000,351120.0,351120.0
1_selected_z_before_stream_dedup,20029,38000,351120.0,1158.44
2_unique_z_after_stream_dedup,16000,38000,351120.0,1158.44
2a_certified_unique_z_incl_0cand,16000,38000,351120.0,1158.44
2b_of_which_zero_v0_z_events,12199,28826,351120.0,875.55
3_tight_muons_z10_met_and_upart_bvsall_veto,14155,33672,351120.0,1028.21
4_lambda_competing_v0_excluded,201,533,351120.0,16.18
5_selected_in_jet_k0s_candidates_arbitrated,3377,8179,351120.0,254.86
5a_fitted_in_jet_k0s_signal_yield,2982.51,8179,351120.0,225.03
5b_selected_out_of_jet_k0s_candidates,911,2275,351120.0,70.77
6_stage_b_arbitrated_loose_probes_pt_raw_gt_1gev_pass,4562,11099,351120.0,344.63
7_stage_b_arbitrated_loose_probes_pt_raw_gt_1gev_fail,648,1421,351120.0,44.06
```

### `outputs/tracking/synthetic_validation/pilot_measurement_a_radial.csv`
```csv
bin_index,r_min_cm,r_max_cm,valid,status,valid_boot_fraction,raw_data,raw_mc,y_data,y_mc,double_ratio,double_ratio_analytic_err,double_ratio_boot_err,double_ratio_paired_sideband,double_ratio_alt_pointing_0p990,double_ratio_parent_reweighted,double_ratio_alt_ref_0p40_1p00
0,0.050,0.150,True,ok,1.000000,141,398,129.570009,10.283733,1.095034,0.174005,0.190457,1.059875,1.128873,1.093899,0.927580
1,0.150,0.400,True,reference_bin,1.000000,230,626,203.637772,17.698326,1.000000,0.000000,0.000000,1.000000,1.000000,1.000000,0.847079
2,0.400,1.000,True,ok,1.000000,561,1319,497.383781,36.617567,1.180527,0.137743,0.163287,1.139542,1.185927,1.185036,1.000000
3,1.000,2.900,True,ok,1.000000,1143,2749,1009.493747,74.538992,1.177047,0.126340,0.152624,1.152969,1.172558,1.175952,0.997052
4,2.900,6.800,True,ok,1.000000,984,2255,861.412438,63.684257,1.175582,0.128005,0.153068,1.142275,1.182147,1.173510,0.995811
5,6.800,16.000,True,ok,1.000000,303,786,260.792881,20.087794,1.128333,0.150590,0.158934,1.100171,1.088359,1.120818,0.955788
6,16.000,30.000,False,"insufficient_data(d:ok,m:ok)|boot_valid_frac=0.00",0.000000,15,46,4.921613,0.857593,,,,,,,
```

### `outputs/tracking/synthetic_validation/pilot_measurement_b_retention.csv`
```csv
axis_name,bin_index,low_edge,high_edge,valid,status,valid_boot_fraction,raw_data_pass,raw_data_fail,raw_mc_pass,raw_mc_fail,y_data_pass,y_data_fail,sigma_data_pass,sigma_data_fail,hit_data_fail_sigma_bound,f_data,f_data_analytic_err,f_data_boot_err,f_data_diag_lb,est_gate_truncation_bias_f_data,y_mc_pass,y_mc_fail,sigma_mc_pass,sigma_mc_fail,hit_mc_fail_sigma_bound,f_mc,f_mc_analytic_err,f_mc_boot_err,f_mc_diag_lb,est_gate_truncation_bias_f_mc,gate_bias_warning,ratio_data_mc,ratio_analytic_err,ratio_boot_err,ratio_partner_tagged,ratio_paired_sideband,ratio_excl_2024_pixel_win,ratio_unarbitrated_all_pairs,ratio_pos_leg_only,ratio_alt_tail_shape,ratio_frozen_equal_sigma
abs_dxy,0,0.0000,0.0100,True,ok,0.987500,245,30,640,82,217.068263,28.133597,0.004090,0.004291,False,0.885264,0.023723,0.023696,0.820864,-0.006076,18.824018,1.894136,0.004090,0.005690,False,0.908576,0.018649,0.016660,0.863836,-0.004290,False,0.974342,0.032889,0.030265,1.013579,0.968009,0.981941,0.966385,,0.976819,0.962935
abs_dxy,1,0.0100,0.0300,True,ok,0.987500,410,51,1060,86,368.236356,36.844091,0.004090,0.005690,False,0.909045,0.016848,0.018474,0.847798,-0.001857,27.244335,2.536515,0.004090,0.004941,False,0.914827,0.013018,0.011791,0.871414,-0.000084,False,0.993679,0.023219,0.024251,1.020222,0.978002,0.989360,0.995455,0.957091,0.995318,0.999029
abs_dxy,2,0.0300,0.0600,True,ok,1.000000,461,57,1126,108,404.736959,46.631649,0.003689,0.005343,False,0.896688,0.015962,0.015531,0.845828,-0.000196,32.168132,2.622877,0.004536,0.006945,False,0.924610,0.012636,0.012687,0.896053,-0.000412,False,0.969801,0.021764,0.022974,0.967698,0.960475,0.971387,0.970194,0.937082,0.972947,0.971960
abs_dxy,3,0.0600,0.1000,True,ok,1.000000,455,44,1091,108,418.102509,33.838655,0.004536,0.004617,False,0.925126,0.013873,0.012830,0.887771,-0.001374,30.632565,2.611516,0.004536,0.004030,False,0.921444,0.012156,0.012931,0.891106,-0.000105,False,1.003996,0.020052,0.017402,1.014582,0.991575,1.014249,1.004727,0.983041,1.000442,1.005045
abs_dxy,4,0.1000,0.2000,True,ok,1.000000,758,100,1841,224,691.356094,86.072482,0.004536,0.006061,False,0.889286,0.012321,0.011244,0.860717,-0.000000,49.635463,6.290863,0.004536,0.006945,False,0.887515,0.011535,0.010887,0.861113,-0.000000,False,1.001995,0.019035,0.016880,0.997528,0.999201,1.006270,1.002289,0.997866,1.013721,0.993452
abs_dxy,5,0.2000,0.5000,True,ok,1.000000,1105,157,2635,372,955.425863,141.536913,0.004090,0.005690,False,0.870974,0.011142,0.010058,0.844978,0.000000,72.921781,10.122019,0.004536,0.006061,False,0.878112,0.009752,0.011435,0.855173,0.000000,False,0.991871,0.016803,0.016400,0.986156,0.999017,0.992389,0.989708,0.998257,0.991435,0.990884
abs_dxy,6,0.5000,1.0000,True,ok,1.000000,1128,209,2706,441,967.424316,184.862615,0.004536,0.006945,False,0.839569,0.012519,0.012237,0.810289,0.000000,74.409415,11.868253,0.004536,0.005290,False,0.862441,0.010404,0.010415,0.834399,0.000000,False,0.973480,0.018671,0.019053,1.003024,0.985932,0.968707,0.964896,0.998009,0.966445,0.993714
dr_third,0,0.0000,0.0200,True,ok,1.000000,747,131,1842,300,649.598868,104.609770,0.004090,0.004941,False,0.861299,0.014558,0.013476,0.821918,-0.000000,47.944515,7.321278,0.004090,0.005690,False,0.867526,0.012577,0.012165,0.829031,0.000000,False,0.992822,0.022108,0.020568,,,,,,,
dr_third,1,0.0200,0.0500,True,ok,1.000000,1244,206,2987,473,1070.643217,185.438553,0.004090,0.005690,False,0.852367,0.011063,0.010708,0.826658,0.000000,81.040903,14.790855,0.004090,0.005690,False,0.845658,0.009933,0.008374,0.822753,0.000000,False,1.007934,0.017644,0.015440,,,,,,,
dr_third,2,0.0500,0.1000,True,ok,1.000000,1434,183,3545,350,1270.526665,165.635624,0.004090,0.006552,False,0.884668,0.009198,0.008037,0.863885,0.000000,98.762693,8.858322,0.004536,0.006061,False,0.917690,0.007432,0.007829,0.900747,0.000000,False,0.964016,0.012705,0.012689,,,,,,,
dr_third,3,0.1000,0.2000,True,ok,1.000000,878,105,2062,221,783.110866,92.903984,0.004536,0.006061,False,0.893947,0.011361,0.011331,0.859808,-0.000000,56.238568,5.375258,0.004090,0.005690,False,0.912759,0.010024,0.010422,0.889714,-0.000000,False,0.979390,0.016451,0.017375,,,,,,,
dr_third,4,0.2000,0.4000,False,insufficient_data(d:boundary_unresolved_fail_signal|m:ok),0.000000,65,6,180,24,51.329157,,0.003327,0.004200,False,,,,0.809545,,5.297386,0.720360,0.005578,0.006722,False,0.880294,0.035125,,0.754340,-0.034856,True,,,,,,,,,,
pt_raw,0,1.0000,2.0000,True,ok,1.000000,2272,311,5546,743,1986.565255,271.691845,0.004090,0.005690,False,0.879690,0.008034,0.005674,0.861827,0.000000,153.802040,19.124848,0.004536,0.005290,False,0.889405,0.006829,0.006930,0.873885,0.000000,False,0.989076,0.011801,0.011174,,,,,,,
pt_raw,1,2.0000,3.0000,True,ok,1.000000,1206,170,2896,366,1042.283752,154.573901,0.004090,0.005690,False,0.870850,0.010418,0.011224,0.846678,0.000000,80.112690,9.420865,0.004536,0.005290,False,0.894778,0.009161,0.007999,0.866690,0.000000,False,0.973258,0.015324,0.015771,,,,,,,
pt_raw,2,3.0000,5.0000,True,ok,1.000000,796,129,2004,237,703.149614,113.842399,0.004090,0.006552,False,0.860657,0.013302,0.014110,0.826352,0.000000,54.981095,6.031353,0.004536,0.005290,False,0.901146,0.010362,0.010356,0.868015,-0.000000,False,0.955070,0.018398,0.018867,,,,,,,
pt_raw,3,5.0000,10.0000,True,ok,0.987500,278,37,621,71,247.461807,27.809431,0.004090,0.004941,False,0.898974,0.020107,0.019995,0.820111,-0.003955,16.808405,1.933653,0.004536,0.005290,False,0.896828,0.018298,0.019445,0.839388,-0.001192,False,1.002393,0.030346,0.024978,,,,,,,
pt_raw,4,10.0000,20.0000,False,insufficient_data(d:insufficient_total_probes|m:insufficient_fail_probes),0.000000,10,1,32,4,,,,,False,,,,,,0.762816,,0.003689,,False,,,,0.520280,,False,,,,,,,,,,
pt_raw,5,20.0000,40.0000,False,insufficient_data(d:insufficient_total_probes|m:insufficient_total_probes),0.000000,0,0,0,0,,,,,False,,,,,,,,,,False,,,,,,False,,,,,,,,,,
abseta,0,0.0000,0.8000,True,ok,1.000000,1867,247,4494,579,1639.092351,213.916746,0.004090,0.005690,False,0.884557,0.008766,0.006462,0.864554,0.000000,122.629838,16.531511,0.004536,0.006061,False,0.881206,0.008083,0.008639,0.862805,0.000000,False,1.003803,0.013554,0.012010,,,,,,,
abseta,1,0.8000,1.3000,True,ok,1.000000,1139,168,2853,381,1008.123447,149.635704,0.004090,0.005690,False,0.870754,0.011127,0.010576,0.840635,0.000000,81.393543,9.939340,0.004090,0.004941,False,0.891175,0.009217,0.008982,0.869540,0.000000,False,0.977086,0.016063,0.015513,,,,,,,
abseta,2,1.3000,1.7000,True,ok,1.000000,938,142,2298,279,850.117432,133.060073,0.004536,0.006061,False,0.864663,0.012419,0.009704,0.835643,0.000000,63.461957,7.415189,0.004536,0.006061,False,0.895380,0.010202,0.010412,0.871265,0.000000,False,0.965694,0.017704,0.016203,,,,,,,
abseta,3,1.7000,2.4000,True,ok,1.000000,618,91,1454,182,520.710080,78.891560,0.004090,0.005690,False,0.868427,0.015499,0.013598,0.830745,-0.000000,36.653793,4.339976,0.004090,0.005690,False,0.894131,0.014040,0.014390,0.855318,-0.000004,False,0.971252,0.023089,0.020216,,,,,,,
dr_partner,0,0.0000,0.0500,False,insufficient_data(d:insufficient_total_probes|m:boundary_unresolved_fail_signal),0.000000,8,0,34,6,,,,,False,,,,,,0.375629,,0.002200,0.004200,False,,,,0.057640,,False,,,,,,,,,,
dr_partner,1,0.0500,0.1000,True,ok,1.000000,293,46,748,85,269.413242,39.630520,0.004090,0.005690,False,0.871764,0.023065,0.018416,0.801955,-0.001724,20.271828,2.215969,0.004090,0.005690,False,0.901459,0.018515,0.021049,0.853967,-0.001685,False,0.967059,0.032391,0.030590,,,,,,,
dr_partner,2,0.1000,0.2000,True,ok,1.000000,1574,232,3889,490,1373.964030,217.691583,0.004090,0.006552,False,0.863229,0.010139,0.008756,0.839134,0.000000,106.495391,14.020384,0.004536,0.005290,False,0.883663,0.008345,0.007066,0.862578,0.000000,False,0.976876,0.014723,0.012325,,,,,,,
dr_partner,3,0.2000,0.5000,True,ok,1.000000,2420,325,5810,755,2108.922221,273.591631,0.004090,0.004941,False,0.885167,0.007798,0.006868,0.864729,0.000000,161.896110,18.367553,0.004536,0.005290,False,0.898107,0.006847,0.006001,0.875255,0.000000,False,0.985591,0.011483,0.009845,,,,,,,
dr_partner,4,0.5000,1.5000,True,ok,0.950000,259,39,592,78,223.877057,26.227202,0.004090,0.004941,False,0.895135,0.021682,0.019307,0.802811,-0.005558,16.271205,1.359964,0.004090,0.003236,False,0.922866,0.017247,0.016733,0.856475,-0.006247,False,0.969951,0.029674,0.027795,,,,,,,
```

### `outputs/tracking/synthetic_validation/pilot_mc_injection_checks.csv`
```csv
test_name,injected_stage,primary_observable,expected_target_ratio,realized_core_thinning_ratio,paired_target_ratio,paired_target_boot_err,paired_target_pull_sd,paired_realized_pull_sd,unpaired_b_ratio,unpaired_b_boot_err,unpaired_a_high_r,unpaired_a_high_r_boot_err,unpaired_close_pair,unpaired_close_pair_boot_err,unpaired_target_pull_sd,unpaired_unity_pull_sd,paired_recovery_ok,unpaired_power_status,interpretation_note
1_host_jet_retention_drop,Physical-track PF link thinning: drop 6.0%,f_b,0.940000,0.936550,0.942192,0.005965,0.367391,0.945660,0.937660,0.009482,1.152464,0.146479,0.847488,0.079492,-0.246742,-6.574335,True,two_sample_compatible_le2sd_and_excludes_unity_ge2sd,"paired_ok=True (0.9422+-0.0060 vs prior 0.940 [+0.37 SD], realized_core=0.9366 [+0.95 SD]); two_sample=two_sample_compatible_le2sd_and_excludes_unity_ge2sd (target_pull=-0.25 SD, unity_pull=-6.57 SD); post-reco thinning tests estimator algebra only."
2_vertex_only_radial_drop,Post-reco candidate thinning: drop 14.0% at r_PV >= 1.0 cm,hir_over_ref,0.860000,0.893750,0.895631,0.012119,2.940186,0.155225,0.996639,0.010728,1.032183,0.171348,0.846659,0.067386,1.004873,0.187822,True,compatible_with_both_target_and_unity_underpowered,"paired_ok=True (0.8956+-0.0121 vs prior 0.860 [+2.94 SD], realized_core=0.8937 [+0.16 SD]); two_sample=compatible_with_both_target_and_unity_underpowered (target_pull=+1.00 SD, unity_pull=+0.19 SD); post-reco thinning tests estimator algebra only."
3_correlated_close_pair_drop,"Post-reco close-pair thinning: drop 15.0% at dR(pi+,pi-) < 0.15",close_over_iso,0.850000,0.830846,0.830948,0.026966,-0.706541,0.003779,0.993785,0.011279,1.192589,0.173157,0.704218,0.077853,-1.872536,-3.799249,True,two_sample_compatible_le2sd_and_excludes_unity_ge2sd,"paired_ok=True (0.8309+-0.0270 vs prior 0.850 [-0.71 SD], realized_core=0.8308 [+0.00 SD]); two_sample=two_sample_compatible_le2sd_and_excludes_unity_ge2sd (target_pull=-1.87 SD, unity_pull=-3.80 SD); post-reco thinning tests estimator algebra only."
```

### `outputs/tracking/synthetic_validation/pilot_signal_coverage.csv`
```csv
selection_label,track_count,denominator_count,track_share,zb_numerator_share,xb_numerator_share,observable_caveat
all_charged_B_descendants_truth_pt_gt_1,42591,42591,1.000000,1.000000,1.000000,Full signal denominator
benchmark_target_only_pions_abs_eta_lt_2p4,28844,42591,0.677232,0.522945,0.547204,Target reference only: species + |eta|<2.4 ceiling
benchmark_target_only_pions_truth_pt_1_to_10,23078,42591,0.541852,0.295488,0.330288,Target reference only: truth 1 < pT < 10 GeV
benchmark_target_only_pions_1_to_10_pf_matched_abs_dxy_lt_1cm,19610,42591,0.460426,0.252711,0.279849,"Target reference only (fixed 1-10 GeV benchmark, independent of whether control sample succeeded)"
benchmark_target_only_pions_1_to_10_missing_measured_dxy,3467,42591,0.081402,0.042775,0.050437,Target reference only: missing IP in 1-10 GeV
benchmark_target_only_pions_truth_pt_ge_10,5766,42591,0.135381,0.227457,0.216916,Target reference only: truth pT >= 10 GeV
measured_control_supported_1d_pt_slice,19610,42591,0.460426,0.252711,0.279849,Candidate 1D-supported target domain up to 10 GeV (uses truth pT & unexcluded-partner nearest_pf_dr; requires jointly populated 4D real-control cells before claiming 4D coverage)
non_pion_or_eta_ge_2p4_descendants,13747,42591,0.322768,0.477055,0.452796,Intrinsically uncovered by K0s -> pi+pi-
signal_tracks_in_2024_bpix_or_fpix_windows,932,42591,0.021883,0.021286,0.020987,2024 CMS-DP-2025-026 affected pixel footprint
signal_tracks_missing_nearest_pf_dr,6786,42591,0.159329,0.154386,0.159731,Missing reconstructed PF neighbour in signal table
```

### `outputs/tracking/synthetic_validation/pilot_full_summary.json`
```json
{
  "run_metadata": {
    "mode": "local-inference-validation",
    "engineering_status": "ok",
    "physics_support_status": "resolved_supported_bins",
    "supported_bins_summary": {
      "measurement_a": 5,
      "measurement_b_by_axis": {
        "abs_dxy": 7,
        "dr_third": 4,
        "pt_raw": 4,
        "abseta": 4,
        "dr_partner": 4
      }
    },
    "joint_covariance_status": {
      "radial_joint_cov_valid": true,
      "radial_n_common_replicas": 80,
      "retention_joint_cov_valid_by_axis": {
        "abs_dxy": true,
        "dr_third": true,
        "pt_raw": true,
        "abseta": true,
        "dr_partner": true
      },
      "retention_n_common_by_axis": {
        "abs_dxy": 78,
        "dr_third": 80,
        "pt_raw": 79,
        "abseta": 80,
        "dr_partner": 76
      }
    },
    "overall_outcome": "resolved_supported_bins",
    "resolved_input_files": {
      "muon0": "/Users/longwang/Documents/Antigravity/B fragmentation/.work/tracking/synthetic_validation/smoke_ntuples/smoke_muon0.root",
      "muon1": "/Users/longwang/Documents/Antigravity/B fragmentation/.work/tracking/synthetic_validation/smoke_ntuples/smoke_muon1.root",
      "dy_mc": "/Users/longwang/Documents/Antigravity/B fragmentation/.work/tracking/synthetic_validation/smoke_ntuples/smoke_dy_nlo.root"
    },
    "resolved_output_dir": "/Users/longwang/Documents/Antigravity/B fragmentation/outputs/tracking/synthetic_validation",
    "sample_origin": "synthetic_local_validation_harness (NOT real collision data)",
    "cmssw_reference_release": "CMSSW_15_0_6",
    "reference_bfrag_mr_commit": "67211db0cf516cc0142097f2b8ff97661a92bc64",
    "stage0_preflight_status": "not_applicable_synthetic",
    "golden_json_certification_status": "not_applicable_synthetic",
    "certified_input_lumisections_accepted": null,
    "certified_selected_z_lumisections": null,
    "n_bootstrap_replicas": 80,
    "mc_negative_weight_fraction": 0.1655,
    "mc_pu_weight_status": "unweighted_no_pu_file_requested",
    "mc_pu_file_resolved": null,
    "mc_pu_file_sha256": null,
    "mc_pu_correction_key": null,
    "per_shard_engineering_audits": [
      {
        "shard_label": "muon0",
        "is_mc": false,
        "engineering_ok": true,
        "failures": [],
        "file_size_bytes": 2277788,
        "n_processed_raw": 168392.0,
        "n_visited_lumis": 449,
        "n_selected_z_events": 12028,
        "n_v0_candidates": 4070,
        "event_audit": {
          "raw_events_visited": 168392.0,
          "hlt_product_missing": 0.0,
          "hlt_menu_missing_all_configured_paths": 0.0,
          "hlt_passed": 35362.0,
          "met_product_missing": 0.0,
          "met_flag_missing": 0.0,
          "met_genuine_veto": 44.0,
          "tight_zmumu_passed": 11680.0,
          "eligible_jet30_seen": 4873.0,
          "upart_bvsall_label_missing": 0.0,
          "upart_bvsall_score_invalid": 0.0,
          "upart_bvsall_genuine_veto": 372.0,
          "upart_bvsall_duplicate_label_jets": 0.0
        },
        "pf_identity_audit": {
          "total_seljet_daughter_links": 97440.0,
          "resolved_packed_pf": 97440.0,
          "resolved_lost_tracks": 0.0,
          "unresolved_or_other_product": 0.0,
          "ambiguous_lost_track_clones": 0.0,
          "multi_host_pf_key_overwrites": 0.0
        },
        "vtx_pair_audit": {
          "pool_pf_tracks": 6596.0,
          "pool_lost_tracks_pre_dedup": 1692.0,
          "pool_lost_tracks_removed_pf_clone": 14.0,
          "track_cov_repaired": 2.0,
          "pairs_pf_pf_attempted": 4377.0,
          "pairs_pf_pf_accepted": 2798.0,
          "pairs_pf_lost_attempted": 1472.0,
          "pairs_pf_lost_accepted": 880.0,
          "pairs_lost_lost_attempted": 698.0,
          "pairs_lost_lost_accepted": 392.0,
          "track_cov_irreparable_pf": 0.0,
          "track_cov_irreparable_lost": 0.0,
          "pairs_pre_dca_evaluated": 6667.0,
          "pairs_kalman_fit_failed": 8.0
        },
        "n_loose_probes_pt_gt_1gev": 3952
      },
      {
        "shard_label": "muon1",
        "is_mc": false,
        "engineering_ok": true,
        "failures": [],
        "file_size_bytes": 1513335,
        "n_processed_raw": 112014.0,
        "n_visited_lumis": 449,
        "n_selected_z_events": 8001,
        "n_v0_candidates": 2689,
        "event_audit": {
          "raw_events_visited": 112014.0,
          "hlt_product_missing": 0.0,
          "hlt_menu_missing_all_configured_paths": 0.0,
          "hlt_passed": 23523.0,
          "met_product_missing": 0.0,
          "met_flag_missing": 0.0,
          "met_genuine_veto": 30.0,
          "tight_zmumu_passed": 7792.0,
          "eligible_jet30_seen": 3238.0,
          "upart_bvsall_label_missing": 0.0,
          "upart_bvsall_score_invalid": 0.0,
          "upart_bvsall_genuine_veto": 260.0,
          "upart_bvsall_duplicate_label_jets": 0.0
        },
        "pf_identity_audit": {
          "total_seljet_daughter_links": 64666.0,
          "resolved_packed_pf": 64666.0,
          "resolved_lost_tracks": 0.0,
          "unresolved_or_other_product": 0.0,
          "ambiguous_lost_track_clones": 0.0,
          "multi_host_pf_key_overwrites": 0.0
        },
        "vtx_pair_audit": {
          "pool_pf_tracks": 4430.0,
          "pool_lost_tracks_pre_dedup": 1096.0,
          "pool_lost_tracks_removed_pf_clone": 14.0,
          "track_cov_repaired": 2.0,
          "pairs_pf_pf_attempted": 2942.0,
          "pairs_pf_pf_accepted": 1872.0,
          "pairs_pf_lost_attempted": 954.0,
          "pairs_pf_lost_accepted": 566.0,
          "pairs_lost_lost_attempted": 451.0,
          "pairs_lost_lost_accepted": 251.0,
          "track_cov_irreparable_pf": 0.0,
          "track_cov_irreparable_lost": 0.0,
          "pairs_pre_dca_evaluated": 4467.0,
          "pairs_kalman_fit_failed": 8.0
        },
        "n_loose_probes_pt_gt_1gev": 2605
      },
      {
        "shard_label": "dy_mc",
        "is_mc": true,
        "engineering_ok": true,
        "failures": [],
        "file_size_bytes": 7194406,
        "n_processed_raw": 532000.0,
        "n_visited_lumis": 449,
        "n_selected_z_events": 38000,
        "n_v0_candidates": 13180,
        "event_audit": {
          "raw_events_visited": 532000.0,
          "hlt_product_missing": 0.0,
          "hlt_menu_missing_all_configured_paths": 0.0,
          "hlt_passed": 111720.0,
          "met_product_missing": 0.0,
          "met_flag_missing": 0.0,
          "met_genuine_veto": 145.0,
          "tight_zmumu_passed": 36843.0,
          "eligible_jet30_seen": 15162.0,
          "upart_bvsall_label_missing": 0.0,
          "upart_bvsall_score_invalid": 0.0,
          "upart_bvsall_genuine_veto": 1166.0,
          "upart_bvsall_duplicate_label_jets": 0.0
        },
        "pf_identity_audit": {
          "total_seljet_daughter_links": 302372.0,
          "resolved_packed_pf": 302372.0,
          "resolved_lost_tracks": 0.0,
          "unresolved_or_other_product": 0.0,
          "ambiguous_lost_track_clones": 0.0,
          "multi_host_pf_key_overwrites": 0.0
        },
        "vtx_pair_audit": {
          "pool_pf_tracks": 21183.0,
          "pool_lost_tracks_pre_dedup": 5325.0,
          "pool_lost_tracks_removed_pf_clone": 14.0,
          "track_cov_repaired": 2.0,
          "pairs_pf_pf_attempted": 14229.0,
          "pairs_pf_pf_accepted": 9154.0,
          "pairs_pf_lost_attempted": 4566.0,
          "pairs_pf_lost_accepted": 2755.0,
          "pairs_lost_lost_attempted": 2236.0,
          "pairs_lost_lost_accepted": 1271.0,
          "track_cov_irreparable_pf": 0.0,
          "track_cov_irreparable_lost": 0.0,
          "pairs_pre_dca_evaluated": 21151.0,
          "pairs_kalman_fit_failed": 8.0
        },
        "n_loose_probes_pt_gt_1gev": 12520
      }
    ],
    "summed_shards_event_audit_data": {
      "raw_events_visited": 280406.0,
      "hlt_product_missing": 0.0,
      "hlt_menu_missing_all_configured_paths": 0.0,
      "hlt_passed": 58885.0,
      "met_product_missing": 0.0,
      "met_flag_missing": 0.0,
      "met_genuine_veto": 74.0,
      "tight_zmumu_passed": 19472.0,
      "eligible_jet30_seen": 8111.0,
      "upart_bvsall_label_missing": 0.0,
      "upart_bvsall_score_invalid": 0.0,
      "upart_bvsall_genuine_veto": 632.0,
      "upart_bvsall_duplicate_label_jets": 0.0
    },
    "event_audit_mc": {
      "raw_events_visited": 532000.0,
      "hlt_product_missing": 0.0,
      "hlt_menu_missing_all_configured_paths": 0.0,
      "hlt_passed": 111720.0,
      "met_product_missing": 0.0,
      "met_flag_missing": 0.0,
      "met_genuine_veto": 145.0,
      "tight_zmumu_passed": 36843.0,
      "eligible_jet30_seen": 15162.0,
      "upart_bvsall_label_missing": 0.0,
      "upart_bvsall_score_invalid": 0.0,
      "upart_bvsall_genuine_veto": 1166.0,
      "upart_bvsall_duplicate_label_jets": 0.0
    },
    "summed_shards_pf_identity_audit_data": {
      "total_seljet_daughter_links": 162106.0,
      "resolved_packed_pf": 162106.0,
      "resolved_lost_tracks": 0.0,
      "unresolved_or_other_product": 0.0,
      "ambiguous_lost_track_clones": 0.0,
      "multi_host_pf_key_overwrites": 0.0
    },
    "pf_identity_audit_mc": {
      "total_seljet_daughter_links": 302372.0,
      "resolved_packed_pf": 302372.0,
      "resolved_lost_tracks": 0.0,
      "unresolved_or_other_product": 0.0,
      "ambiguous_lost_track_clones": 0.0,
      "multi_host_pf_key_overwrites": 0.0
    },
    "summed_shards_vtx_pair_audit_data": {
      "pool_pf_tracks": 11026.0,
      "pool_lost_tracks_pre_dedup": 2788.0,
      "pool_lost_tracks_removed_pf_clone": 28.0,
      "track_cov_repaired": 4.0,
      "pairs_pf_pf_attempted": 7319.0,
      "pairs_pf_pf_accepted": 4670.0,
      "pairs_pf_lost_attempted": 2426.0,
      "pairs_pf_lost_accepted": 1446.0,
      "pairs_lost_lost_attempted": 1149.0,
      "pairs_lost_lost_accepted": 643.0,
      "track_cov_irreparable_pf": 0.0,
      "track_cov_irreparable_lost": 0.0,
      "pairs_pre_dca_evaluated": 11134.0,
      "pairs_kalman_fit_failed": 16.0
    },
    "vtx_pair_audit_mc": {
      "pool_pf_tracks": 21183.0,
      "pool_lost_tracks_pre_dedup": 5325.0,
      "pool_lost_tracks_removed_pf_clone": 14.0,
      "track_cov_repaired": 2.0,
      "pairs_pf_pf_attempted": 14229.0,
      "pairs_pf_pf_accepted": 9154.0,
      "pairs_pf_lost_attempted": 4566.0,
      "pairs_pf_lost_accepted": 2755.0,
      "pairs_lost_lost_attempted": 2236.0,
      "pairs_lost_lost_accepted": 1271.0,
      "track_cov_irreparable_pf": 0.0,
      "track_cov_irreparable_lost": 0.0,
      "pairs_pre_dca_evaluated": 21151.0,
      "pairs_kalman_fit_failed": 8.0
    },
    "fast_circle_same_event_retention_data": 0.995519,
    "fast_circle_same_event_retention_mc": 0.996568,
    "elapsed_seconds": 59.64
  },
  "cutflow": [
    {
      "step": "0_sum_of_shard_visited_input_events_pre_dedup",
      "data_count": 280406,
      "mc_raw_unweighted_count": 532000,
      "mc_prefilter_gen_sumw": 351120.0,
      "mc_shape_norm_sumw": 351120.0
    },
    {
      "step": "1_selected_z_before_stream_dedup",
      "data_count": 20029,
      "mc_raw_unweighted_count": 38000,
      "mc_prefilter_gen_sumw": 351120.0,
      "mc_shape_norm_sumw": 1158.44
    },
    {
      "step": "2_unique_z_after_stream_dedup",
      "data_count": 16000,
      "mc_raw_unweighted_count": 38000,
      "mc_prefilter_gen_sumw": 351120.0,
      "mc_shape_norm_sumw": 1158.44
    },
    {
      "step": "2a_certified_unique_z_incl_0cand",
      "data_count": 16000,
      "mc_raw_unweighted_count": 38000,
      "mc_prefilter_gen_sumw": 351120.0,
      "mc_shape_norm_sumw": 1158.44
    },
    {
      "step": "2b_of_which_zero_v0_z_events",
      "data_count": 12199,
      "mc_raw_unweighted_count": 28826,
      "mc_prefilter_gen_sumw": 351120.0,
      "mc_shape_norm_sumw": 875.55
    },
    {
      "step": "3_tight_muons_z10_met_and_upart_bvsall_veto",
      "data_count": 14155,
      "mc_raw_unweighted_count": 33672,
      "mc_prefilter_gen_sumw": 351120.0,
      "mc_shape_norm_sumw": 1028.21
    },
    {
      "step": "4_lambda_competing_v0_excluded",
      "data_count": 201,
      "mc_raw_unweighted_count": 533,
      "mc_prefilter_gen_sumw": 351120.0,
      "mc_shape_norm_sumw": 16.18
    },
    {
      "step": "5_selected_in_jet_k0s_candidates_arbitrated",
      "data_count": 3377,
      "mc_raw_unweighted_count": 8179,
      "mc_prefilter_gen_sumw": 351120.0,
      "mc_shape_norm_sumw": 254.86
    },
    {
      "step": "5a_fitted_in_jet_k0s_signal_yield",
      "data_count": 2982.51,
      "mc_raw_unweighted_count": 8179,
      "mc_prefilter_gen_sumw": 351120.0,
      "mc_shape_norm_sumw": 225.03
    },
    {
      "step": "5b_selected_out_of_jet_k0s_candidates",
      "data_count": 911,
      "mc_raw_unweighted_count": 2275,
      "mc_prefilter_gen_sumw": 351120.0,
      "mc_shape_norm_sumw": 70.77
    },
    {
      "step": "6_stage_b_arbitrated_loose_probes_pt_raw_gt_1gev_pass",
      "data_count": 4562,
      "mc_raw_unweighted_count": 11099,
      "mc_prefilter_gen_sumw": 351120.0,
      "mc_shape_norm_sumw": 344.63
    },
    {
      "step": "7_stage_b_arbitrated_loose_probes_pt_raw_gt_1gev_fail",
      "data_count": 648,
      "mc_raw_unweighted_count": 1421,
      "mc_prefilter_gen_sumw": 351120.0,
      "mc_shape_norm_sumw": 44.06
    }
  ],
  "measurement_a_radial": {
    "records": [
      {
        "bin_index": 0,
        "r_min_cm": 0.05,
        "r_max_cm": 0.15,
        "valid": true,
        "status": "ok",
        "raw_data": 141,
        "raw_mc": 398,
        "y_data": 129.5700086,
        "y_data_analytic_err": 12.0265653,
        "y_mc": 10.2837329,
        "y_mc_analytic_err": 0.8802296,
        "double_ratio": 1.0950339,
        "double_ratio_analytic_err": 0.174005,
        "double_ratio_boot_err": 0.1904566,
        "valid_boot_fraction": 1.0
      },
      {
        "bin_index": 1,
        "r_min_cm": 0.15,
        "r_max_cm": 0.4,
        "valid": true,
        "status": "reference_bin",
        "raw_data": 230,
        "raw_mc": 626,
        "y_data": 203.6377721,
        "y_data_analytic_err": 14.961674,
        "y_mc": 17.6983258,
        "y_mc_analytic_err": 1.1067456,
        "double_ratio": 1.0,
        "double_ratio_analytic_err": 0.0,
        "double_ratio_boot_err": 0.0,
        "valid_boot_fraction": 1.0
      },
      {
        "bin_index": 2,
        "r_min_cm": 0.4,
        "r_max_cm": 1.0,
        "valid": true,
        "status": "ok",
        "raw_data": 561,
        "raw_mc": 1319,
        "y_data": 497.383781,
        "y_data_analytic_err": 23.9603325,
        "y_mc": 36.6175668,
        "y_mc_analytic_err": 1.6313776,
        "double_ratio": 1.1805272,
        "double_ratio_analytic_err": 0.1377433,
        "double_ratio_boot_err": 0.163287,
        "valid_boot_fraction": 1.0
      },
      {
        "bin_index": 3,
        "r_min_cm": 1.0,
        "r_max_cm": 2.9,
        "valid": true,
        "status": "ok",
        "raw_data": 1143,
        "raw_mc": 2749,
        "y_data": 1009.4937474,
        "y_data_analytic_err": 34.5509189,
        "y_mc": 74.5389919,
        "y_mc_analytic_err": 2.4050272,
        "double_ratio": 1.1770474,
        "double_ratio_analytic_err": 0.12634,
        "double_ratio_boot_err": 0.1526242,
        "valid_boot_fraction": 1.0
      },
      {
        "bin_index": 4,
        "r_min_cm": 2.9,
        "r_max_cm": 6.8,
        "valid": true,
        "status": "ok",
        "raw_data": 984,
        "raw_mc": 2255,
        "y_data": 861.4124381,
        "y_data_analytic_err": 32.1586337,
        "y_mc": 63.684257,
        "y_mc_analytic_err": 2.1632508,
        "double_ratio": 1.1755819,
        "double_ratio_analytic_err": 0.1280046,
        "double_ratio_boot_err": 0.1530681,
        "valid_boot_fraction": 1.0
      },
      {
        "bin_index": 5,
        "r_min_cm": 6.8,
        "r_max_cm": 16.0,
        "valid": true,
        "status": "ok",
        "raw_data": 303,
        "raw_mc": 786,
        "y_data": 260.7928814,
        "y_data_analytic_err": 17.5602062,
        "y_mc": 20.0877938,
        "y_mc_analytic_err": 1.2656557,
        "double_ratio": 1.1283331,
        "double_ratio_analytic_err": 0.1505903,
        "double_ratio_boot_err": 0.1589342,
        "valid_boot_fraction": 1.0
      },
      {
        "bin_index": 6,
        "r_min_cm": 16.0,
        "r_max_cm": 30.0,
        "valid": false,
        "status": "insufficient_data(d:ok,m:ok)|boot_valid_frac=0.00",
        "raw_data": 15,
        "raw_mc": 46,
        "y_data": 4.9216125,
        "y_data_analytic_err": 2.4030295,
        "y_mc": 0.8575931,
        "y_mc_analytic_err": 0.2794703,
        "double_ratio": null,
        "double_ratio_analytic_err": null,
        "double_ratio_boot_err": null,
        "valid_boot_fraction": 0.0
      }
    ],
    "bootstrap_covariance_matrix": [
      [
        0.0362737,
        0.0,
        0.0178109,
        0.0185247,
        0.016946,
        0.0171045,
        null
      ],
      [
        0.0,
        0.0,
        0.0,
        0.0,
        0.0,
        0.0,
        null
      ],
      [
        0.0178109,
        0.0,
        0.0266627,
        0.0210173,
        0.0204493,
        0.017243,
        null
      ],
      [
        0.0185247,
        0.0,
        0.0210173,
        0.0232941,
        0.0200465,
        0.0179832,
        null
      ],
      [
        0.016946,
        0.0,
        0.0204493,
        0.0200465,
        0.0234299,
        0.016689,
        null
      ],
      [
        0.0171045,
        0.0,
        0.017243,
        0.0179832,
        0.016689,
        0.0252601,
        null
      ],
      [
        null,
        null,
        null,
        null,
        null,
        null,
        null
      ]
    ],
    "joint_covariance_valid": true,
    "n_common_valid_replicas": 80,
    "covariance_subset_note": "Each bin's double_ratio_boot_err is computed strictly on that bin's own valid bootstrap replicas (subset-invariant marginal SD), whereas bootstrap_covariance_matrix uses the common intersection of replicas valid across all accepted radial bins; sqrt(diag(joint_cov)) can therefore differ slightly from marginal boot_err whenever valid_boot_fraction < 1.0.",
    "variations": {
      "paired_sideband": [
        {
          "bin_index": 0,
          "r_min_cm": 0.05,
          "r_max_cm": 0.15,
          "valid": true,
          "status": "ok",
          "raw_data": 135,
          "raw_mc": 380,
          "y_data": 126.0,
          "y_data_analytic_err": 11.4236597,
          "y_mc": 10.1389838,
          "y_mc_analytic_err": 0.8726689,
          "double_ratio": 1.0598752,
          "double_ratio_analytic_err": 0.1686529,
          "double_ratio_boot_err": null,
          "valid_boot_fraction": null
        },
        {
          "bin_index": 1,
          "r_min_cm": 0.15,
          "r_max_cm": 0.4,
          "valid": true,
          "status": "reference_bin",
          "raw_data": 225,
          "raw_mc": 603,
          "y_data": 202.5,
          "y_data_analytic_err": 14.9582753,
          "y_mc": 17.2704488,
          "y_mc_analytic_err": 1.1240735,
          "double_ratio": 1.0,
          "double_ratio_analytic_err": 0.0,
          "double_ratio_boot_err": 0.0,
          "valid_boot_fraction": null
        },
        {
          "bin_index": 2,
          "r_min_cm": 0.4,
          "r_max_cm": 1.0,
          "valid": true,
          "status": "ok",
          "raw_data": 536,
          "raw_mc": 1272,
          "y_data": 488.0,
          "y_data_analytic_err": 23.6008474,
          "y_mc": 36.523126,
          "y_mc_analytic_err": 1.6585607,
          "double_ratio": 1.1395424,
          "double_ratio_analytic_err": 0.1352836,
          "double_ratio_boot_err": null,
          "valid_boot_fraction": null
        },
        {
          "bin_index": 3,
          "r_min_cm": 1.0,
          "r_max_cm": 2.9,
          "valid": true,
          "status": "ok",
          "raw_data": 1097,
          "raw_mc": 2618,
          "y_data": 987.5,
          "y_data_analytic_err": 35.0463978,
          "y_mc": 73.046252,
          "y_mc_analytic_err": 2.4804486,
          "double_ratio": 1.1529694,
          "double_ratio_analytic_err": 0.1268548,
          "double_ratio_boot_err": null,
          "valid_boot_fraction": null
        },
        {
          "bin_index": 4,
          "r_min_cm": 2.9,
          "r_max_cm": 6.8,
          "valid": true,
          "status": "ok",
          "raw_data": 933,
          "raw_mc": 2151,
          "y_data": 834.0,
          "y_data_analytic_err": 31.8747549,
          "y_mc": 62.2693096,
          "y_mc_analytic_err": 2.2434083,
          "double_ratio": 1.1422748,
          "double_ratio_analytic_err": 0.1274618,
          "double_ratio_boot_err": null,
          "valid_boot_fraction": null
        },
        {
          "bin_index": 5,
          "r_min_cm": 6.8,
          "r_max_cm": 16.0,
          "valid": true,
          "status": "ok",
          "raw_data": 278,
          "raw_mc": 746,
          "y_data": 251.0,
          "y_data_analytic_err": 16.8671278,
          "y_mc": 19.4577352,
          "y_mc_analytic_err": 1.2508523,
          "double_ratio": 1.1001706,
          "double_ratio_analytic_err": 0.1489957,
          "double_ratio_boot_err": null,
          "valid_boot_fraction": null
        },
        {
          "bin_index": 6,
          "r_min_cm": 16.0,
          "r_max_cm": 30.0,
          "valid": false,
          "status": "insufficient_data(d:ok_sideband,m:ok_sideband)",
          "raw_data": 14,
          "raw_mc": 45,
          "y_data": 11.0,
          "y_data_analytic_err": 3.5355339,
          "y_mc": 0.9113693,
          "y_mc_analytic_err": 0.3073761,
          "double_ratio": null,
          "double_ratio_analytic_err": null,
          "double_ratio_boot_err": null,
          "valid_boot_fraction": null
        }
      ],
      "alt_pointing_0p990": [
        {
          "bin_index": 0,
          "r_min_cm": 0.05,
          "r_max_cm": 0.15,
          "valid": true,
          "status": "ok",
          "raw_data": 149,
          "raw_mc": 421,
          "y_data": 133.0571447,
          "y_data_analytic_err": 12.1722667,
          "y_mc": 10.2873329,
          "y_mc_analytic_err": 0.8924436,
          "double_ratio": 1.1288733,
          "double_ratio_analytic_err": 0.1796401,
          "double_ratio_boot_err": null,
          "valid_boot_fraction": null
        },
        {
          "bin_index": 1,
          "r_min_cm": 0.15,
          "r_max_cm": 0.4,
          "valid": true,
          "status": "reference_bin",
          "raw_data": 238,
          "raw_mc": 657,
          "y_data": 205.9370083,
          "y_data_analytic_err": 15.0862611,
          "y_mc": 17.9739775,
          "y_mc_analytic_err": 1.1455213,
          "double_ratio": 1.0,
          "double_ratio_analytic_err": 0.0,
          "double_ratio_boot_err": 0.0,
          "valid_boot_fraction": null
        },
        {
          "bin_index": 2,
          "r_min_cm": 0.4,
          "r_max_cm": 1.0,
          "valid": true,
          "status": "ok",
          "raw_data": 593,
          "raw_mc": 1389,
          "y_data": 499.1290532,
          "y_data_analytic_err": 24.2559118,
          "y_mc": 36.7337115,
          "y_mc_analytic_err": 1.6493399,
          "double_ratio": 1.1859267,
          "double_ratio_analytic_err": 0.1393449,
          "double_ratio_boot_err": null,
          "valid_boot_fraction": null
        },
        {
          "bin_index": 3,
          "r_min_cm": 1.0,
          "r_max_cm": 2.9,
          "valid": true,
          "status": "ok",
          "raw_data": 1196,
          "raw_mc": 2880,
          "y_data": 1013.9051218,
          "y_data_analytic_err": 35.0054532,
          "y_mc": 75.4697061,
          "y_mc_analytic_err": 2.4344006,
          "double_ratio": 1.1725583,
          "double_ratio_analytic_err": 0.1266191,
          "double_ratio_boot_err": null,
          "valid_boot_fraction": null
        },
        {
          "bin_index": 4,
          "r_min_cm": 2.9,
          "r_max_cm": 6.8,
          "valid": true,
          "status": "ok",
          "raw_data": 1021,
          "raw_mc": 2381,
          "y_data": 866.470548,
          "y_data_analytic_err": 32.5033977,
          "y_mc": 63.9723377,
          "y_mc_analytic_err": 2.1931877,
          "double_ratio": 1.1821467,
          "double_ratio_analytic_err": 0.1295563,
          "double_ratio_boot_err": null,
          "valid_boot_fraction": null
        },
        {
          "bin_index": 5,
          "r_min_cm": 6.8,
          "r_max_cm": 16.0,
          "valid": true,
          "status": "ok",
          "raw_data": 326,
          "raw_mc": 829,
          "y_data": 253.8841196,
          "y_data_analytic_err": 17.8916878,
          "y_mc": 20.3597782,
          "y_mc_analytic_err": 1.2898722,
          "double_ratio": 1.0883593,
          "double_ratio_analytic_err": 0.1476657,
          "double_ratio_boot_err": null,
          "valid_boot_fraction": null
        },
        {
          "bin_index": 6,
          "r_min_cm": 16.0,
          "r_max_cm": 30.0,
          "valid": false,
          "status": "insufficient_data(d:ok,m:ok)",
          "raw_data": 15,
          "raw_mc": 51,
          "y_data": 4.9216125,
          "y_data_analytic_err": 2.4030295,
          "y_mc": 0.8793374,
          "y_mc_analytic_err": 0.2824141,
          "double_ratio": null,
          "double_ratio_analytic_err": null,
          "double_ratio_boot_err": null,
          "valid_boot_fraction": null
        }
      ],
      "parent_reweighted": [
        {
          "bin_index": 0,
          "r_min_cm": 0.05,
          "r_max_cm": 0.15,
          "valid": true,
          "status": "ok",
          "raw_data": 141,
          "raw_mc": 398,
          "y_data": 129.5700086,
          "y_data_analytic_err": 12.0265653,
          "y_mc": 10.2932841,
          "y_mc_analytic_err": 0.8783123,
          "double_ratio": 1.0938986,
          "double_ratio_analytic_err": 0.1737646,
          "double_ratio_boot_err": null,
          "valid_boot_fraction": null
        },
        {
          "bin_index": 1,
          "r_min_cm": 0.15,
          "r_max_cm": 0.4,
          "valid": true,
          "status": "reference_bin",
          "raw_data": 230,
          "raw_mc": 626,
          "y_data": 203.6377721,
          "y_data_analytic_err": 14.961674,
          "y_mc": 17.6963972,
          "y_mc_analytic_err": 1.1105776,
          "double_ratio": 1.0,
          "double_ratio_analytic_err": 0.0,
          "double_ratio_boot_err": 0.0,
          "valid_boot_fraction": null
        },
        {
          "bin_index": 2,
          "r_min_cm": 0.4,
          "r_max_cm": 1.0,
          "valid": true,
          "status": "ok",
          "raw_data": 561,
          "raw_mc": 1319,
          "y_data": 497.383781,
          "y_data_analytic_err": 23.9603325,
          "y_mc": 36.4742747,
          "y_mc_analytic_err": 1.6333712,
          "double_ratio": 1.1850358,
          "double_ratio_analytic_err": 0.1385154,
          "double_ratio_boot_err": null,
          "valid_boot_fraction": null
        },
        {
          "bin_index": 3,
          "r_min_cm": 1.0,
          "r_max_cm": 2.9,
          "valid": true,
          "status": "ok",
          "raw_data": 1143,
          "raw_mc": 2749,
          "y_data": 1009.4937474,
          "y_data_analytic_err": 34.5509189,
          "y_mc": 74.6003244,
          "y_mc_analytic_err": 2.4078766,
          "double_ratio": 1.1759516,
          "double_ratio_analytic_err": 0.1263797,
          "double_ratio_boot_err": null,
          "valid_boot_fraction": null
        },
        {
          "bin_index": 4,
          "r_min_cm": 2.9,
          "r_max_cm": 6.8,
          "valid": true,
          "status": "ok",
          "raw_data": 984,
          "raw_mc": 2255,
          "y_data": 861.4124381,
          "y_data_analytic_err": 32.1586337,
          "y_mc": 63.7897444,
          "y_mc_analytic_err": 2.1712942,
          "double_ratio": 1.17351,
          "double_ratio_analytic_err": 0.1279553,
          "double_ratio_boot_err": null,
          "valid_boot_fraction": null
        },
        {
          "bin_index": 5,
          "r_min_cm": 6.8,
          "r_max_cm": 16.0,
          "valid": true,
          "status": "ok",
          "raw_data": 303,
          "raw_mc": 786,
          "y_data": 260.7928814,
          "y_data_analytic_err": 17.5602062,
          "y_mc": 20.2202859,
          "y_mc_analytic_err": 1.2794003,
          "double_ratio": 1.1208176,
          "double_ratio_analytic_err": 0.149846,
          "double_ratio_boot_err": null,
          "valid_boot_fraction": null
        },
        {
          "bin_index": 6,
          "r_min_cm": 16.0,
          "r_max_cm": 30.0,
          "valid": false,
          "status": "insufficient_data(d:ok,m:ok)",
          "raw_data": 15,
          "raw_mc": 46,
          "y_data": 4.9216125,
          "y_data_analytic_err": 2.4030295,
          "y_mc": 0.8235731,
          "y_mc_analytic_err": 0.2766473,
          "double_ratio": null,
          "double_ratio_analytic_err": null,
          "double_ratio_boot_err": null,
          "valid_boot_fraction": null
        }
      ],
      "alt_ref_0p40_1p00": [
        {
          "bin_index": 0,
          "r_min_cm": 0.05,
          "r_max_cm": 0.15,
          "valid": true,
          "status": "ok",
          "raw_data": 141,
          "raw_mc": 398,
          "y_data": 129.5700086,
          "y_data_analytic_err": 12.0265653,
          "y_mc": 10.2837329,
          "y_mc_analytic_err": 0.8802296,
          "double_ratio": 0.9275804,
          "double_ratio_analytic_err": 0.131988,
          "double_ratio_boot_err": null,
          "valid_boot_fraction": null
        },
        {
          "bin_index": 1,
          "r_min_cm": 0.15,
          "r_max_cm": 0.4,
          "valid": true,
          "status": "ok",
          "raw_data": 230,
          "raw_mc": 626,
          "y_data": 203.6377721,
          "y_data_analytic_err": 14.961674,
          "y_mc": 17.6983258,
          "y_mc_analytic_err": 1.1067456,
          "double_ratio": 0.8470792,
          "double_ratio_analytic_err": 0.0988367,
          "double_ratio_boot_err": null,
          "valid_boot_fraction": null
        },
        {
          "bin_index": 2,
          "r_min_cm": 0.4,
          "r_max_cm": 1.0,
          "valid": true,
          "status": "reference_bin",
          "raw_data": 561,
          "raw_mc": 1319,
          "y_data": 497.383781,
          "y_data_analytic_err": 23.9603325,
          "y_mc": 36.6175668,
          "y_mc_analytic_err": 1.6313776,
          "double_ratio": 1.0,
          "double_ratio_analytic_err": 0.0,
          "double_ratio_boot_err": 0.0,
          "valid_boot_fraction": null
        },
        {
          "bin_index": 3,
          "r_min_cm": 1.0,
          "r_max_cm": 2.9,
          "valid": true,
          "status": "ok",
          "raw_data": 1143,
          "raw_mc": 2749,
          "y_data": 1009.4937474,
          "y_data_analytic_err": 34.5509189,
          "y_mc": 74.5389919,
          "y_mc_analytic_err": 2.4050272,
          "double_ratio": 0.9970524,
          "double_ratio_analytic_err": 0.0804958,
          "double_ratio_boot_err": null,
          "valid_boot_fraction": null
        },
        {
          "bin_index": 4,
          "r_min_cm": 2.9,
          "r_max_cm": 6.8,
          "valid": true,
          "status": "ok",
          "raw_data": 984,
          "raw_mc": 2255,
          "y_data": 861.4124381,
          "y_data_analytic_err": 32.1586337,
          "y_mc": 63.684257,
          "y_mc_analytic_err": 2.1632508,
          "double_ratio": 0.995811,
          "double_ratio_analytic_err": 0.0824363,
          "double_ratio_boot_err": null,
          "valid_boot_fraction": null
        },
        {
          "bin_index": 5,
          "r_min_cm": 6.8,
          "r_max_cm": 16.0,
          "valid": true,
          "status": "ok",
          "raw_data": 303,
          "raw_mc": 786,
          "y_data": 260.7928814,
          "y_data_analytic_err": 17.5602062,
          "y_mc": 20.0877938,
          "y_mc_analytic_err": 1.2656557,
          "double_ratio": 0.9557875,
          "double_ratio_analytic_err": 0.1081735,
          "double_ratio_boot_err": null,
          "valid_boot_fraction": null
        },
        {
          "bin_index": 6,
          "r_min_cm": 16.0,
          "r_max_cm": 30.0,
          "valid": false,
          "status": "insufficient_data(d:ok,m:ok)",
          "raw_data": 15,
          "raw_mc": 46,
          "y_data": 4.9216125,
          "y_data_analytic_err": 2.4030295,
          "y_mc": 0.8575931,
          "y_mc_analytic_err": 0.2794703,
          "double_ratio": null,
          "double_ratio_analytic_err": null,
          "double_ratio_boot_err": null,
          "valid_boot_fraction": null
        }
      ]
    }
  },
  "measurement_b_hostjet_retention": {
    "by_axis": {
      "abs_dxy": [
        {
          "axis_name": "abs_dxy",
          "bin_index": 0,
          "low_edge": 0.0,
          "high_edge": 0.01,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 245,
          "raw_data_fail": 30,
          "raw_mc_pass": 640,
          "raw_mc_fail": 82,
          "y_data_pass": 217.068263,
          "y_data_fail": 28.1335974,
          "f_data": 0.8852635,
          "f_data_analytic_err": 0.023723,
          "y_mc_pass": 18.8240176,
          "y_mc_fail": 1.8941357,
          "f_mc": 0.908576,
          "f_mc_analytic_err": 0.0186492,
          "ratio_data_mc": 0.9743417,
          "ratio_analytic_err": 0.0328893,
          "f_data_boot_err": 0.0236962,
          "f_mc_boot_err": 0.0166605,
          "ratio_boot_err": 0.0302652,
          "sigma_data_pass": 0.0040905,
          "sigma_data_fail": 0.0042913,
          "sigma_mc_pass": 0.0040905,
          "sigma_mc_fail": 0.0056901,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": -0.006076,
          "est_gate_truncation_bias_f_mc": -0.0042901,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8208636,
          "f_mc_diag_lb": 0.8638363,
          "valid_boot_fraction": 0.9875
        },
        {
          "axis_name": "abs_dxy",
          "bin_index": 1,
          "low_edge": 0.01,
          "high_edge": 0.03,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 410,
          "raw_data_fail": 51,
          "raw_mc_pass": 1060,
          "raw_mc_fail": 86,
          "y_data_pass": 368.236356,
          "y_data_fail": 36.844091,
          "f_data": 0.909045,
          "f_data_analytic_err": 0.0168476,
          "y_mc_pass": 27.2443345,
          "y_mc_fail": 2.5365153,
          "f_mc": 0.9148273,
          "f_mc_analytic_err": 0.0130181,
          "ratio_data_mc": 0.9936794,
          "ratio_analytic_err": 0.0232185,
          "f_data_boot_err": 0.0184743,
          "f_mc_boot_err": 0.0117914,
          "ratio_boot_err": 0.0242514,
          "sigma_data_pass": 0.0040905,
          "sigma_data_fail": 0.0056901,
          "sigma_mc_pass": 0.0040905,
          "sigma_mc_fail": 0.0049414,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": -0.0018566,
          "est_gate_truncation_bias_f_mc": -8.37e-05,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8477978,
          "f_mc_diag_lb": 0.871414,
          "valid_boot_fraction": 0.9875
        },
        {
          "axis_name": "abs_dxy",
          "bin_index": 2,
          "low_edge": 0.03,
          "high_edge": 0.06,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 461,
          "raw_data_fail": 57,
          "raw_mc_pass": 1126,
          "raw_mc_fail": 108,
          "y_data_pass": 404.7369594,
          "y_data_fail": 46.6316486,
          "f_data": 0.8966883,
          "f_data_analytic_err": 0.0159619,
          "y_mc_pass": 32.168132,
          "y_mc_fail": 2.6228768,
          "f_mc": 0.9246105,
          "f_mc_analytic_err": 0.0126364,
          "ratio_data_mc": 0.9698011,
          "ratio_analytic_err": 0.0217644,
          "f_data_boot_err": 0.0155309,
          "f_mc_boot_err": 0.0126875,
          "ratio_boot_err": 0.0229739,
          "sigma_data_pass": 0.0036888,
          "sigma_data_fail": 0.0053433,
          "sigma_mc_pass": 0.0045359,
          "sigma_mc_fail": 0.0069449,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": -0.0001957,
          "est_gate_truncation_bias_f_mc": -0.0004117,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8458277,
          "f_mc_diag_lb": 0.8960532,
          "valid_boot_fraction": 1.0
        },
        {
          "axis_name": "abs_dxy",
          "bin_index": 3,
          "low_edge": 0.06,
          "high_edge": 0.1,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 455,
          "raw_data_fail": 44,
          "raw_mc_pass": 1091,
          "raw_mc_fail": 108,
          "y_data_pass": 418.1025092,
          "y_data_fail": 33.8386554,
          "f_data": 0.925126,
          "f_data_analytic_err": 0.0138731,
          "y_mc_pass": 30.6325655,
          "y_mc_fail": 2.6115163,
          "f_mc": 0.9214442,
          "f_mc_analytic_err": 0.0121556,
          "ratio_data_mc": 1.0039957,
          "ratio_analytic_err": 0.0200524,
          "f_data_boot_err": 0.01283,
          "f_mc_boot_err": 0.0129307,
          "ratio_boot_err": 0.0174018,
          "sigma_data_pass": 0.0045359,
          "sigma_data_fail": 0.0046175,
          "sigma_mc_pass": 0.0045359,
          "sigma_mc_fail": 0.0040301,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": -0.0013736,
          "est_gate_truncation_bias_f_mc": -0.0001052,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8877714,
          "f_mc_diag_lb": 0.891106,
          "valid_boot_fraction": 1.0
        },
        {
          "axis_name": "abs_dxy",
          "bin_index": 4,
          "low_edge": 0.1,
          "high_edge": 0.2,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 758,
          "raw_data_fail": 100,
          "raw_mc_pass": 1841,
          "raw_mc_fail": 224,
          "y_data_pass": 691.3560945,
          "y_data_fail": 86.0724821,
          "f_data": 0.8892857,
          "f_data_analytic_err": 0.0123213,
          "y_mc_pass": 49.6354634,
          "y_mc_fail": 6.2908631,
          "f_mc": 0.8875152,
          "f_mc_analytic_err": 0.0115347,
          "ratio_data_mc": 1.0019949,
          "ratio_analytic_err": 0.0190347,
          "f_data_boot_err": 0.0112443,
          "f_mc_boot_err": 0.0108874,
          "ratio_boot_err": 0.0168801,
          "sigma_data_pass": 0.0045359,
          "sigma_data_fail": 0.0060615,
          "sigma_mc_pass": 0.0045359,
          "sigma_mc_fail": 0.0069449,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": -0.0,
          "est_gate_truncation_bias_f_mc": -0.0,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8607168,
          "f_mc_diag_lb": 0.8611127,
          "valid_boot_fraction": 1.0
        },
        {
          "axis_name": "abs_dxy",
          "bin_index": 5,
          "low_edge": 0.2,
          "high_edge": 0.5,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 1105,
          "raw_data_fail": 157,
          "raw_mc_pass": 2635,
          "raw_mc_fail": 372,
          "y_data_pass": 955.4258631,
          "y_data_fail": 141.5369132,
          "f_data": 0.8709738,
          "f_data_analytic_err": 0.0111417,
          "y_mc_pass": 72.9217812,
          "y_mc_fail": 10.1220194,
          "f_mc": 0.8781123,
          "f_mc_analytic_err": 0.0097519,
          "ratio_data_mc": 0.9918707,
          "ratio_analytic_err": 0.0168026,
          "f_data_boot_err": 0.0100577,
          "f_mc_boot_err": 0.0114353,
          "ratio_boot_err": 0.0164,
          "sigma_data_pass": 0.0040905,
          "sigma_data_fail": 0.0056901,
          "sigma_mc_pass": 0.0045359,
          "sigma_mc_fail": 0.0060615,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": 0.0,
          "est_gate_truncation_bias_f_mc": 0.0,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8449776,
          "f_mc_diag_lb": 0.8551732,
          "valid_boot_fraction": 1.0
        },
        {
          "axis_name": "abs_dxy",
          "bin_index": 6,
          "low_edge": 0.5,
          "high_edge": 1.0,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 1128,
          "raw_data_fail": 209,
          "raw_mc_pass": 2706,
          "raw_mc_fail": 441,
          "y_data_pass": 967.4243156,
          "y_data_fail": 184.8626151,
          "f_data": 0.8395689,
          "f_data_analytic_err": 0.0125186,
          "y_mc_pass": 74.4094149,
          "y_mc_fail": 11.8682531,
          "f_mc": 0.8624412,
          "f_mc_analytic_err": 0.0104037,
          "ratio_data_mc": 0.9734796,
          "ratio_analytic_err": 0.0186707,
          "f_data_boot_err": 0.012237,
          "f_mc_boot_err": 0.0104147,
          "ratio_boot_err": 0.0190525,
          "sigma_data_pass": 0.0045359,
          "sigma_data_fail": 0.0069449,
          "sigma_mc_pass": 0.0045359,
          "sigma_mc_fail": 0.0052904,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": 0.0,
          "est_gate_truncation_bias_f_mc": 0.0,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8102888,
          "f_mc_diag_lb": 0.8343986,
          "valid_boot_fraction": 1.0
        }
      ],
      "dr_third": [
        {
          "axis_name": "dr_third",
          "bin_index": 0,
          "low_edge": 0.0,
          "high_edge": 0.02,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 747,
          "raw_data_fail": 131,
          "raw_mc_pass": 1842,
          "raw_mc_fail": 300,
          "y_data_pass": 649.5988683,
          "y_data_fail": 104.60977,
          "f_data": 0.8612986,
          "f_data_analytic_err": 0.014558,
          "y_mc_pass": 47.9445152,
          "y_mc_fail": 7.3212785,
          "f_mc": 0.867526,
          "f_mc_analytic_err": 0.0125772,
          "ratio_data_mc": 0.9928216,
          "ratio_analytic_err": 0.0221084,
          "f_data_boot_err": 0.0134758,
          "f_mc_boot_err": 0.0121647,
          "ratio_boot_err": 0.0205681,
          "sigma_data_pass": 0.0040905,
          "sigma_data_fail": 0.0049414,
          "sigma_mc_pass": 0.0040905,
          "sigma_mc_fail": 0.0056901,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": -0.0,
          "est_gate_truncation_bias_f_mc": 0.0,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.821918,
          "f_mc_diag_lb": 0.8290307,
          "valid_boot_fraction": 1.0
        },
        {
          "axis_name": "dr_third",
          "bin_index": 1,
          "low_edge": 0.02,
          "high_edge": 0.05,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 1244,
          "raw_data_fail": 206,
          "raw_mc_pass": 2987,
          "raw_mc_fail": 473,
          "y_data_pass": 1070.6432169,
          "y_data_fail": 185.4385526,
          "f_data": 0.8523675,
          "f_data_analytic_err": 0.0110631,
          "y_mc_pass": 81.0409032,
          "y_mc_fail": 14.7908546,
          "f_mc": 0.8456581,
          "f_mc_analytic_err": 0.0099334,
          "ratio_data_mc": 1.0079339,
          "ratio_analytic_err": 0.0176443,
          "f_data_boot_err": 0.0107078,
          "f_mc_boot_err": 0.0083743,
          "ratio_boot_err": 0.0154398,
          "sigma_data_pass": 0.0040905,
          "sigma_data_fail": 0.0056901,
          "sigma_mc_pass": 0.0040905,
          "sigma_mc_fail": 0.0056901,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": 0.0,
          "est_gate_truncation_bias_f_mc": 0.0,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8266577,
          "f_mc_diag_lb": 0.8227525,
          "valid_boot_fraction": 1.0
        },
        {
          "axis_name": "dr_third",
          "bin_index": 2,
          "low_edge": 0.05,
          "high_edge": 0.1,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 1434,
          "raw_data_fail": 183,
          "raw_mc_pass": 3545,
          "raw_mc_fail": 350,
          "y_data_pass": 1270.5266646,
          "y_data_fail": 165.635624,
          "f_data": 0.8846679,
          "f_data_analytic_err": 0.0091982,
          "y_mc_pass": 98.7626928,
          "y_mc_fail": 8.8583218,
          "f_mc": 0.9176897,
          "f_mc_analytic_err": 0.0074318,
          "ratio_data_mc": 0.9640164,
          "ratio_analytic_err": 0.0127049,
          "f_data_boot_err": 0.0080375,
          "f_mc_boot_err": 0.0078292,
          "ratio_boot_err": 0.0126892,
          "sigma_data_pass": 0.0040905,
          "sigma_data_fail": 0.0065521,
          "sigma_mc_pass": 0.0045359,
          "sigma_mc_fail": 0.0060615,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": 0.0,
          "est_gate_truncation_bias_f_mc": 0.0,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8638849,
          "f_mc_diag_lb": 0.9007469,
          "valid_boot_fraction": 1.0
        },
        {
          "axis_name": "dr_third",
          "bin_index": 3,
          "low_edge": 0.1,
          "high_edge": 0.2,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 878,
          "raw_data_fail": 105,
          "raw_mc_pass": 2062,
          "raw_mc_fail": 221,
          "y_data_pass": 783.1108661,
          "y_data_fail": 92.9039845,
          "f_data": 0.893947,
          "f_data_analytic_err": 0.0113614,
          "y_mc_pass": 56.2385685,
          "y_mc_fail": 5.3752576,
          "f_mc": 0.9127589,
          "f_mc_analytic_err": 0.0100241,
          "ratio_data_mc": 0.9793901,
          "ratio_analytic_err": 0.0164507,
          "f_data_boot_err": 0.011331,
          "f_mc_boot_err": 0.010422,
          "ratio_boot_err": 0.0173755,
          "sigma_data_pass": 0.0045359,
          "sigma_data_fail": 0.0060615,
          "sigma_mc_pass": 0.0040905,
          "sigma_mc_fail": 0.0056901,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": -0.0,
          "est_gate_truncation_bias_f_mc": -0.0,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8598082,
          "f_mc_diag_lb": 0.8897142,
          "valid_boot_fraction": 1.0
        },
        {
          "axis_name": "dr_third",
          "bin_index": 4,
          "low_edge": 0.2,
          "high_edge": 0.4,
          "valid": false,
          "status": "insufficient_data(d:boundary_unresolved_fail_signal|m:ok)",
          "raw_data_pass": 65,
          "raw_data_fail": 6,
          "raw_mc_pass": 180,
          "raw_mc_fail": 24,
          "y_data_pass": 51.3291568,
          "y_data_fail": null,
          "f_data": null,
          "f_data_analytic_err": null,
          "y_mc_pass": 5.2973859,
          "y_mc_fail": 0.7203602,
          "f_mc": 0.880294,
          "f_mc_analytic_err": 0.0351254,
          "ratio_data_mc": null,
          "ratio_analytic_err": null,
          "f_data_boot_err": null,
          "f_mc_boot_err": null,
          "ratio_boot_err": null,
          "sigma_data_pass": 0.0033265,
          "sigma_data_fail": 0.0042,
          "sigma_mc_pass": 0.0055777,
          "sigma_mc_fail": 0.0067215,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": null,
          "est_gate_truncation_bias_f_mc": -0.0348563,
          "gate_bias_warning": true,
          "f_data_diag_lb": 0.8095448,
          "f_mc_diag_lb": 0.7543403,
          "valid_boot_fraction": 0.0
        }
      ],
      "pt_raw": [
        {
          "axis_name": "pt_raw",
          "bin_index": 0,
          "low_edge": 1.0,
          "high_edge": 2.0,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 2272,
          "raw_data_fail": 311,
          "raw_mc_pass": 5546,
          "raw_mc_fail": 743,
          "y_data_pass": 1986.5652549,
          "y_data_fail": 271.6918449,
          "f_data": 0.8796896,
          "f_data_analytic_err": 0.0080337,
          "y_mc_pass": 153.80204,
          "y_mc_fail": 19.1248478,
          "f_mc": 0.889405,
          "f_mc_analytic_err": 0.0068289,
          "ratio_data_mc": 0.9890765,
          "ratio_analytic_err": 0.0118009,
          "f_data_boot_err": 0.005674,
          "f_mc_boot_err": 0.0069298,
          "ratio_boot_err": 0.0111735,
          "sigma_data_pass": 0.0040905,
          "sigma_data_fail": 0.0056901,
          "sigma_mc_pass": 0.0045359,
          "sigma_mc_fail": 0.0052904,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": 0.0,
          "est_gate_truncation_bias_f_mc": 0.0,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8618266,
          "f_mc_diag_lb": 0.8738855,
          "valid_boot_fraction": 1.0
        },
        {
          "axis_name": "pt_raw",
          "bin_index": 1,
          "low_edge": 2.0,
          "high_edge": 3.0,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 1206,
          "raw_data_fail": 170,
          "raw_mc_pass": 2896,
          "raw_mc_fail": 366,
          "y_data_pass": 1042.2837518,
          "y_data_fail": 154.5739013,
          "f_data": 0.8708502,
          "f_data_analytic_err": 0.0104176,
          "y_mc_pass": 80.1126904,
          "y_mc_fail": 9.4208647,
          "f_mc": 0.8947784,
          "f_mc_analytic_err": 0.0091606,
          "ratio_data_mc": 0.973258,
          "ratio_analytic_err": 0.0153243,
          "f_data_boot_err": 0.0112238,
          "f_mc_boot_err": 0.007999,
          "ratio_boot_err": 0.0157712,
          "sigma_data_pass": 0.0040905,
          "sigma_data_fail": 0.0056901,
          "sigma_mc_pass": 0.0045359,
          "sigma_mc_fail": 0.0052904,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": 0.0,
          "est_gate_truncation_bias_f_mc": 0.0,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8466777,
          "f_mc_diag_lb": 0.8666897,
          "valid_boot_fraction": 1.0
        },
        {
          "axis_name": "pt_raw",
          "bin_index": 2,
          "low_edge": 3.0,
          "high_edge": 5.0,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 796,
          "raw_data_fail": 129,
          "raw_mc_pass": 2004,
          "raw_mc_fail": 237,
          "y_data_pass": 703.1496143,
          "y_data_fail": 113.8423991,
          "f_data": 0.8606567,
          "f_data_analytic_err": 0.0133016,
          "y_mc_pass": 54.9810945,
          "y_mc_fail": 6.0313527,
          "f_mc": 0.9011455,
          "f_mc_analytic_err": 0.0103622,
          "ratio_data_mc": 0.9550695,
          "ratio_analytic_err": 0.018398,
          "f_data_boot_err": 0.01411,
          "f_mc_boot_err": 0.0103563,
          "ratio_boot_err": 0.0188674,
          "sigma_data_pass": 0.0040905,
          "sigma_data_fail": 0.0065521,
          "sigma_mc_pass": 0.0045359,
          "sigma_mc_fail": 0.0052904,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": 0.0,
          "est_gate_truncation_bias_f_mc": -0.0,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8263517,
          "f_mc_diag_lb": 0.8680153,
          "valid_boot_fraction": 1.0
        },
        {
          "axis_name": "pt_raw",
          "bin_index": 3,
          "low_edge": 5.0,
          "high_edge": 10.0,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 278,
          "raw_data_fail": 37,
          "raw_mc_pass": 621,
          "raw_mc_fail": 71,
          "y_data_pass": 247.4618069,
          "y_data_fail": 27.8094314,
          "f_data": 0.8989744,
          "f_data_analytic_err": 0.0201065,
          "y_mc_pass": 16.8084048,
          "y_mc_fail": 1.9336535,
          "f_mc": 0.8968281,
          "f_mc_analytic_err": 0.0182977,
          "ratio_data_mc": 1.0023932,
          "ratio_analytic_err": 0.0303464,
          "f_data_boot_err": 0.019995,
          "f_mc_boot_err": 0.0194453,
          "ratio_boot_err": 0.0249777,
          "sigma_data_pass": 0.0040905,
          "sigma_data_fail": 0.0049414,
          "sigma_mc_pass": 0.0045359,
          "sigma_mc_fail": 0.0052904,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": -0.0039549,
          "est_gate_truncation_bias_f_mc": -0.0011917,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8201111,
          "f_mc_diag_lb": 0.8393877,
          "valid_boot_fraction": 0.9875
        },
        {
          "axis_name": "pt_raw",
          "bin_index": 4,
          "low_edge": 10.0,
          "high_edge": 20.0,
          "valid": false,
          "status": "insufficient_data(d:insufficient_total_probes|m:insufficient_fail_probes)",
          "raw_data_pass": 10,
          "raw_data_fail": 1,
          "raw_mc_pass": 32,
          "raw_mc_fail": 4,
          "y_data_pass": null,
          "y_data_fail": null,
          "f_data": null,
          "f_data_analytic_err": null,
          "y_mc_pass": 0.7628163,
          "y_mc_fail": null,
          "f_mc": null,
          "f_mc_analytic_err": null,
          "ratio_data_mc": null,
          "ratio_analytic_err": null,
          "f_data_boot_err": null,
          "f_mc_boot_err": null,
          "ratio_boot_err": null,
          "sigma_data_pass": null,
          "sigma_data_fail": null,
          "sigma_mc_pass": 0.0036888,
          "sigma_mc_fail": null,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": null,
          "est_gate_truncation_bias_f_mc": null,
          "gate_bias_warning": false,
          "f_data_diag_lb": null,
          "f_mc_diag_lb": 0.5202796,
          "valid_boot_fraction": 0.0
        },
        {
          "axis_name": "pt_raw",
          "bin_index": 5,
          "low_edge": 20.0,
          "high_edge": 40.0,
          "valid": false,
          "status": "insufficient_data(d:insufficient_total_probes|m:insufficient_total_probes)",
          "raw_data_pass": 0,
          "raw_data_fail": 0,
          "raw_mc_pass": 0,
          "raw_mc_fail": 0,
          "y_data_pass": null,
          "y_data_fail": null,
          "f_data": null,
          "f_data_analytic_err": null,
          "y_mc_pass": null,
          "y_mc_fail": null,
          "f_mc": null,
          "f_mc_analytic_err": null,
          "ratio_data_mc": null,
          "ratio_analytic_err": null,
          "f_data_boot_err": null,
          "f_mc_boot_err": null,
          "ratio_boot_err": null,
          "sigma_data_pass": null,
          "sigma_data_fail": null,
          "sigma_mc_pass": null,
          "sigma_mc_fail": null,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": null,
          "est_gate_truncation_bias_f_mc": null,
          "gate_bias_warning": false,
          "f_data_diag_lb": null,
          "f_mc_diag_lb": null,
          "valid_boot_fraction": 0.0
        }
      ],
      "abseta": [
        {
          "axis_name": "abseta",
          "bin_index": 0,
          "low_edge": 0.0,
          "high_edge": 0.8,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 1867,
          "raw_data_fail": 247,
          "raw_mc_pass": 4494,
          "raw_mc_fail": 579,
          "y_data_pass": 1639.0923514,
          "y_data_fail": 213.9167461,
          "f_data": 0.8845571,
          "f_data_analytic_err": 0.0087658,
          "y_mc_pass": 122.629838,
          "y_mc_fail": 16.5315109,
          "f_mc": 0.8812062,
          "f_mc_analytic_err": 0.0080826,
          "ratio_data_mc": 1.0038027,
          "ratio_analytic_err": 0.0135545,
          "f_data_boot_err": 0.0064617,
          "f_mc_boot_err": 0.0086393,
          "ratio_boot_err": 0.0120103,
          "sigma_data_pass": 0.0040905,
          "sigma_data_fail": 0.0056901,
          "sigma_mc_pass": 0.0045359,
          "sigma_mc_fail": 0.0060615,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": 0.0,
          "est_gate_truncation_bias_f_mc": 0.0,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8645543,
          "f_mc_diag_lb": 0.8628047,
          "valid_boot_fraction": 1.0
        },
        {
          "axis_name": "abseta",
          "bin_index": 1,
          "low_edge": 0.8,
          "high_edge": 1.3,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 1139,
          "raw_data_fail": 168,
          "raw_mc_pass": 2853,
          "raw_mc_fail": 381,
          "y_data_pass": 1008.1234465,
          "y_data_fail": 149.6357039,
          "f_data": 0.870754,
          "f_data_analytic_err": 0.0111272,
          "y_mc_pass": 81.3935426,
          "y_mc_fail": 9.9393398,
          "f_mc": 0.8911746,
          "f_mc_analytic_err": 0.0092172,
          "ratio_data_mc": 0.9770858,
          "ratio_analytic_err": 0.0160632,
          "f_data_boot_err": 0.010576,
          "f_mc_boot_err": 0.008982,
          "ratio_boot_err": 0.0155129,
          "sigma_data_pass": 0.0040905,
          "sigma_data_fail": 0.0056901,
          "sigma_mc_pass": 0.0040905,
          "sigma_mc_fail": 0.0049414,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": 0.0,
          "est_gate_truncation_bias_f_mc": 0.0,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8406348,
          "f_mc_diag_lb": 0.8695398,
          "valid_boot_fraction": 1.0
        },
        {
          "axis_name": "abseta",
          "bin_index": 2,
          "low_edge": 1.3,
          "high_edge": 1.7,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 938,
          "raw_data_fail": 142,
          "raw_mc_pass": 2298,
          "raw_mc_fail": 279,
          "y_data_pass": 850.117432,
          "y_data_fail": 133.0600731,
          "f_data": 0.8646632,
          "f_data_analytic_err": 0.0124189,
          "y_mc_pass": 63.4619567,
          "y_mc_fail": 7.4151886,
          "f_mc": 0.8953797,
          "f_mc_analytic_err": 0.0102015,
          "ratio_data_mc": 0.9656945,
          "ratio_analytic_err": 0.0177041,
          "f_data_boot_err": 0.0097038,
          "f_mc_boot_err": 0.010412,
          "ratio_boot_err": 0.0162026,
          "sigma_data_pass": 0.0045359,
          "sigma_data_fail": 0.0060615,
          "sigma_mc_pass": 0.0045359,
          "sigma_mc_fail": 0.0060615,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": 0.0,
          "est_gate_truncation_bias_f_mc": 0.0,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8356426,
          "f_mc_diag_lb": 0.8712646,
          "valid_boot_fraction": 1.0
        },
        {
          "axis_name": "abseta",
          "bin_index": 3,
          "low_edge": 1.7,
          "high_edge": 2.4,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 618,
          "raw_data_fail": 91,
          "raw_mc_pass": 1454,
          "raw_mc_fail": 182,
          "y_data_pass": 520.7100801,
          "y_data_fail": 78.89156,
          "f_data": 0.8684267,
          "f_data_analytic_err": 0.0154992,
          "y_mc_pass": 36.6537931,
          "y_mc_fail": 4.3399764,
          "f_mc": 0.8941308,
          "f_mc_analytic_err": 0.0140402,
          "ratio_data_mc": 0.9712524,
          "ratio_analytic_err": 0.0230886,
          "f_data_boot_err": 0.0135982,
          "f_mc_boot_err": 0.0143901,
          "ratio_boot_err": 0.0202156,
          "sigma_data_pass": 0.0040905,
          "sigma_data_fail": 0.0056901,
          "sigma_mc_pass": 0.0040905,
          "sigma_mc_fail": 0.0056901,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": -1e-07,
          "est_gate_truncation_bias_f_mc": -4e-06,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8307451,
          "f_mc_diag_lb": 0.8553178,
          "valid_boot_fraction": 1.0
        }
      ],
      "dr_partner": [
        {
          "axis_name": "dr_partner",
          "bin_index": 0,
          "low_edge": 0.0,
          "high_edge": 0.05,
          "valid": false,
          "status": "insufficient_data(d:insufficient_total_probes|m:boundary_unresolved_fail_signal)",
          "raw_data_pass": 8,
          "raw_data_fail": 0,
          "raw_mc_pass": 34,
          "raw_mc_fail": 6,
          "y_data_pass": null,
          "y_data_fail": null,
          "f_data": null,
          "f_data_analytic_err": null,
          "y_mc_pass": 0.3756288,
          "y_mc_fail": null,
          "f_mc": null,
          "f_mc_analytic_err": null,
          "ratio_data_mc": null,
          "ratio_analytic_err": null,
          "f_data_boot_err": null,
          "f_mc_boot_err": null,
          "ratio_boot_err": null,
          "sigma_data_pass": null,
          "sigma_data_fail": null,
          "sigma_mc_pass": 0.0022,
          "sigma_mc_fail": 0.0042,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": null,
          "est_gate_truncation_bias_f_mc": null,
          "gate_bias_warning": false,
          "f_data_diag_lb": null,
          "f_mc_diag_lb": 0.0576398,
          "valid_boot_fraction": 0.0
        },
        {
          "axis_name": "dr_partner",
          "bin_index": 1,
          "low_edge": 0.05,
          "high_edge": 0.1,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 293,
          "raw_data_fail": 46,
          "raw_mc_pass": 748,
          "raw_mc_fail": 85,
          "y_data_pass": 269.4132415,
          "y_data_fail": 39.6305203,
          "f_data": 0.8717641,
          "f_data_analytic_err": 0.0230648,
          "y_mc_pass": 20.2718282,
          "y_mc_fail": 2.2159695,
          "f_mc": 0.901459,
          "f_mc_analytic_err": 0.0185148,
          "ratio_data_mc": 0.967059,
          "ratio_analytic_err": 0.0323906,
          "f_data_boot_err": 0.0184155,
          "f_mc_boot_err": 0.021049,
          "ratio_boot_err": 0.0305903,
          "sigma_data_pass": 0.0040905,
          "sigma_data_fail": 0.0056901,
          "sigma_mc_pass": 0.0040905,
          "sigma_mc_fail": 0.0056901,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": -0.0017237,
          "est_gate_truncation_bias_f_mc": -0.0016855,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.801955,
          "f_mc_diag_lb": 0.8539673,
          "valid_boot_fraction": 1.0
        },
        {
          "axis_name": "dr_partner",
          "bin_index": 2,
          "low_edge": 0.1,
          "high_edge": 0.2,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 1574,
          "raw_data_fail": 232,
          "raw_mc_pass": 3889,
          "raw_mc_fail": 490,
          "y_data_pass": 1373.9640304,
          "y_data_fail": 217.691583,
          "f_data": 0.8632295,
          "f_data_analytic_err": 0.0101391,
          "y_mc_pass": 106.4953912,
          "y_mc_fail": 14.0203841,
          "f_mc": 0.8836635,
          "f_mc_analytic_err": 0.0083449,
          "ratio_data_mc": 0.9768758,
          "ratio_analytic_err": 0.0147226,
          "f_data_boot_err": 0.0087558,
          "f_mc_boot_err": 0.0070659,
          "ratio_boot_err": 0.0123254,
          "sigma_data_pass": 0.0040905,
          "sigma_data_fail": 0.0065521,
          "sigma_mc_pass": 0.0045359,
          "sigma_mc_fail": 0.0052904,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": 0.0,
          "est_gate_truncation_bias_f_mc": 0.0,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8391338,
          "f_mc_diag_lb": 0.8625776,
          "valid_boot_fraction": 1.0
        },
        {
          "axis_name": "dr_partner",
          "bin_index": 3,
          "low_edge": 0.2,
          "high_edge": 0.5,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 2420,
          "raw_data_fail": 325,
          "raw_mc_pass": 5810,
          "raw_mc_fail": 755,
          "y_data_pass": 2108.9222206,
          "y_data_fail": 273.5916314,
          "f_data": 0.8851668,
          "f_data_analytic_err": 0.0077983,
          "y_mc_pass": 161.8961099,
          "y_mc_fail": 18.3675532,
          "f_mc": 0.8981073,
          "f_mc_analytic_err": 0.0068471,
          "ratio_data_mc": 0.9855914,
          "ratio_analytic_err": 0.0114829,
          "f_data_boot_err": 0.0068675,
          "f_mc_boot_err": 0.0060008,
          "ratio_boot_err": 0.0098452,
          "sigma_data_pass": 0.0040905,
          "sigma_data_fail": 0.0049414,
          "sigma_mc_pass": 0.0045359,
          "sigma_mc_fail": 0.0052904,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": 0.0,
          "est_gate_truncation_bias_f_mc": 0.0,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8647287,
          "f_mc_diag_lb": 0.8752546,
          "valid_boot_fraction": 1.0
        },
        {
          "axis_name": "dr_partner",
          "bin_index": 4,
          "low_edge": 0.5,
          "high_edge": 1.5,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 259,
          "raw_data_fail": 39,
          "raw_mc_pass": 592,
          "raw_mc_fail": 78,
          "y_data_pass": 223.8770568,
          "y_data_fail": 26.2272019,
          "f_data": 0.8951349,
          "f_data_analytic_err": 0.0216819,
          "y_mc_pass": 16.271205,
          "y_mc_fail": 1.3599642,
          "f_mc": 0.9228659,
          "f_mc_analytic_err": 0.0172472,
          "ratio_data_mc": 0.9699512,
          "ratio_analytic_err": 0.0296743,
          "f_data_boot_err": 0.0193074,
          "f_mc_boot_err": 0.0167328,
          "ratio_boot_err": 0.0277946,
          "sigma_data_pass": 0.0040905,
          "sigma_data_fail": 0.0049414,
          "sigma_mc_pass": 0.0040905,
          "sigma_mc_fail": 0.0032363,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": -0.0055581,
          "est_gate_truncation_bias_f_mc": -0.006247,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.802811,
          "f_mc_diag_lb": 0.8564746,
          "valid_boot_fraction": 0.95
        }
      ]
    },
    "variations_abs_dxy": {
      "partner_tagged": [
        {
          "axis_name": "abs_dxy",
          "bin_index": 0,
          "low_edge": 0.0,
          "high_edge": 0.01,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 158,
          "raw_data_fail": 13,
          "raw_mc_pass": 439,
          "raw_mc_fail": 49,
          "y_data_pass": 139.0109568,
          "y_data_fail": 10.2259967,
          "f_data": 0.9314781,
          "f_data_analytic_err": 0.0223204,
          "y_mc_pass": 12.3419762,
          "y_mc_fail": 1.0878258,
          "f_mc": 0.9189991,
          "f_mc_analytic_err": 0.0203262,
          "ratio_data_mc": 1.0135789,
          "ratio_analytic_err": 0.0330524,
          "f_data_boot_err": null,
          "f_mc_boot_err": null,
          "ratio_boot_err": null,
          "sigma_data_pass": 0.0036888,
          "sigma_data_fail": 0.0018,
          "sigma_mc_pass": 0.0036888,
          "sigma_mc_fail": 0.0053433,
          "hit_data_fail_sigma_bound": true,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": -0.0246569,
          "est_gate_truncation_bias_f_mc": -0.0117429,
          "gate_bias_warning": true,
          "f_data_diag_lb": 0.8513847,
          "f_mc_diag_lb": 0.8625784,
          "valid_boot_fraction": null
        },
        {
          "axis_name": "abs_dxy",
          "bin_index": 1,
          "low_edge": 0.01,
          "high_edge": 0.03,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 275,
          "raw_data_fail": 35,
          "raw_mc_pass": 703,
          "raw_mc_fail": 60,
          "y_data_pass": 245.8929076,
          "y_data_fail": 18.5233377,
          "f_data": 0.9299463,
          "f_data_analytic_err": 0.0194228,
          "y_mc_pass": 17.3544013,
          "y_mc_fail": 1.6847017,
          "f_mc": 0.9115136,
          "f_mc_analytic_err": 0.0168159,
          "ratio_data_mc": 1.0202221,
          "ratio_analytic_err": 0.0284305,
          "f_data_boot_err": null,
          "f_mc_boot_err": null,
          "ratio_boot_err": null,
          "sigma_data_pass": 0.0036888,
          "sigma_data_fail": 0.0053433,
          "sigma_mc_pass": 0.0040905,
          "sigma_mc_fail": 0.0042913,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": -0.0158566,
          "est_gate_truncation_bias_f_mc": -0.0018037,
          "gate_bias_warning": true,
          "f_data_diag_lb": 0.8383941,
          "f_mc_diag_lb": 0.8532398,
          "valid_boot_fraction": null
        },
        {
          "axis_name": "abs_dxy",
          "bin_index": 2,
          "low_edge": 0.03,
          "high_edge": 0.06,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 302,
          "raw_data_fail": 39,
          "raw_mc_pass": 771,
          "raw_mc_fail": 69,
          "y_data_pass": 271.4152327,
          "y_data_fail": 29.8805995,
          "f_data": 0.9008264,
          "f_data_analytic_err": 0.0200497,
          "y_mc_pass": 21.3411672,
          "y_mc_fail": 1.5842399,
          "f_mc": 0.9308959,
          "f_mc_analytic_err": 0.0150396,
          "ratio_data_mc": 0.9676983,
          "ratio_analytic_err": 0.0266142,
          "f_data_boot_err": null,
          "f_mc_boot_err": null,
          "ratio_boot_err": null,
          "sigma_data_pass": 0.0036888,
          "sigma_data_fail": 0.0053433,
          "sigma_mc_pass": 0.0040905,
          "sigma_mc_fail": 0.0065521,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": -0.0044352,
          "est_gate_truncation_bias_f_mc": -0.0046305,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8312864,
          "f_mc_diag_lb": 0.8932191,
          "valid_boot_fraction": null
        },
        {
          "axis_name": "abs_dxy",
          "bin_index": 3,
          "low_edge": 0.06,
          "high_edge": 0.1,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 303,
          "raw_data_fail": 30,
          "raw_mc_pass": 719,
          "raw_mc_fail": 78,
          "y_data_pass": 275.097679,
          "y_data_fail": 21.8902781,
          "f_data": 0.9262924,
          "f_data_analytic_err": 0.016676,
          "y_mc_pass": 19.2660934,
          "y_mc_fail": 1.8363569,
          "f_mc": 0.912979,
          "f_mc_analytic_err": 0.0164003,
          "ratio_data_mc": 1.0145824,
          "ratio_analytic_err": 0.025803,
          "f_data_boot_err": null,
          "f_mc_boot_err": null,
          "ratio_boot_err": null,
          "sigma_data_pass": 0.0045359,
          "sigma_data_fail": 0.0040301,
          "sigma_mc_pass": 0.0040905,
          "sigma_mc_fail": 0.0037266,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": -0.0062898,
          "est_gate_truncation_bias_f_mc": -0.0018116,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8778428,
          "f_mc_diag_lb": 0.8715964,
          "valid_boot_fraction": null
        },
        {
          "axis_name": "abs_dxy",
          "bin_index": 4,
          "low_edge": 0.1,
          "high_edge": 0.2,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 504,
          "raw_data_fail": 69,
          "raw_mc_pass": 1263,
          "raw_mc_fail": 149,
          "y_data_pass": 450.4704765,
          "y_data_fail": 59.7013075,
          "f_data": 0.882978,
          "f_data_analytic_err": 0.0155767,
          "y_mc_pass": 32.4112886,
          "y_mc_fail": 4.204752,
          "f_mc": 0.8851664,
          "f_mc_analytic_err": 0.0140758,
          "ratio_data_mc": 0.9975277,
          "ratio_analytic_err": 0.0236916,
          "f_data_boot_err": null,
          "f_mc_boot_err": null,
          "ratio_boot_err": null,
          "sigma_data_pass": 0.0040905,
          "sigma_data_fail": 0.0056901,
          "sigma_mc_pass": 0.0040905,
          "sigma_mc_fail": 0.0065521,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": -7.1e-06,
          "est_gate_truncation_bias_f_mc": -4e-07,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8368203,
          "f_mc_diag_lb": 0.8462894,
          "valid_boot_fraction": null
        },
        {
          "axis_name": "abs_dxy",
          "bin_index": 5,
          "low_edge": 0.2,
          "high_edge": 0.5,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 747,
          "raw_data_fail": 119,
          "raw_mc_pass": 1747,
          "raw_mc_fail": 271,
          "y_data_pass": 632.1535942,
          "y_data_fail": 106.8952548,
          "f_data": 0.855361,
          "f_data_analytic_err": 0.0144093,
          "y_mc_pass": 48.9252516,
          "y_mc_fail": 7.4812839,
          "f_mc": 0.8673685,
          "f_mc_analytic_err": 0.0120221,
          "ratio_data_mc": 0.9861565,
          "ratio_analytic_err": 0.021513,
          "f_data_boot_err": null,
          "f_mc_boot_err": null,
          "ratio_boot_err": null,
          "sigma_data_pass": 0.0036888,
          "sigma_data_fail": 0.0061218,
          "sigma_mc_pass": 0.0045359,
          "sigma_mc_fail": 0.0052904,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": 0.0,
          "est_gate_truncation_bias_f_mc": 0.0,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8187642,
          "f_mc_diag_lb": 0.8381466,
          "valid_boot_fraction": null
        },
        {
          "axis_name": "abs_dxy",
          "bin_index": 6,
          "low_edge": 0.5,
          "high_edge": 1.0,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 769,
          "raw_data_fail": 132,
          "raw_mc_pass": 1824,
          "raw_mc_fail": 313,
          "y_data_pass": 656.7521078,
          "y_data_fail": 111.6611122,
          "f_data": 0.8546861,
          "f_data_analytic_err": 0.0143643,
          "y_mc_pass": 49.1215616,
          "y_mc_fail": 8.525467,
          "f_mc": 0.8521092,
          "f_mc_analytic_err": 0.0128704,
          "ratio_data_mc": 1.0030242,
          "ratio_analytic_err": 0.0226646,
          "f_data_boot_err": null,
          "f_mc_boot_err": null,
          "ratio_boot_err": null,
          "sigma_data_pass": 0.0040905,
          "sigma_data_fail": 0.0065521,
          "sigma_mc_pass": 0.0045359,
          "sigma_mc_fail": 0.0052904,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": 0.0,
          "est_gate_truncation_bias_f_mc": 0.0,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8153391,
          "f_mc_diag_lb": 0.8201872,
          "valid_boot_fraction": null
        }
      ],
      "paired_sideband": [
        {
          "axis_name": "abs_dxy",
          "bin_index": 0,
          "low_edge": 0.0,
          "high_edge": 0.01,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 245,
          "raw_data_fail": 30,
          "raw_mc_pass": 640,
          "raw_mc_fail": 82,
          "y_data_pass": 216.5,
          "y_data_fail": 30.0,
          "f_data": 0.8782961,
          "f_data_analytic_err": 0.022436,
          "y_mc_pass": 18.067897,
          "y_mc_fail": 1.8455229,
          "f_mc": 0.9073227,
          "f_mc_analytic_err": 0.0195907,
          "ratio_data_mc": 0.9680086,
          "ratio_analytic_err": 0.0323776,
          "f_data_boot_err": null,
          "f_mc_boot_err": null,
          "ratio_boot_err": null,
          "sigma_data_pass": 0.0042,
          "sigma_data_fail": 0.0042,
          "sigma_mc_pass": 0.0042,
          "sigma_mc_fail": 0.0042,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": -0.0023595,
          "est_gate_truncation_bias_f_mc": -0.0056274,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8223761,
          "f_mc_diag_lb": 0.8583131,
          "valid_boot_fraction": null
        },
        {
          "axis_name": "abs_dxy",
          "bin_index": 1,
          "low_edge": 0.01,
          "high_edge": 0.03,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 410,
          "raw_data_fail": 51,
          "raw_mc_pass": 1060,
          "raw_mc_fail": 86,
          "y_data_pass": 352.0,
          "y_data_fail": 44.0,
          "f_data": 0.8888889,
          "f_data_analytic_err": 0.0162738,
          "y_mc_pass": 27.0448849,
          "y_mc_fail": 2.7113238,
          "f_mc": 0.9088821,
          "f_mc_analytic_err": 0.0134403,
          "ratio_data_mc": 0.9780024,
          "ratio_analytic_err": 0.0230166,
          "f_data_boot_err": null,
          "f_mc_boot_err": null,
          "ratio_boot_err": null,
          "sigma_data_pass": 0.0042,
          "sigma_data_fail": 0.0042,
          "sigma_mc_pass": 0.0042,
          "sigma_mc_fail": 0.0042,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": -6.49e-05,
          "est_gate_truncation_bias_f_mc": -4.49e-05,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8416342,
          "f_mc_diag_lb": 0.8705155,
          "valid_boot_fraction": null
        },
        {
          "axis_name": "abs_dxy",
          "bin_index": 2,
          "low_edge": 0.03,
          "high_edge": 0.06,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 461,
          "raw_data_fail": 57,
          "raw_mc_pass": 1126,
          "raw_mc_fail": 108,
          "y_data_pass": 404.0,
          "y_data_fail": 51.0,
          "f_data": 0.8879121,
          "f_data_analytic_err": 0.0159336,
          "y_mc_pass": 30.667578,
          "y_mc_fail": 2.5062657,
          "f_mc": 0.9244505,
          "f_mc_analytic_err": 0.0129023,
          "ratio_data_mc": 0.9604755,
          "ratio_analytic_err": 0.021835,
          "f_data_boot_err": null,
          "f_mc_boot_err": null,
          "ratio_boot_err": null,
          "sigma_data_pass": 0.0042,
          "sigma_data_fail": 0.0042,
          "sigma_mc_pass": 0.0042,
          "sigma_mc_fail": 0.0042,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": -4.08e-05,
          "est_gate_truncation_bias_f_mc": -0.0005187,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8455018,
          "f_mc_diag_lb": 0.891868,
          "valid_boot_fraction": null
        },
        {
          "axis_name": "abs_dxy",
          "bin_index": 3,
          "low_edge": 0.06,
          "high_edge": 0.1,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 455,
          "raw_data_fail": 44,
          "raw_mc_pass": 1091,
          "raw_mc_fail": 108,
          "y_data_pass": 397.5,
          "y_data_fail": 36.5,
          "f_data": 0.9158986,
          "f_data_analytic_err": 0.0141451,
          "y_mc_pass": 29.5055821,
          "y_mc_fail": 2.437913,
          "f_mc": 0.9236805,
          "f_mc_analytic_err": 0.0135567,
          "ratio_data_mc": 0.9915752,
          "ratio_analytic_err": 0.021126,
          "f_data_boot_err": null,
          "f_mc_boot_err": null,
          "ratio_boot_err": null,
          "sigma_data_pass": 0.0042,
          "sigma_data_fail": 0.0042,
          "sigma_mc_pass": 0.0042,
          "sigma_mc_fail": 0.0042,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": -0.0004794,
          "est_gate_truncation_bias_f_mc": -0.0008848,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8813326,
          "f_mc_diag_lb": 0.8922897,
          "valid_boot_fraction": null
        },
        {
          "axis_name": "abs_dxy",
          "bin_index": 4,
          "low_edge": 0.1,
          "high_edge": 0.2,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 758,
          "raw_data_fail": 100,
          "raw_mc_pass": 1841,
          "raw_mc_fail": 224,
          "y_data_pass": 671.0,
          "y_data_fail": 83.0,
          "f_data": 0.8899204,
          "f_data_analytic_err": 0.0121084,
          "y_mc_pass": 47.8696742,
          "y_mc_fail": 5.8783322,
          "f_mc": 0.8906316,
          "f_mc_analytic_err": 0.0115944,
          "ratio_data_mc": 0.9992015,
          "ratio_analytic_err": 0.0188158,
          "f_data_boot_err": null,
          "f_mc_boot_err": null,
          "ratio_boot_err": null,
          "sigma_data_pass": 0.0042,
          "sigma_data_fail": 0.0042,
          "sigma_mc_pass": 0.0042,
          "sigma_mc_fail": 0.0042,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": -0.0,
          "est_gate_truncation_bias_f_mc": -0.0,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8571718,
          "f_mc_diag_lb": 0.8594509,
          "valid_boot_fraction": null
        },
        {
          "axis_name": "abs_dxy",
          "bin_index": 5,
          "low_edge": 0.2,
          "high_edge": 0.5,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 1105,
          "raw_data_fail": 157,
          "raw_mc_pass": 2635,
          "raw_mc_fail": 372,
          "y_data_pass": 945.0,
          "y_data_fail": 133.5,
          "f_data": 0.876217,
          "f_data_analytic_err": 0.0108584,
          "y_mc_pass": 70.8817498,
          "y_mc_fail": 9.9339257,
          "f_mc": 0.8770792,
          "f_mc_analytic_err": 0.0101068,
          "ratio_data_mc": 0.9990169,
          "ratio_analytic_err": 0.0169054,
          "f_data_boot_err": null,
          "f_mc_boot_err": null,
          "ratio_boot_err": null,
          "sigma_data_pass": 0.0042,
          "sigma_data_fail": 0.0042,
          "sigma_mc_pass": 0.0042,
          "sigma_mc_fail": 0.0042,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": 0.0,
          "est_gate_truncation_bias_f_mc": 0.0,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8434673,
          "f_mc_diag_lb": 0.8532448,
          "valid_boot_fraction": null
        },
        {
          "axis_name": "abs_dxy",
          "bin_index": 6,
          "low_edge": 0.5,
          "high_edge": 1.0,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 1128,
          "raw_data_fail": 209,
          "raw_mc_pass": 2706,
          "raw_mc_fail": 441,
          "y_data_pass": 944.5,
          "y_data_fail": 162.0,
          "f_data": 0.8535924,
          "f_data_analytic_err": 0.0119577,
          "y_mc_pass": 73.4791524,
          "y_mc_fail": 11.3921167,
          "f_mc": 0.8657718,
          "f_mc_analytic_err": 0.0105343,
          "ratio_data_mc": 0.9859323,
          "ratio_analytic_err": 0.018294,
          "f_data_boot_err": null,
          "f_mc_boot_err": null,
          "ratio_boot_err": null,
          "sigma_data_pass": 0.0042,
          "sigma_data_fail": 0.0042,
          "sigma_mc_pass": 0.0042,
          "sigma_mc_fail": 0.0042,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": 0.0,
          "est_gate_truncation_bias_f_mc": 0.0,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8133111,
          "f_mc_diag_lb": 0.8322359,
          "valid_boot_fraction": null
        }
      ],
      "excl_2024_pixel": [
        {
          "axis_name": "abs_dxy",
          "bin_index": 0,
          "low_edge": 0.0,
          "high_edge": 0.01,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 241,
          "raw_data_fail": 28,
          "raw_mc_pass": 622,
          "raw_mc_fail": 81,
          "y_data_pass": 213.2016007,
          "y_data_fail": 26.2488278,
          "f_data": 0.8903789,
          "f_data_analytic_err": 0.0235261,
          "y_mc_pass": 18.3446322,
          "y_mc_fail": 1.8864789,
          "f_mc": 0.9067536,
          "f_mc_analytic_err": 0.0190569,
          "ratio_data_mc": 0.9819414,
          "ratio_analytic_err": 0.033152,
          "f_data_boot_err": null,
          "f_mc_boot_err": null,
          "ratio_boot_err": null,
          "sigma_data_pass": 0.0040905,
          "sigma_data_fail": 0.0042913,
          "sigma_mc_pass": 0.0040905,
          "sigma_mc_fail": 0.0056901,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": -0.0073596,
          "est_gate_truncation_bias_f_mc": -0.0044759,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8265375,
          "f_mc_diag_lb": 0.862037,
          "valid_boot_fraction": null
        },
        {
          "axis_name": "abs_dxy",
          "bin_index": 1,
          "low_edge": 0.01,
          "high_edge": 0.03,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 399,
          "raw_data_fail": 51,
          "raw_mc_pass": 1033,
          "raw_mc_fail": 83,
          "y_data_pass": 357.8291939,
          "y_data_fail": 36.844091,
          "f_data": 0.9066466,
          "f_data_analytic_err": 0.017268,
          "y_mc_pass": 26.2913276,
          "y_mc_fail": 2.3985688,
          "f_mc": 0.9163967,
          "f_mc_analytic_err": 0.0132875,
          "ratio_data_mc": 0.9893604,
          "ratio_analytic_err": 0.0236825,
          "f_data_boot_err": null,
          "f_mc_boot_err": null,
          "ratio_boot_err": null,
          "sigma_data_pass": 0.0040905,
          "sigma_data_fail": 0.0056901,
          "sigma_mc_pass": 0.0040905,
          "sigma_mc_fail": 0.0049414,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": -0.0019022,
          "est_gate_truncation_bias_f_mc": -0.0001697,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8438485,
          "f_mc_diag_lb": 0.8718974,
          "valid_boot_fraction": null
        },
        {
          "axis_name": "abs_dxy",
          "bin_index": 2,
          "low_edge": 0.03,
          "high_edge": 0.06,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 451,
          "raw_data_fail": 56,
          "raw_mc_pass": 1090,
          "raw_mc_fail": 106,
          "y_data_pass": 394.5939423,
          "y_data_fail": 45.0215442,
          "f_data": 0.8975888,
          "f_data_analytic_err": 0.0162133,
          "y_mc_pass": 31.2866938,
          "y_mc_fail": 2.5723258,
          "f_mc": 0.9240283,
          "f_mc_analytic_err": 0.0128938,
          "ratio_data_mc": 0.9713867,
          "ratio_analytic_err": 0.0221721,
          "f_data_boot_err": null,
          "f_mc_boot_err": null,
          "ratio_boot_err": null,
          "sigma_data_pass": 0.0036888,
          "sigma_data_fail": 0.0053433,
          "sigma_mc_pass": 0.0045359,
          "sigma_mc_fail": 0.0069449,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": -0.0002928,
          "est_gate_truncation_bias_f_mc": -0.0004974,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8445187,
          "f_mc_diag_lb": 0.8949421,
          "valid_boot_fraction": null
        },
        {
          "axis_name": "abs_dxy",
          "bin_index": 3,
          "low_edge": 0.06,
          "high_edge": 0.1,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 441,
          "raw_data_fail": 41,
          "raw_mc_pass": 1056,
          "raw_mc_fail": 107,
          "y_data_pass": 405.9513269,
          "y_data_fail": 30.2834462,
          "f_data": 0.9305799,
          "f_data_analytic_err": 0.0137765,
          "y_mc_pass": 28.8092148,
          "y_mc_fail": 2.5902684,
          "f_mc": 0.917506,
          "f_mc_analytic_err": 0.0125929,
          "ratio_data_mc": 1.0142494,
          "ratio_analytic_err": 0.0204753,
          "f_data_boot_err": null,
          "f_mc_boot_err": null,
          "ratio_boot_err": null,
          "sigma_data_pass": 0.0045359,
          "sigma_data_fail": 0.0046175,
          "sigma_mc_pass": 0.0040905,
          "sigma_mc_fail": 0.0037266,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": -0.0023877,
          "est_gate_truncation_bias_f_mc": -8.68e-05,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8918804,
          "f_mc_diag_lb": 0.8855389,
          "valid_boot_fraction": null
        },
        {
          "axis_name": "abs_dxy",
          "bin_index": 4,
          "low_edge": 0.1,
          "high_edge": 0.2,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 736,
          "raw_data_fail": 98,
          "raw_mc_pass": 1791,
          "raw_mc_fail": 220,
          "y_data_pass": 670.2533903,
          "y_data_fail": 84.537627,
          "f_data": 0.8879986,
          "f_data_analytic_err": 0.0126098,
          "y_mc_pass": 47.2262892,
          "y_mc_fail": 6.2900108,
          "f_mc": 0.8824655,
          "f_mc_analytic_err": 0.0117485,
          "ratio_data_mc": 1.0062701,
          "ratio_analytic_err": 0.0195871,
          "f_data_boot_err": null,
          "f_mc_boot_err": null,
          "ratio_boot_err": null,
          "sigma_data_pass": 0.0045359,
          "sigma_data_fail": 0.0060615,
          "sigma_mc_pass": 0.0040905,
          "sigma_mc_fail": 0.0065521,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": -0.0,
          "est_gate_truncation_bias_f_mc": 0.0,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8588108,
          "f_mc_diag_lb": 0.8550583,
          "valid_boot_fraction": null
        },
        {
          "axis_name": "abs_dxy",
          "bin_index": 5,
          "low_edge": 0.2,
          "high_edge": 0.5,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 1071,
          "raw_data_fail": 152,
          "raw_mc_pass": 2588,
          "raw_mc_fail": 363,
          "y_data_pass": 930.5131392,
          "y_data_fail": 136.7866174,
          "f_data": 0.8718386,
          "f_data_analytic_err": 0.0113039,
          "y_mc_pass": 71.6483532,
          "y_mc_fail": 9.9068935,
          "f_mc": 0.8785254,
          "f_mc_analytic_err": 0.0098148,
          "ratio_data_mc": 0.9923887,
          "ratio_analytic_err": 0.0169846,
          "f_data_boot_err": null,
          "f_mc_boot_err": null,
          "ratio_boot_err": null,
          "sigma_data_pass": 0.0040905,
          "sigma_data_fail": 0.0056901,
          "sigma_mc_pass": 0.0045359,
          "sigma_mc_fail": 0.0060615,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": 0.0,
          "est_gate_truncation_bias_f_mc": 0.0,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8440438,
          "f_mc_diag_lb": 0.8554579,
          "valid_boot_fraction": null
        },
        {
          "axis_name": "abs_dxy",
          "bin_index": 6,
          "low_edge": 0.5,
          "high_edge": 1.0,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 1096,
          "raw_data_fail": 206,
          "raw_mc_pass": 2639,
          "raw_mc_fail": 428,
          "y_data_pass": 943.5931311,
          "y_data_fail": 182.0877793,
          "f_data": 0.8382421,
          "f_data_analytic_err": 0.0127395,
          "y_mc_pass": 73.0113054,
          "y_mc_fail": 11.3635351,
          "f_mc": 0.8653208,
          "f_mc_analytic_err": 0.0104565,
          "ratio_data_mc": 0.9687067,
          "ratio_analytic_err": 0.0188088,
          "f_data_boot_err": null,
          "f_mc_boot_err": null,
          "ratio_boot_err": null,
          "sigma_data_pass": 0.0045359,
          "sigma_data_fail": 0.0069449,
          "sigma_mc_pass": 0.0045359,
          "sigma_mc_fail": 0.0052904,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": 0.0,
          "est_gate_truncation_bias_f_mc": 0.0,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8084644,
          "f_mc_diag_lb": 0.8370822,
          "valid_boot_fraction": null
        }
      ],
      "unarbitrated_all_pairs": [
        {
          "axis_name": "abs_dxy",
          "bin_index": 0,
          "low_edge": 0.0,
          "high_edge": 0.01,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 249,
          "raw_data_fail": 31,
          "raw_mc_pass": 646,
          "raw_mc_fail": 83,
          "y_data_pass": 214.9714789,
          "y_data_fail": 30.0142216,
          "f_data": 0.8774858,
          "f_data_analytic_err": 0.0242828,
          "y_mc_pass": 18.7093083,
          "y_mc_fail": 1.8954735,
          "f_mc": 0.9080081,
          "f_mc_analytic_err": 0.0187699,
          "ratio_data_mc": 0.9663855,
          "ratio_analytic_err": 0.0333804,
          "f_data_boot_err": null,
          "f_mc_boot_err": null,
          "ratio_boot_err": null,
          "sigma_data_pass": 0.0040905,
          "sigma_data_fail": 0.0049414,
          "sigma_mc_pass": 0.0040905,
          "sigma_mc_fail": 0.0056901,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": -0.0047418,
          "est_gate_truncation_bias_f_mc": -0.0043102,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8146302,
          "f_mc_diag_lb": 0.8610274,
          "valid_boot_fraction": null
        },
        {
          "axis_name": "abs_dxy",
          "bin_index": 1,
          "low_edge": 0.01,
          "high_edge": 0.03,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 415,
          "raw_data_fail": 51,
          "raw_mc_pass": 1075,
          "raw_mc_fail": 86,
          "y_data_pass": 369.4590423,
          "y_data_fail": 36.844091,
          "f_data": 0.9093187,
          "f_data_analytic_err": 0.0168077,
          "y_mc_pass": 27.3163994,
          "y_mc_fail": 2.5875807,
          "f_mc": 0.9134704,
          "f_mc_analytic_err": 0.0130103,
          "ratio_data_mc": 0.9954551,
          "ratio_analytic_err": 0.0232286,
          "f_data_boot_err": null,
          "f_mc_boot_err": null,
          "ratio_boot_err": null,
          "sigma_data_pass": 0.0040905,
          "sigma_data_fail": 0.0056901,
          "sigma_mc_pass": 0.0040905,
          "sigma_mc_fail": 0.0049414,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": -0.0018513,
          "est_gate_truncation_bias_f_mc": -6.03e-05,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8481681,
          "f_mc_diag_lb": 0.8716693,
          "valid_boot_fraction": null
        },
        {
          "axis_name": "abs_dxy",
          "bin_index": 2,
          "low_edge": 0.03,
          "high_edge": 0.06,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 462,
          "raw_data_fail": 57,
          "raw_mc_pass": 1145,
          "raw_mc_fail": 108,
          "y_data_pass": 405.0118125,
          "y_data_fail": 46.6316486,
          "f_data": 0.8967512,
          "f_data_analytic_err": 0.0159512,
          "y_mc_pass": 32.0260568,
          "y_mc_fail": 2.6228768,
          "f_mc": 0.9243014,
          "f_mc_analytic_err": 0.0126944,
          "ratio_data_mc": 0.9701935,
          "ratio_analytic_err": 0.021803,
          "f_data_boot_err": null,
          "f_mc_boot_err": null,
          "ratio_boot_err": null,
          "sigma_data_pass": 0.0036888,
          "sigma_data_fail": 0.0053433,
          "sigma_mc_pass": 0.0045359,
          "sigma_mc_fail": 0.0069449,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": -0.0001956,
          "est_gate_truncation_bias_f_mc": -0.0004133,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8459322,
          "f_mc_diag_lb": 0.8955545,
          "valid_boot_fraction": null
        },
        {
          "axis_name": "abs_dxy",
          "bin_index": 3,
          "low_edge": 0.06,
          "high_edge": 0.1,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 460,
          "raw_data_fail": 44,
          "raw_mc_pass": 1105,
          "raw_mc_fail": 111,
          "y_data_pass": 418.1084711,
          "y_data_fail": 33.8386554,
          "f_data": 0.925127,
          "f_data_analytic_err": 0.0138777,
          "y_mc_pass": 30.5872063,
          "y_mc_fail": 2.6317808,
          "f_mc": 0.9207748,
          "f_mc_analytic_err": 0.0122758,
          "ratio_data_mc": 1.0047266,
          "ratio_analytic_err": 0.020164,
          "f_data_boot_err": null,
          "f_mc_boot_err": null,
          "ratio_boot_err": null,
          "sigma_data_pass": 0.0045359,
          "sigma_data_fail": 0.0046175,
          "sigma_mc_pass": 0.0045359,
          "sigma_mc_fail": 0.0040301,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": -0.0013736,
          "est_gate_truncation_bias_f_mc": -0.0001089,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8877299,
          "f_mc_diag_lb": 0.8900356,
          "valid_boot_fraction": null
        },
        {
          "axis_name": "abs_dxy",
          "bin_index": 4,
          "low_edge": 0.1,
          "high_edge": 0.2,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 769,
          "raw_data_fail": 104,
          "raw_mc_pass": 1867,
          "raw_mc_fail": 225,
          "y_data_pass": 691.0793809,
          "y_data_fail": 87.1479901,
          "f_data": 0.8880173,
          "f_data_analytic_err": 0.0124514,
          "y_mc_pass": 48.4585905,
          "y_mc_fail": 6.2357242,
          "f_mc": 0.8859895,
          "f_mc_analytic_err": 0.0115942,
          "ratio_data_mc": 1.0022887,
          "ratio_analytic_err": 0.0192234,
          "f_data_boot_err": null,
          "f_mc_boot_err": null,
          "ratio_boot_err": null,
          "sigma_data_pass": 0.0045359,
          "sigma_data_fail": 0.0052904,
          "sigma_mc_pass": 0.0040905,
          "sigma_mc_fail": 0.0065521,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": -0.0,
          "est_gate_truncation_bias_f_mc": -0.0,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8581357,
          "f_mc_diag_lb": 0.8590049,
          "valid_boot_fraction": null
        },
        {
          "axis_name": "abs_dxy",
          "bin_index": 5,
          "low_edge": 0.2,
          "high_edge": 0.5,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 1113,
          "raw_data_fail": 158,
          "raw_mc_pass": 2665,
          "raw_mc_fail": 377,
          "y_data_pass": 951.2324873,
          "y_data_fail": 141.5506569,
          "f_data": 0.8704678,
          "f_data_analytic_err": 0.0111855,
          "y_mc_pass": 72.6227603,
          "y_mc_fail": 9.9481826,
          "f_mc": 0.8795196,
          "f_mc_analytic_err": 0.0098813,
          "ratio_data_mc": 0.9897082,
          "ratio_analytic_err": 0.0168932,
          "f_data_boot_err": null,
          "f_mc_boot_err": null,
          "ratio_boot_err": null,
          "sigma_data_pass": 0.0040905,
          "sigma_data_fail": 0.0056901,
          "sigma_mc_pass": 0.0045359,
          "sigma_mc_fail": 0.0052904,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": 0.0,
          "est_gate_truncation_bias_f_mc": 0.0,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8435241,
          "f_mc_diag_lb": 0.8559901,
          "valid_boot_fraction": null
        },
        {
          "axis_name": "abs_dxy",
          "bin_index": 6,
          "low_edge": 0.5,
          "high_edge": 1.0,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 1147,
          "raw_data_fail": 215,
          "raw_mc_pass": 2730,
          "raw_mc_fail": 447,
          "y_data_pass": 967.9715041,
          "y_data_fail": 187.7073884,
          "f_data": 0.8375782,
          "f_data_analytic_err": 0.012663,
          "y_mc_pass": 76.4625429,
          "y_mc_fail": 11.6228777,
          "f_mc": 0.8680499,
          "f_mc_analytic_err": 0.0100978,
          "ratio_data_mc": 0.9648964,
          "ratio_analytic_err": 0.0184063,
          "f_data_boot_err": null,
          "f_mc_boot_err": null,
          "ratio_boot_err": null,
          "sigma_data_pass": 0.0045359,
          "sigma_data_fail": 0.0069449,
          "sigma_mc_pass": 0.0050299,
          "sigma_mc_fail": 0.0049256,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": 0.0,
          "est_gate_truncation_bias_f_mc": 0.0,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8078746,
          "f_mc_diag_lb": 0.839925,
          "valid_boot_fraction": null
        }
      ],
      "pos_leg_only": [
        {
          "axis_name": "abs_dxy",
          "bin_index": 0,
          "low_edge": 0.0,
          "high_edge": 0.01,
          "valid": false,
          "status": "insufficient_data(d:ok|m:boundary_unresolved_fail_signal)",
          "raw_data_pass": 129,
          "raw_data_fail": 18,
          "raw_mc_pass": 320,
          "raw_mc_fail": 35,
          "y_data_pass": 114.0589327,
          "y_data_fail": 15.6978637,
          "f_data": 0.8790209,
          "f_data_analytic_err": 0.0320094,
          "y_mc_pass": 9.3019244,
          "y_mc_fail": 0.404799,
          "f_mc": null,
          "f_mc_analytic_err": null,
          "ratio_data_mc": null,
          "ratio_analytic_err": null,
          "f_data_boot_err": null,
          "f_mc_boot_err": null,
          "ratio_boot_err": null,
          "sigma_data_pass": 0.0045359,
          "sigma_data_fail": 0.0052904,
          "sigma_mc_pass": 0.0040905,
          "sigma_mc_fail": 0.0056901,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": -0.0247871,
          "est_gate_truncation_bias_f_mc": -0.0385388,
          "gate_bias_warning": true,
          "f_data_diag_lb": 0.7850403,
          "f_mc_diag_lb": 0.8647513,
          "valid_boot_fraction": null
        },
        {
          "axis_name": "abs_dxy",
          "bin_index": 1,
          "low_edge": 0.01,
          "high_edge": 0.03,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 202,
          "raw_data_fail": 30,
          "raw_mc_pass": 538,
          "raw_mc_fail": 35,
          "y_data_pass": 176.4383036,
          "y_data_fail": 19.358991,
          "f_data": 0.9011274,
          "f_data_analytic_err": 0.0262619,
          "y_mc_pass": 14.7974312,
          "y_mc_fail": 0.9189868,
          "f_mc": 0.941527,
          "f_mc_analytic_err": 0.0153608,
          "ratio_data_mc": 0.9570914,
          "ratio_analytic_err": 0.0319661,
          "f_data_boot_err": null,
          "f_mc_boot_err": null,
          "ratio_boot_err": null,
          "sigma_data_pass": 0.0040905,
          "sigma_data_fail": 0.0065521,
          "sigma_mc_pass": 0.0040905,
          "sigma_mc_fail": 0.0042913,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": -0.0206174,
          "est_gate_truncation_bias_f_mc": -0.0102328,
          "gate_bias_warning": true,
          "f_data_diag_lb": 0.8020349,
          "f_mc_diag_lb": 0.8897295,
          "valid_boot_fraction": null
        },
        {
          "axis_name": "abs_dxy",
          "bin_index": 2,
          "low_edge": 0.03,
          "high_edge": 0.06,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 215,
          "raw_data_fail": 31,
          "raw_mc_pass": 586,
          "raw_mc_fail": 54,
          "y_data_pass": 193.6495473,
          "y_data_fail": 24.7554029,
          "f_data": 0.8866537,
          "f_data_analytic_err": 0.0242982,
          "y_mc_pass": 16.0661668,
          "y_mc_fail": 0.9137659,
          "f_mc": 0.9461855,
          "f_mc_analytic_err": 0.0169318,
          "ratio_data_mc": 0.9370822,
          "ratio_analytic_err": 0.0306703,
          "f_data_boot_err": null,
          "f_mc_boot_err": null,
          "ratio_boot_err": null,
          "sigma_data_pass": 0.0036888,
          "sigma_data_fail": 0.0046639,
          "sigma_mc_pass": 0.0045359,
          "sigma_mc_fail": 0.0069449,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": -0.0083474,
          "est_gate_truncation_bias_f_mc": -0.0183341,
          "gate_bias_warning": true,
          "f_data_diag_lb": 0.8114129,
          "f_mc_diag_lb": 0.8896856,
          "valid_boot_fraction": null
        },
        {
          "axis_name": "abs_dxy",
          "bin_index": 3,
          "low_edge": 0.06,
          "high_edge": 0.1,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 226,
          "raw_data_fail": 20,
          "raw_mc_pass": 541,
          "raw_mc_fail": 45,
          "y_data_pass": 204.330367,
          "y_data_fail": 14.1084437,
          "f_data": 0.9354124,
          "f_data_analytic_err": 0.0175493,
          "y_mc_pass": 15.9350767,
          "y_mc_fail": 0.8113756,
          "f_mc": 0.9515494,
          "f_mc_analytic_err": 0.0148384,
          "ratio_data_mc": 0.9830413,
          "ratio_analytic_err": 0.0239819,
          "f_data_boot_err": null,
          "f_mc_boot_err": null,
          "ratio_boot_err": null,
          "sigma_data_pass": 0.0045359,
          "sigma_data_fail": 0.0040301,
          "sigma_mc_pass": 0.0040905,
          "sigma_mc_fail": 0.0042913,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": -0.0132362,
          "est_gate_truncation_bias_f_mc": -0.0150144,
          "gate_bias_warning": true,
          "f_data_diag_lb": 0.8886909,
          "f_mc_diag_lb": 0.9047837,
          "valid_boot_fraction": null
        },
        {
          "axis_name": "abs_dxy",
          "bin_index": 4,
          "low_edge": 0.1,
          "high_edge": 0.2,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 381,
          "raw_data_fail": 46,
          "raw_mc_pass": 938,
          "raw_mc_fail": 114,
          "y_data_pass": 353.0702479,
          "y_data_fail": 35.0737889,
          "f_data": 0.9096372,
          "f_data_analytic_err": 0.0156521,
          "y_mc_pass": 24.6371573,
          "y_mc_fail": 2.3896361,
          "f_mc": 0.9115827,
          "f_mc_analytic_err": 0.0155189,
          "ratio_data_mc": 0.9978658,
          "ratio_analytic_err": 0.0241538,
          "f_data_boot_err": null,
          "f_mc_boot_err": null,
          "ratio_boot_err": null,
          "sigma_data_pass": 0.0045359,
          "sigma_data_fail": 0.0052904,
          "sigma_mc_pass": 0.0040905,
          "sigma_mc_fail": 0.0065521,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": -0.0008692,
          "est_gate_truncation_bias_f_mc": -0.0009953,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8650246,
          "f_mc_diag_lb": 0.8568689,
          "valid_boot_fraction": null
        },
        {
          "axis_name": "abs_dxy",
          "bin_index": 5,
          "low_edge": 0.2,
          "high_edge": 0.5,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 534,
          "raw_data_fail": 78,
          "raw_mc_pass": 1310,
          "raw_mc_fail": 193,
          "y_data_pass": 469.430019,
          "y_data_fail": 66.0543411,
          "f_data": 0.8766456,
          "f_data_analytic_err": 0.0154709,
          "y_mc_pass": 36.4022841,
          "y_mc_fail": 5.0498683,
          "f_mc": 0.878176,
          "f_mc_analytic_err": 0.0138138,
          "ratio_data_mc": 0.9982574,
          "ratio_analytic_err": 0.0235995,
          "f_data_boot_err": null,
          "f_mc_boot_err": null,
          "ratio_boot_err": null,
          "sigma_data_pass": 0.0040905,
          "sigma_data_fail": 0.0056901,
          "sigma_mc_pass": 0.0050299,
          "sigma_mc_fail": 0.006383,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": -2.4e-06,
          "est_gate_truncation_bias_f_mc": -1e-07,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8360587,
          "f_mc_diag_lb": 0.8433791,
          "valid_boot_fraction": null
        },
        {
          "axis_name": "abs_dxy",
          "bin_index": 6,
          "low_edge": 0.5,
          "high_edge": 1.0,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 581,
          "raw_data_fail": 96,
          "raw_mc_pass": 1365,
          "raw_mc_fail": 226,
          "y_data_pass": 506.4213564,
          "y_data_fail": 81.6280597,
          "f_data": 0.8611884,
          "f_data_analytic_err": 0.0155394,
          "y_mc_pass": 37.3152021,
          "y_mc_fail": 5.928431,
          "f_mc": 0.8629063,
          "f_mc_analytic_err": 0.0136831,
          "ratio_data_mc": 0.9980092,
          "ratio_analytic_err": 0.0239738,
          "f_data_boot_err": null,
          "f_mc_boot_err": null,
          "ratio_boot_err": null,
          "sigma_data_pass": 0.0045359,
          "sigma_data_fail": 0.0060615,
          "sigma_mc_pass": 0.0045359,
          "sigma_mc_fail": 0.0052904,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": -1e-07,
          "est_gate_truncation_bias_f_mc": -0.0,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8246947,
          "f_mc_diag_lb": 0.8252916,
          "valid_boot_fraction": null
        }
      ],
      "alt_tail_shape": [
        {
          "axis_name": "abs_dxy",
          "bin_index": 0,
          "low_edge": 0.0,
          "high_edge": 0.01,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 245,
          "raw_data_fail": 30,
          "raw_mc_pass": 640,
          "raw_mc_fail": 82,
          "y_data_pass": 223.3306068,
          "y_data_fail": 27.8501196,
          "f_data": 0.8891232,
          "f_data_analytic_err": 0.0232161,
          "y_mc_pass": 19.2384715,
          "y_mc_fail": 1.89753,
          "f_mc": 0.9102228,
          "f_mc_analytic_err": 0.0186045,
          "ratio_data_mc": 0.9768192,
          "ratio_analytic_err": 0.0323911,
          "f_data_boot_err": null,
          "f_mc_boot_err": null,
          "ratio_boot_err": null,
          "sigma_data_pass": 0.0040905,
          "sigma_data_fail": 0.0037266,
          "sigma_mc_pass": 0.0036888,
          "sigma_mc_fail": 0.0053433,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": -0.0063746,
          "est_gate_truncation_bias_f_mc": -0.0048125,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8252801,
          "f_mc_diag_lb": 0.8667872,
          "valid_boot_fraction": null
        },
        {
          "axis_name": "abs_dxy",
          "bin_index": 1,
          "low_edge": 0.01,
          "high_edge": 0.03,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 410,
          "raw_data_fail": 51,
          "raw_mc_pass": 1060,
          "raw_mc_fail": 86,
          "y_data_pass": 373.0190228,
          "y_data_fail": 36.9592733,
          "f_data": 0.9098507,
          "f_data_analytic_err": 0.0169745,
          "y_mc_pass": 27.4064647,
          "y_mc_fail": 2.5744482,
          "f_mc": 0.9141304,
          "f_mc_analytic_err": 0.0131335,
          "ratio_data_mc": 0.9953182,
          "ratio_analytic_err": 0.0234371,
          "f_data_boot_err": null,
          "f_mc_boot_err": null,
          "ratio_boot_err": null,
          "sigma_data_pass": 0.0036888,
          "sigma_data_fail": 0.0053433,
          "sigma_mc_pass": 0.0036888,
          "sigma_mc_fail": 0.0046639,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": -0.002157,
          "est_gate_truncation_bias_f_mc": -8.5e-05,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.849,
          "f_mc_diag_lb": 0.8719649,
          "valid_boot_fraction": null
        },
        {
          "axis_name": "abs_dxy",
          "bin_index": 2,
          "low_edge": 0.03,
          "high_edge": 0.06,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 461,
          "raw_data_fail": 57,
          "raw_mc_pass": 1126,
          "raw_mc_fail": 108,
          "y_data_pass": 412.0364268,
          "y_data_fail": 47.1516077,
          "f_data": 0.8973153,
          "f_data_analytic_err": 0.0160139,
          "y_mc_pass": 32.6057607,
          "y_mc_fail": 2.7482153,
          "f_mc": 0.9222657,
          "f_mc_analytic_err": 0.0132923,
          "ratio_data_mc": 0.9729465,
          "ratio_analytic_err": 0.0223189,
          "f_data_boot_err": null,
          "f_mc_boot_err": null,
          "ratio_boot_err": null,
          "sigma_data_pass": 0.0033265,
          "sigma_data_fail": 0.0050742,
          "sigma_mc_pass": 0.0040905,
          "sigma_mc_fail": 0.0065521,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": -0.0002298,
          "est_gate_truncation_bias_f_mc": -0.0005828,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8481584,
          "f_mc_diag_lb": 0.8931596,
          "valid_boot_fraction": null
        },
        {
          "axis_name": "abs_dxy",
          "bin_index": 3,
          "low_edge": 0.06,
          "high_edge": 0.1,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 455,
          "raw_data_fail": 44,
          "raw_mc_pass": 1091,
          "raw_mc_fail": 108,
          "y_data_pass": 426.3759041,
          "y_data_fail": 33.8417366,
          "f_data": 0.9264658,
          "f_data_analytic_err": 0.0137892,
          "y_mc_pass": 31.1263564,
          "y_mc_fail": 2.4853763,
          "f_mc": 0.9260563,
          "f_mc_analytic_err": 0.0118048,
          "ratio_data_mc": 1.0004422,
          "ratio_analytic_err": 0.0196051,
          "f_data_boot_err": null,
          "f_mc_boot_err": null,
          "ratio_boot_err": null,
          "sigma_data_pass": 0.0040905,
          "sigma_data_fail": 0.0037266,
          "sigma_mc_pass": 0.0040905,
          "sigma_mc_fail": 0.0032363,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": -0.0015133,
          "est_gate_truncation_bias_f_mc": -0.0001634,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8896927,
          "f_mc_diag_lb": 0.8961471,
          "valid_boot_fraction": null
        },
        {
          "axis_name": "abs_dxy",
          "bin_index": 4,
          "low_edge": 0.1,
          "high_edge": 0.2,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 758,
          "raw_data_fail": 100,
          "raw_mc_pass": 1841,
          "raw_mc_fail": 224,
          "y_data_pass": 705.3305666,
          "y_data_fail": 85.0530894,
          "f_data": 0.8923901,
          "f_data_analytic_err": 0.012076,
          "y_mc_pass": 49.2047022,
          "y_mc_fail": 6.6899329,
          "f_mc": 0.8803117,
          "f_mc_analytic_err": 0.0127881,
          "ratio_data_mc": 1.0137206,
          "ratio_analytic_err": 0.0201256,
          "f_data_boot_err": null,
          "f_mc_boot_err": null,
          "ratio_boot_err": null,
          "sigma_data_pass": 0.0040905,
          "sigma_data_fail": 0.0049414,
          "sigma_mc_pass": 0.0036888,
          "sigma_mc_fail": 0.0070137,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": -0.0,
          "est_gate_truncation_bias_f_mc": -0.0,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8631454,
          "f_mc_diag_lb": 0.8518322,
          "valid_boot_fraction": null
        },
        {
          "axis_name": "abs_dxy",
          "bin_index": 5,
          "low_edge": 0.2,
          "high_edge": 0.5,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 1105,
          "raw_data_fail": 157,
          "raw_mc_pass": 2635,
          "raw_mc_fail": 372,
          "y_data_pass": 977.4302735,
          "y_data_fail": 144.82842,
          "f_data": 0.8709492,
          "f_data_analytic_err": 0.0111795,
          "y_mc_pass": 74.2564198,
          "y_mc_fail": 10.2724851,
          "f_mc": 0.8784737,
          "f_mc_analytic_err": 0.0099825,
          "ratio_data_mc": 0.9914345,
          "ratio_analytic_err": 0.0169964,
          "f_data_boot_err": null,
          "f_mc_boot_err": null,
          "ratio_boot_err": null,
          "sigma_data_pass": 0.0036888,
          "sigma_data_fail": 0.0053433,
          "sigma_mc_pass": 0.0040905,
          "sigma_mc_fail": 0.0056901,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": 0.0,
          "est_gate_truncation_bias_f_mc": 0.0,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8452913,
          "f_mc_diag_lb": 0.8557464,
          "valid_boot_fraction": null
        },
        {
          "axis_name": "abs_dxy",
          "bin_index": 6,
          "low_edge": 0.5,
          "high_edge": 1.0,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 1128,
          "raw_data_fail": 209,
          "raw_mc_pass": 2706,
          "raw_mc_fail": 441,
          "y_data_pass": 995.6194582,
          "y_data_fail": 193.8219771,
          "f_data": 0.8370479,
          "f_data_analytic_err": 0.013026,
          "y_mc_pass": 77.9063769,
          "y_mc_fail": 12.0433207,
          "f_mc": 0.8661105,
          "f_mc_analytic_err": 0.0101726,
          "ratio_data_mc": 0.9664447,
          "ratio_analytic_err": 0.0188424,
          "f_data_boot_err": null,
          "f_mc_boot_err": null,
          "ratio_boot_err": null,
          "sigma_data_pass": 0.0040905,
          "sigma_data_fail": 0.0065521,
          "sigma_mc_pass": 0.0045359,
          "sigma_mc_fail": 0.0046175,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": 0.0,
          "est_gate_truncation_bias_f_mc": 0.0,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8069664,
          "f_mc_diag_lb": 0.8406327,
          "valid_boot_fraction": null
        }
      ],
      "frozen_equal_sigma": [
        {
          "axis_name": "abs_dxy",
          "bin_index": 0,
          "low_edge": 0.0,
          "high_edge": 0.01,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 245,
          "raw_data_fail": 30,
          "raw_mc_pass": 640,
          "raw_mc_fail": 82,
          "y_data_pass": 220.8467026,
          "y_data_fail": 28.5047688,
          "f_data": 0.8856844,
          "f_data_analytic_err": 0.0234025,
          "y_mc_pass": 18.6875496,
          "y_mc_fail": 1.6299595,
          "f_mc": 0.9197756,
          "f_mc_analytic_err": 0.0173571,
          "ratio_data_mc": 0.9629353,
          "ratio_analytic_err": 0.0312664,
          "f_data_boot_err": null,
          "f_mc_boot_err": null,
          "ratio_boot_err": null,
          "sigma_data_pass": 0.004462,
          "sigma_data_fail": 0.004462,
          "sigma_mc_pass": 0.0039659,
          "sigma_mc_fail": 0.0039659,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": -0.0056126,
          "est_gate_truncation_bias_f_mc": -0.0054148,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8235125,
          "f_mc_diag_lb": 0.8629999,
          "valid_boot_fraction": null
        },
        {
          "axis_name": "abs_dxy",
          "bin_index": 1,
          "low_edge": 0.01,
          "high_edge": 0.03,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 410,
          "raw_data_fail": 51,
          "raw_mc_pass": 1060,
          "raw_mc_fail": 86,
          "y_data_pass": 372.9535554,
          "y_data_fail": 34.7865361,
          "f_data": 0.9146845,
          "f_data_analytic_err": 0.01636,
          "y_mc_pass": 27.6472166,
          "y_mc_fail": 2.5494042,
          "f_mc": 0.9155732,
          "f_mc_analytic_err": 0.012824,
          "ratio_data_mc": 0.9990294,
          "ratio_analytic_err": 0.0226956,
          "f_data_boot_err": null,
          "f_mc_boot_err": null,
          "ratio_boot_err": null,
          "sigma_data_pass": 0.004462,
          "sigma_data_fail": 0.004462,
          "sigma_mc_pass": 0.004462,
          "sigma_mc_fail": 0.004462,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": -0.0023353,
          "est_gate_truncation_bias_f_mc": -7.12e-05,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.849341,
          "f_mc_diag_lb": 0.8730536,
          "valid_boot_fraction": null
        },
        {
          "axis_name": "abs_dxy",
          "bin_index": 2,
          "low_edge": 0.03,
          "high_edge": 0.06,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 461,
          "raw_data_fail": 57,
          "raw_mc_pass": 1126,
          "raw_mc_fail": 108,
          "y_data_pass": 409.5854582,
          "y_data_fail": 42.7672572,
          "f_data": 0.905456,
          "f_data_analytic_err": 0.0151985,
          "y_mc_pass": 32.363563,
          "y_mc_fail": 2.3770289,
          "f_mc": 0.9315778,
          "f_mc_analytic_err": 0.0119839,
          "ratio_data_mc": 0.9719596,
          "ratio_analytic_err": 0.020555,
          "f_data_boot_err": null,
          "f_mc_boot_err": null,
          "ratio_boot_err": null,
          "sigma_data_pass": 0.0039659,
          "sigma_data_fail": 0.0039659,
          "sigma_mc_pass": 0.0050201,
          "sigma_mc_fail": 0.0050201,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": -0.0003145,
          "est_gate_truncation_bias_f_mc": -0.0006273,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8474477,
          "f_mc_diag_lb": 0.8972486,
          "valid_boot_fraction": null
        },
        {
          "axis_name": "abs_dxy",
          "bin_index": 3,
          "low_edge": 0.06,
          "high_edge": 0.1,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 455,
          "raw_data_fail": 44,
          "raw_mc_pass": 1091,
          "raw_mc_fail": 108,
          "y_data_pass": 417.3439784,
          "y_data_fail": 33.7780712,
          "f_data": 0.9251243,
          "f_data_analytic_err": 0.0139006,
          "y_mc_pass": 30.5726924,
          "y_mc_fail": 2.6411344,
          "f_mc": 0.9204809,
          "f_mc_analytic_err": 0.0123819,
          "ratio_data_mc": 1.0050446,
          "ratio_analytic_err": 0.0202689,
          "f_data_boot_err": null,
          "f_mc_boot_err": null,
          "ratio_boot_err": null,
          "sigma_data_pass": 0.004462,
          "sigma_data_fail": 0.004462,
          "sigma_mc_pass": 0.004462,
          "sigma_mc_fail": 0.004462,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": -0.001403,
          "est_gate_truncation_bias_f_mc": -0.0001233,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.887584,
          "f_mc_diag_lb": 0.8900774,
          "valid_boot_fraction": null
        },
        {
          "axis_name": "abs_dxy",
          "bin_index": 4,
          "low_edge": 0.1,
          "high_edge": 0.2,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 758,
          "raw_data_fail": 100,
          "raw_mc_pass": 1841,
          "raw_mc_fail": 224,
          "y_data_pass": 689.2333301,
          "y_data_fail": 80.0419071,
          "f_data": 0.8959515,
          "f_data_analytic_err": 0.0119124,
          "y_mc_pass": 49.294501,
          "y_mc_fail": 5.3643816,
          "f_mc": 0.9018571,
          "f_mc_analytic_err": 0.0110004,
          "ratio_data_mc": 0.9934518,
          "ratio_analytic_err": 0.0179251,
          "f_data_boot_err": null,
          "f_mc_boot_err": null,
          "ratio_boot_err": null,
          "sigma_data_pass": 0.004462,
          "sigma_data_fail": 0.004462,
          "sigma_mc_pass": 0.004462,
          "sigma_mc_fail": 0.004462,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": -0.0,
          "est_gate_truncation_bias_f_mc": -0.0,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8604165,
          "f_mc_diag_lb": 0.8632879,
          "valid_boot_fraction": null
        },
        {
          "axis_name": "abs_dxy",
          "bin_index": 5,
          "low_edge": 0.2,
          "high_edge": 0.5,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 1105,
          "raw_data_fail": 157,
          "raw_mc_pass": 2635,
          "raw_mc_fail": 372,
          "y_data_pass": 966.9279667,
          "y_data_fail": 133.4825094,
          "f_data": 0.8786975,
          "f_data_analytic_err": 0.0110857,
          "y_mc_pass": 72.7005162,
          "y_mc_fail": 9.281965,
          "f_mc": 0.8867811,
          "f_mc_analytic_err": 0.0095659,
          "ratio_data_mc": 0.9908843,
          "ratio_analytic_err": 0.0164477,
          "f_data_boot_err": null,
          "f_mc_boot_err": null,
          "ratio_boot_err": null,
          "sigma_data_pass": 0.004462,
          "sigma_data_fail": 0.004462,
          "sigma_mc_pass": 0.004462,
          "sigma_mc_fail": 0.004462,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": 0.0,
          "est_gate_truncation_bias_f_mc": 0.0,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.8465477,
          "f_mc_diag_lb": 0.8578107,
          "valid_boot_fraction": null
        },
        {
          "axis_name": "abs_dxy",
          "bin_index": 6,
          "low_edge": 0.5,
          "high_edge": 1.0,
          "valid": true,
          "status": "ok",
          "raw_data_pass": 1128,
          "raw_data_fail": 209,
          "raw_mc_pass": 2706,
          "raw_mc_fail": 441,
          "y_data_pass": 964.7654945,
          "y_data_fail": 156.0063205,
          "f_data": 0.8608046,
          "f_data_analytic_err": 0.0121318,
          "y_mc_pass": 76.1348291,
          "y_mc_fail": 11.7553574,
          "f_mc": 0.8662495,
          "f_mc_analytic_err": 0.0101324,
          "ratio_data_mc": 0.9937144,
          "ratio_analytic_err": 0.0182,
          "f_data_boot_err": null,
          "f_mc_boot_err": null,
          "ratio_boot_err": null,
          "sigma_data_pass": 0.004462,
          "sigma_data_fail": 0.004462,
          "sigma_mc_pass": 0.0050201,
          "sigma_mc_fail": 0.0050201,
          "hit_data_fail_sigma_bound": false,
          "hit_mc_fail_sigma_bound": false,
          "est_gate_truncation_bias_f_data": 0.0,
          "est_gate_truncation_bias_f_mc": 0.0,
          "gate_bias_warning": false,
          "f_data_diag_lb": 0.816487,
          "f_mc_diag_lb": 0.8375501,
          "valid_boot_fraction": null
        }
      ]
    },
    "bootstrap_covariance_by_axis": {
      "abs_dxy": [
        [
          0.0009149,
          8.98e-05,
          -2.87e-05,
          -2.49e-05,
          -9.9e-06,
          2.56e-05,
          -5.75e-05
        ],
        [
          8.98e-05,
          0.000586,
          -6.24e-05,
          -1.19e-05,
          1.09e-05,
          -2.1e-06,
          2.5e-05
        ],
        [
          -2.87e-05,
          -6.24e-05,
          0.0005359,
          3.28e-05,
          1.5e-05,
          -1.41e-05,
          -6.48e-05
        ],
        [
          -2.49e-05,
          -1.19e-05,
          3.28e-05,
          0.0003046,
          -1.26e-05,
          -3.7e-05,
          -5.66e-05
        ],
        [
          -9.9e-06,
          1.09e-05,
          1.5e-05,
          -1.26e-05,
          0.0002847,
          1.76e-05,
          -2.7e-05
        ],
        [
          2.56e-05,
          -2.1e-06,
          -1.41e-05,
          -3.7e-05,
          1.76e-05,
          0.0002741,
          -5.15e-05
        ],
        [
          -5.75e-05,
          2.5e-05,
          -6.48e-05,
          -5.66e-05,
          -2.7e-05,
          -5.15e-05,
          0.0003605
        ]
      ],
      "dr_third": [
        [
          0.000423,
          -4.8e-06,
          -4e-06,
          -5.91e-05,
          null
        ],
        [
          -4.8e-06,
          0.0002384,
          -7.6e-06,
          -4.55e-05,
          null
        ],
        [
          -4e-06,
          -7.6e-06,
          0.000161,
          -1.48e-05,
          null
        ],
        [
          -5.91e-05,
          -4.55e-05,
          -1.48e-05,
          0.0003019,
          null
        ],
        [
          null,
          null,
          null,
          null,
          null
        ]
      ],
      "pt_raw": [
        [
          0.0001236,
          -1.97e-05,
          -2.52e-05,
          1.25e-05,
          null,
          null
        ],
        [
          -1.97e-05,
          0.0002471,
          -1e-06,
          -2.13e-05,
          null,
          null
        ],
        [
          -2.52e-05,
          -1e-06,
          0.0003587,
          0.0001515,
          null,
          null
        ],
        [
          1.25e-05,
          -2.13e-05,
          0.0001515,
          0.0006239,
          null,
          null
        ],
        [
          null,
          null,
          null,
          null,
          null,
          null
        ],
        [
          null,
          null,
          null,
          null,
          null,
          null
        ]
      ],
      "abseta": [
        [
          0.0001442,
          -1.85e-05,
          9.1e-06,
          -2.72e-05
        ],
        [
          -1.85e-05,
          0.0002407,
          9e-07,
          2.33e-05
        ],
        [
          9.1e-06,
          9e-07,
          0.0002625,
          -3.33e-05
        ],
        [
          -2.72e-05,
          2.33e-05,
          -3.33e-05,
          0.0004087
        ]
      ],
      "dr_partner": [
        [
          null,
          null,
          null,
          null,
          null
        ],
        [
          null,
          0.0009096,
          -2.31e-05,
          -8.2e-06,
          1.2e-06
        ],
        [
          null,
          -2.31e-05,
          0.0001555,
          -2.35e-05,
          1.34e-05
        ],
        [
          null,
          -8.2e-06,
          -2.35e-05,
          9.76e-05,
          4.6e-06
        ],
        [
          null,
          1.2e-06,
          1.34e-05,
          4.6e-06,
          0.0007725
        ]
      ]
    },
    "joint_covariance_valid_by_axis": {
      "abs_dxy": true,
      "dr_third": true,
      "pt_raw": true,
      "abseta": true,
      "dr_partner": true
    },
    "n_common_valid_replicas_by_axis": {
      "abs_dxy": 78,
      "dr_third": 80,
      "pt_raw": 79,
      "abseta": 80,
      "dr_partner": 76
    },
    "covariance_subset_note": "Each bin's ratio_boot_err / f_*_boot_err uses that bin's own valid replicas (subset-invariant marginal SD), whereas bootstrap_covariance_by_axis[axis] uses common replicas across accepted bins of that 1D projection (and does NOT define a cross-axis covariance across overlapping 1D projections).",
    "momentum_and_multiplicity_audit": {
      "origin": "synthetic_local_validation_harness (NOT real collision data)",
      "data": {
        "signal_daughters_raw_gt_1p0": 4293.0,
        "frac_raw_gt1_but_trk_le1": 0.0025623,
        "frac_raw_le1_but_trk_gt1": 0.0004659,
        "frac_raw_gt1_but_refit_le1": 0.005707,
        "frac_raw_le1_but_refit_gt1": 0.0029117,
        "frac_raw_gt1_lost_or_nonmember": 0.1164687,
        "frac_passing_samejet_pf_with_puppi_pt_le1": 0.0341418,
        "frac_missing_third_track_among_raw_gt1": 0.0439087,
        "frac_third_track_gt_0p4_among_raw_gt1": 0.0,
        "pre_arbitration_probe_entries_raw_gt1": 5275.0,
        "distinct_physical_tracks_raw_gt1": 5243.0,
        "nominal_arbitrated_probe_entries_raw_gt1": 5210.0,
        "pre_arbitration_repeated_track_fraction": 0.0060664
      },
      "mc": {
        "signal_daughters_raw_gt_1p0": 320.7336523,
        "frac_raw_gt1_but_trk_le1": 0.0013497,
        "frac_raw_le1_but_trk_gt1": 0.0023442,
        "frac_raw_gt1_but_refit_le1": 0.0027705,
        "frac_raw_le1_but_refit_gt1": 0.003694,
        "frac_raw_gt1_lost_or_nonmember": 0.1073382,
        "frac_passing_samejet_pf_with_puppi_pt_le1": 0.0331052,
        "frac_missing_third_track_among_raw_gt1": 0.0445407,
        "frac_third_track_gt_0p4_among_raw_gt1": 0.0,
        "pre_arbitration_probe_entries_raw_gt1": 12670.0,
        "distinct_physical_tracks_raw_gt1": 12589.0,
        "nominal_arbitrated_probe_entries_raw_gt1": 12520.0,
        "pre_arbitration_repeated_track_fraction": 0.0063931
      }
    }
  },
  "mc_injection_suite": [
    {
      "test_name": "1_host_jet_retention_drop",
      "injected_stage": "Physical-track PF link thinning: drop 6.0%",
      "primary_observable": "f_b",
      "expected_target_ratio": 0.94,
      "realized_core_thinning_ratio": 0.9365505,
      "paired_target_ratio": 0.9421916,
      "paired_target_boot_err": 0.0059652,
      "paired_target_pull_sd": 0.3673913,
      "paired_realized_pull_sd": 0.9456602,
      "unpaired_b_ratio": 0.9376603,
      "unpaired_b_boot_err": 0.0094823,
      "unpaired_a_high_r": 1.1524643,
      "unpaired_a_high_r_boot_err": 0.1464795,
      "unpaired_close_pair": 0.8474875,
      "unpaired_close_pair_boot_err": 0.0794922,
      "unpaired_target_pull_sd": -0.2467423,
      "unpaired_unity_pull_sd": -6.5743351,
      "paired_recovery_ok": true,
      "unpaired_power_status": "two_sample_compatible_le2sd_and_excludes_unity_ge2sd",
      "interpretation_note": "paired_ok=True (0.9422+-0.0060 vs prior 0.940 [+0.37 SD], realized_core=0.9366 [+0.95 SD]); two_sample=two_sample_compatible_le2sd_and_excludes_unity_ge2sd (target_pull=-0.25 SD, unity_pull=-6.57 SD); post-reco thinning tests estimator algebra only."
    },
    {
      "test_name": "2_vertex_only_radial_drop",
      "injected_stage": "Post-reco candidate thinning: drop 14.0% at r_PV >= 1.0 cm",
      "primary_observable": "hir_over_ref",
      "expected_target_ratio": 0.86,
      "realized_core_thinning_ratio": 0.89375,
      "paired_target_ratio": 0.8956311,
      "paired_target_boot_err": 0.0121187,
      "paired_target_pull_sd": 2.9401864,
      "paired_realized_pull_sd": 0.1552245,
      "unpaired_b_ratio": 0.9966391,
      "unpaired_b_boot_err": 0.0107281,
      "unpaired_a_high_r": 1.0321829,
      "unpaired_a_high_r_boot_err": 0.1713479,
      "unpaired_close_pair": 0.8466587,
      "unpaired_close_pair_boot_err": 0.0673856,
      "unpaired_target_pull_sd": 1.0048731,
      "unpaired_unity_pull_sd": 0.187822,
      "paired_recovery_ok": true,
      "unpaired_power_status": "compatible_with_both_target_and_unity_underpowered",
      "interpretation_note": "paired_ok=True (0.8956+-0.0121 vs prior 0.860 [+2.94 SD], realized_core=0.8937 [+0.16 SD]); two_sample=compatible_with_both_target_and_unity_underpowered (target_pull=+1.00 SD, unity_pull=+0.19 SD); post-reco thinning tests estimator algebra only."
    },
    {
      "test_name": "3_correlated_close_pair_drop",
      "injected_stage": "Post-reco close-pair thinning: drop 15.0% at dR(pi+,pi-) < 0.15",
      "primary_observable": "close_over_iso",
      "expected_target_ratio": 0.85,
      "realized_core_thinning_ratio": 0.8308458,
      "paired_target_ratio": 0.8309477,
      "paired_target_boot_err": 0.0269656,
      "paired_target_pull_sd": -0.7065412,
      "paired_realized_pull_sd": 0.003779,
      "unpaired_b_ratio": 0.9937845,
      "unpaired_b_boot_err": 0.0112788,
      "unpaired_a_high_r": 1.1925893,
      "unpaired_a_high_r_boot_err": 0.1731569,
      "unpaired_close_pair": 0.7042178,
      "unpaired_close_pair_boot_err": 0.0778528,
      "unpaired_target_pull_sd": -1.8725362,
      "unpaired_unity_pull_sd": -3.7992487,
      "paired_recovery_ok": true,
      "unpaired_power_status": "two_sample_compatible_le2sd_and_excludes_unity_ge2sd",
      "interpretation_note": "paired_ok=True (0.8309+-0.0270 vs prior 0.850 [-0.71 SD], realized_core=0.8308 [+0.00 SD]); two_sample=two_sample_compatible_le2sd_and_excludes_unity_ge2sd (target_pull=-1.87 SD, unity_pull=-3.80 SD); post-reco thinning tests estimator algebra only."
    }
  ],
  "signal_coverage_and_leverage": {
    "status": "exact_preaggregated_verified_summary",
    "target_tracks_summary_json": "/Users/longwang/Documents/Antigravity/B fragmentation/configs/target_tracks_verified_summary.json",
    "target_tracks_source_sha256": "a47498d1fc8771d29000c4a194d3316ecdbc7627a27f1637c82f0d4651b25bc6",
    "denominator_charged_b_descendants": 42591,
    "measured_control_status": "partial_1d_pt_supported_1_to_10_gev_awaits_4d_mask",
    "measured_supported_pt_upper_gev": 10.0,
    "measured_supported_matched_tracks": 19610,
    "measured_supported_zb_share": 0.2527108,
    "measured_supported_xb_share": 0.2798495,
    "control_reco_third_track_missing_frac": 0.0439087,
    "selection_rows": [
      {
        "selection_label": "all_charged_B_descendants_truth_pt_gt_1",
        "track_count": 42591,
        "denominator_count": 42591,
        "track_share": 1.0,
        "zb_numerator_share": 1.0,
        "xb_numerator_share": 1.0,
        "observable_caveat": "Full signal denominator"
      },
      {
        "selection_label": "benchmark_target_only_pions_abs_eta_lt_2p4",
        "track_count": 28844,
        "denominator_count": 42591,
        "track_share": 0.6772323,
        "zb_numerator_share": 0.522945,
        "xb_numerator_share": 0.5472042,
        "observable_caveat": "Target reference only: species + |eta|<2.4 ceiling"
      },
      {
        "selection_label": "benchmark_target_only_pions_truth_pt_1_to_10",
        "track_count": 23078,
        "denominator_count": 42591,
        "track_share": 0.5418516,
        "zb_numerator_share": 0.2954879,
        "xb_numerator_share": 0.3302883,
        "observable_caveat": "Target reference only: truth 1 < pT < 10 GeV"
      },
      {
        "selection_label": "benchmark_target_only_pions_1_to_10_pf_matched_abs_dxy_lt_1cm",
        "track_count": 19610,
        "denominator_count": 42591,
        "track_share": 0.4604259,
        "zb_numerator_share": 0.2527108,
        "xb_numerator_share": 0.2798495,
        "observable_caveat": "Target reference only (fixed 1-10 GeV benchmark, independent of whether control sample succeeded)"
      },
      {
        "selection_label": "benchmark_target_only_pions_1_to_10_missing_measured_dxy",
        "track_count": 3467,
        "denominator_count": 42591,
        "track_share": 0.0814022,
        "zb_numerator_share": 0.0427754,
        "xb_numerator_share": 0.0504367,
        "observable_caveat": "Target reference only: missing IP in 1-10 GeV"
      },
      {
        "selection_label": "benchmark_target_only_pions_truth_pt_ge_10",
        "track_count": 5766,
        "denominator_count": 42591,
        "track_share": 0.1353807,
        "zb_numerator_share": 0.2274572,
        "xb_numerator_share": 0.2169158,
        "observable_caveat": "Target reference only: truth pT >= 10 GeV"
      },
      {
        "selection_label": "measured_control_supported_1d_pt_slice",
        "track_count": 19610,
        "denominator_count": 42591,
        "track_share": 0.4604259,
        "zb_numerator_share": 0.2527108,
        "xb_numerator_share": 0.2798495,
        "observable_caveat": "Candidate 1D-supported target domain up to 10 GeV (uses truth pT & unexcluded-partner nearest_pf_dr; requires jointly populated 4D real-control cells before claiming 4D coverage)"
      },
      {
        "selection_label": "non_pion_or_eta_ge_2p4_descendants",
        "track_count": 13747,
        "denominator_count": 42591,
        "track_share": 0.3227677,
        "zb_numerator_share": 0.477055,
        "xb_numerator_share": 0.4527958,
        "observable_caveat": "Intrinsically uncovered by K0s -> pi+pi-"
      },
      {
        "selection_label": "signal_tracks_in_2024_bpix_or_fpix_windows",
        "track_count": 932,
        "denominator_count": 42591,
        "track_share": 0.0218826,
        "zb_numerator_share": 0.0212857,
        "xb_numerator_share": 0.0209872,
        "observable_caveat": "2024 CMS-DP-2025-026 affected pixel footprint"
      },
      {
        "selection_label": "signal_tracks_missing_nearest_pf_dr",
        "track_count": 6786,
        "denominator_count": 42591,
        "track_share": 0.1593294,
        "zb_numerator_share": 0.1543863,
        "xb_numerator_share": 0.1597309,
        "observable_caveat": "Missing reconstructed PF neighbour in signal table"
      }
    ],
    "nuisance_note": "Retain trackingEff and trackingClosePair at their full MR !44 sizes. Measurement B tests only native host-jet PF membership among loose reconstructed K0s daughters; MR !44 friends modify JetPFCands_trackingKeep and flip BPNet03 on 994 retained links."
  },
  "disk_and_storage_metrics": {
    "observed_per_shard_pre_merge": [
      {
        "shard_label": "muon0",
        "file_size_bytes": 2277788,
        "n_visited_source_events": 168392.0,
        "n_visited_lumis": 449,
        "certified_input_lumis": null,
        "certified_selected_z_lumis": null,
        "n_selected_z_events": 12028,
        "n_v0_candidates": 4070,
        "n_loose_probes_pt_gt_1gev": 3952,
        "engineering_ok": true
      },
      {
        "shard_label": "muon1",
        "file_size_bytes": 1513335,
        "n_visited_source_events": 112014.0,
        "n_visited_lumis": 449,
        "certified_input_lumis": null,
        "certified_selected_z_lumis": null,
        "n_selected_z_events": 8001,
        "n_v0_candidates": 2689,
        "n_loose_probes_pt_gt_1gev": 2605,
        "engineering_ok": true
      },
      {
        "shard_label": "dy_mc",
        "file_size_bytes": 7194406,
        "n_visited_source_events": 532000.0,
        "n_visited_lumis": 449,
        "certified_input_lumis": null,
        "certified_selected_z_lumis": null,
        "n_selected_z_events": 38000,
        "n_v0_candidates": 13180,
        "n_loose_probes_pt_gt_1gev": 12520,
        "engineering_ok": true
      }
    ],
    "observed_post_dedup_totals": {
      "data_root_bytes": 3006876,
      "mc_root_bytes": 7194406,
      "total_root_bytes": 10201282,
      "total_visited_source_events_summed_shards": 812406.0,
      "total_unique_selected_z_events": 54000,
      "total_v0_candidates": 18547,
      "mean_candidates_per_selected_z": 0.3435,
      "gross_bytes_per_visited_source_event": 12.5569,
      "gross_bytes_per_selected_z_event": 188.91,
      "pipeline_wall_time_seconds": 59.64
    }
  }
}
```

