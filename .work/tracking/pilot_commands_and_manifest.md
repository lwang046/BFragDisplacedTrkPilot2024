# Reproducible Pilot Commands & Stage-0/Per-File Verification Manifest (v8 — Post-`lxplus930` Smoke Test)

## 1. Local Verification, C++17 Helper Tests, Committed Toy Benchmarks & Synthetic Validation (Executed Locally)
```bash
set -euo pipefail

# 1a. C++17 FastCircleFilter independent 4th-order Runge-Kutta Lorentz test (-Wall -Wextra -Werror)
clang++ -std=c++17 -O2 -Wall -Wextra -Werror tests/test_fast_circle_filter.cpp -o /tmp/test_fast_circle_filter
/tmp/test_fast_circle_filter

# 1b. C++20 AnalyzerHelpers test: compiles verbatim CMSSW_15_0_6 pat::Jet::getPairDiscri() signature
#     (`const std::vector<std::pair<std::string, float>>&`) and float32 covariance regularization/rejection
clang++ -std=c++20 -O2 -Wall -Wextra -Werror $(root-config --cflags --libs) -lMathMore \
  tests/test_jet_and_cov_helpers.cpp -o /tmp/test_jet_and_cov_helpers
/tmp/test_jet_and_cov_helpers

# 2. Python v8 regression suite (12/12 tests: 99-branch parity, Stage-0 mock fixtures, per-shard Golden JSON &
#    monotonicity gates, clustered sumw2, sparse-bin truncation-bias audit, sub-5 full-window bound, B4 fixture,
#    non-sculpting Lxy/partner-dxy cuts, [1.00, 2.90) cm ref bin, CRAB RECO/PAT sync, and memo file:line checks)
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
# Verified on lxplus930.cern.ch (2026-12-02):
#   - Run2024D-2024CDEReprocessing-v1 data stores MET TriggerResults under process RECO (not PAT).
#   - RunIII2024Summer24MiniAODv6 MC stores MET TriggerResults under process PAT.
#   - 2024D pileup JSON resides under /cvmfs/cms-griddata.cern.ch/cat/metadata/LUM/... (key Collisions24_D_goldenJSON).
export GOLDEN=/eos/user/c/cmsdqm/www/CAF/certification/Collisions24/Cert_Collisions2024_378981_386951_Golden.json
export PU_JSON=/cvmfs/cms-griddata.cern.ch/cat/metadata/LUM/Run3-24CDEReprocessingFGHIPrompt-Summer24-NanoAODv15/latest/puWeights_D.json.gz
test -f "$GOLDEN"
test -f "$PU_JSON"

dasgoclient -query="dataset=/Muon0/Run2024D-*2024CDEReprocessing*/MINIAOD"
dasgoclient -query="dataset=/Muon1/Run2024D-*2024CDEReprocessing*/MINIAOD"
dasgoclient -query="dataset=/DYto2*-2Jets*MLL-50*amcatnloFXFX*/RunIII2024Summer24MiniAODv6-150X_mcRun3_2024_realistic_v2-*/MINIAODSIM"

export MUON0_URI="root://xrootd-cms.infn.it//store/data/Run2024D/Muon0/MINIAOD/2024CDEReprocessing-v1/2820000/e4e4a7fc-12fb-4619-adb9-9b14c459f8d9.root"
export MUON1_URI="root://xrootd-cms.infn.it//store/data/Run2024D/Muon1/MINIAOD/2024CDEReprocessing-v1/2560000/64ee77a3-443b-44c7-9324-a0a36f52f974.root"
export DY_MC_URI="root://xrootd-cms.infn.it//store/mc/RunIII2024Summer24MiniAODv6/DYto2Mu-2Jets_Bin-MLL-50_TuneCP5_13p6TeV_amcatnloFXFX-pythia8/MINIAODSIM/150X_mcRun3_2024_realistic_v2-v6/90001/1e7e454d-508f-4310-92a9-146dffb86e5a.root"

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
  --met-process RECO \
  --met-process-mc PAT \
  --duplicate-btag-policy reject \
  --out-json "$PILOT_EOS_OUT/stage0_preflight_report.json"

# Step B: Stream <= 10,000 source events per file (up to 30,000 total across the 3 shards) into $PILOT_EOS_OUT
/usr/bin/time -v cmsRun Analysis/DisplacedTrkEff2024/python/run2024_ntuplizer_cfg.py \
  isMC=False maxEvents=10000 metProcess=RECO lumiJson="$GOLDEN" \
  inputFiles="$MUON0_URI" \
  outFile="$PILOT_EOS_OUT/pilot_run2024d_muon0_10k.root"

/usr/bin/time -v cmsRun Analysis/DisplacedTrkEff2024/python/run2024_ntuplizer_cfg.py \
  isMC=False maxEvents=10000 metProcess=RECO lumiJson="$GOLDEN" \
  inputFiles="$MUON1_URI" \
  outFile="$PILOT_EOS_OUT/pilot_run2024d_muon1_10k.root"

/usr/bin/time -v cmsRun Analysis/DisplacedTrkEff2024/python/run2024_ntuplizer_cfg.py \
  isMC=True maxEvents=10000 metProcess=PAT \
  inputFiles="$DY_MC_URI" \
  outFile="$PILOT_EOS_OUT/pilot_summer24_dy_10k.root"

# Step C: Run real-pilot analysis consuming BOTH the Stage-0 report AND all 3 distinct ROOT shards!
#         v8 applies Lxy/sigma >= 5.0 + daughter/partner |dxy|/sigma >= 2.0 (>90% Ks peak purity without probe |dxy|
#         sculpting), shifts Measurement A's reference bin to [1.00, 2.90) cm, and masks <25-signal migration noise.
python3 "$PILOT_REPO/scripts/run_2024_pipeline.py" \
  --mode real-pilot \
  --stage0-report "$PILOT_EOS_OUT/stage0_preflight_report.json" \
  --muon0-root "$PILOT_EOS_OUT/pilot_run2024d_muon0_10k.root" \
  --muon1-root "$PILOT_EOS_OUT/pilot_run2024d_muon1_10k.root" \
  --dy-mc-root "$PILOT_EOS_OUT/pilot_summer24_dy_10k.root" \
  --golden-json "$GOLDEN" \
  --pu-json "$PU_JSON" \
  --pu-key Collisions24_D_goldenJSON \
  --out-dir "$PILOT_REPO/outputs/tracking/real_pilot_smoke/real_pilot_outputs" \
  --work-dir "$PILOT_EOS_OUT/pipeline_work" \
  --n-bootstrap 100

## 3. Production CRAB3 Submission & Monitoring (`T2_CH_CERN`, `/store/user/lowang/DisplacedTrkPilot_Run2024D_v8`)
# Verified on lxplus9120 / lxplus995 (2026-12-03):
#   - crab checkwrite --site=T2_CH_CERN -> Success: Able to write in /store/user/lowang on site T2_CH_CERN
#   - 1,000-event real DY MC cmsRun benchmark: 147.01s CPU (unfiltered) -> 42.52s CPU (FastCirclePreFilter=True + minV0LxySigNtuple=2.0, 3.46x faster)
#   - Submitted tasks (persistent AFS workArea: /afs/cern.ch/user/l/lowang/private/crab_displaced_trk_v8/crab_tasks):
#       1. 261203_054434:lowang_crab_DispTrkPilot24_Run2024D_Muon0 (300 lumis, 20 lumis/job = 15 jobs)
#       2. 261203_054439:lowang_crab_DispTrkPilot24_Run2024D_Muon1 (300 lumis, 20 lumis/job = 15 jobs)
#       3. 261203_054446:lowang_crab_DispTrkPilot24_Summer24_DY_Incl (25 files, 1 file/job = 25 jobs)
export X509_USER_PROXY=/afs/cern.ch/user/l/lowang/private/proxy/x509up
source /cvmfs/cms.cern.ch/cmsset_default.sh
if [ ! -d /afs/cern.ch/user/l/lowang/private/crab_displaced_trk_v8/CMSSW_15_0_6 ]; then
  (cd /afs/cern.ch/user/l/lowang/private/crab_displaced_trk_v8 && SCRAM_ARCH=el9_amd64_gcc12 cmsrel CMSSW_15_0_6)
fi
cd /afs/cern.ch/user/l/lowang/private/crab_displaced_trk_v8/CMSSW_15_0_6/src
cmsenv
source /cvmfs/cms.cern.ch/common/crab-setup.sh
for d in /afs/cern.ch/user/l/lowang/private/crab_displaced_trk_v8/crab_tasks/crab_DispTrkPilot24_*; do
  crab status -d "$d"
done

# 4. Merge verified CRAB shards via hadd + atomic xrdcp into /eos/user/l/lowang/displaced_trk_pilot_v8_crab/
#    (Completed 2026-12-03: 15/15 Muon0 = 159 MB [36,720 Zs], 16/16 Muon1 = 132 MB [34,625 Zs], 25/25 DY MC = 1.42 GB [301,346 Zs])
export EOS_CRAB=/eos/user/l/lowang/displaced_trk_pilot_v8_crab
PYTHONPATH="$PILOT_REPO" python3 "$PILOT_REPO/scripts/run_2024_pipeline.py" \
  --mode real-pilot \
  --stage0-report "/eos/user/l/lowang/displaced_trk_pilot_v7_smoke/stage0_preflight_report.json" \
  --muon0-root "$EOS_CRAB/crab_run2024d_muon0_merged.root" \
  --muon1-root "$EOS_CRAB/crab_run2024d_muon1_merged.root" \
  --dy-mc-root "$EOS_CRAB/crab_summer24_dy_merged.root" \
  --golden-json "$GOLDEN" \
  --pu-json "$PU_JSON" \
  --pu-key Collisions24_D_goldenJSON \
  --out-dir "$EOS_CRAB/real_pilot_outputs" \
  --work-dir "$EOS_CRAB/pipeline_work" \
  --n-bootstrap 120
```
