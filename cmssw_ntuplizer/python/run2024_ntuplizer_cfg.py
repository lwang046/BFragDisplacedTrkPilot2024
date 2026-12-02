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
options.register("enableFastCirclePreFilter", False, VarParsing.multiplicity.singleton, VarParsing.varType.bool, "Apply FastCircle pre-cut (False in single-file audit, True in CRAB production)")
options.register("minV0LxySigNtuple", 0.0, VarParsing.multiplicity.singleton, VarParsing.varType.float, "Optional ntuple-level V0 Lxy/sigma pre-cut (0.0 in audit, 2.0 in CRAB production)")
options.register("metProcess", "", VarParsing.multiplicity.singleton, VarParsing.varType.string, "TriggerResults process for MET filters (auto-defaults to RECO for 2024 data, PAT for Summer24 MC)")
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
explicit_empty_met = any(
    raw_arg.startswith("metProcess=") and not raw_arg.split("=", 1)[1].strip()
    for raw_arg in sys.argv[1:]
)
if explicit_empty_met:
    raise ValueError("metProcess must be a non-empty process name (e.g. RECO for 2024 data or PAT for Summer24 MC).")
resolved_met_process = str(options.metProcess).strip() or ("PAT" if options.isMC else "RECO")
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
    minV0LxySigNtuple=cms.double(options.minV0LxySigNtuple),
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
    metFilterResults=cms.InputTag("TriggerResults", "", resolved_met_process),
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
