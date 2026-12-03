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
    "Run2024D_Muon0": ("/Muon0/Run2024D-2024CDEReprocessing-v1/MINIAOD", False),
    "Run2024D_Muon1": ("/Muon1/Run2024D-2024CDEReprocessing-v1/MINIAOD", False),
    "Summer24_DY_Incl": (
        "/DYto2Mu-2Jets_Bin-MLL-50_TuneCP5_13p6TeV_amcatnloFXFX-pythia8/RunIII2024Summer24MiniAODv6-150X_mcRun3_2024_realistic_v2-v6/MINIAODSIM",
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
    enable_fast_circle: bool = True,
    min_lxy_sig_ntuple: float = 2.0,
    max_events_per_job: int = 10000,
    units_per_job_override: int = 0,
) -> str:
    if max_units_pilot <= 0:
        raise ValueError(f"Bounded pilot requires max_units_pilot > 0, got {max_units_pilot}.")
    splitting = "FileBased" if is_mc else "LumiBased"
    units_per_job = units_per_job_override if units_per_job_override > 0 else (1 if is_mc else 20)
    lumi_line = "" if is_mc else f'config.Data.lumiMask = "{golden_json}"'
    unbounded_flag = "True" if max_events_per_job <= 0 else "False"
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
    "maxEvents={max_events_per_job}",
    "allowUnboundedEvents={unbounded_flag}",
    "metProcess={met_process}",
    "enableFastCirclePreFilter={str(enable_fast_circle)}",
    "minV0LxySigNtuple={min_lxy_sig_ntuple:.2f}",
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
    parser = argparse.ArgumentParser(description="Generate Run2024D + Summer24 DYto2Mu CRAB3 templates (v8)")
    parser.add_argument("--storage-site", default=os.environ.get("CRAB_STORAGE_SITE", ""), help="Verified writable T2/T3 storage site")
    parser.add_argument("--muon0-dataset", default=CANDIDATE_PILOT_DATASETS["Run2024D_Muon0"][0])
    parser.add_argument("--muon1-dataset", default=CANDIDATE_PILOT_DATASETS["Run2024D_Muon1"][0])
    parser.add_argument("--dy-dataset", default=CANDIDATE_PILOT_DATASETS["Summer24_DY_Incl"][0])
    parser.add_argument("--out-lfn", default="/store/user/CHANGE_USER/DisplacedTrkPilot_Run2024D")
    parser.add_argument("--golden-json", default="/eos/user/c/cmsdqm/www/CAF/certification/Collisions24/Cert_Collisions2024_378981_386951_Golden.json")
    parser.add_argument("--met-process-data", default="RECO", help="Verified MET-filter TriggerResults process for 2024 data (RECO)")
    parser.add_argument("--met-process-mc", default="PAT", help="Verified MET-filter TriggerResults process for Summer24 MC (PAT)")
    parser.add_argument("--met-process", default="", help="Optional single override applied to both data and MC if set")
    parser.add_argument("--disable-fast-circle", action="store_true", help="Disable smoke-verified FastCirclePreFilter in CRAB jobs")
    parser.add_argument("--min-lxy-sig-ntuple", type=float, default=2.0, help="Mild ntuple-level V0 Lxy/sigma pre-cut for CRAB jobs")
    parser.add_argument("--max-events-per-job", type=int, default=10000, help="Per-job maxEvents (10000 pilot default; pass -1 for full lumis/files)")
    parser.add_argument("--total-units", type=int, default=5, help="Positive CRAB units cap (> 0; fallback for both data and MC)")
    parser.add_argument("--total-units-data", type=int, default=0, help="Optional separate LumiBased totalUnits cap for Muon0/Muon1 data")
    parser.add_argument("--total-units-mc", type=int, default=0, help="Optional separate FileBased totalUnits cap for Summer24 DY MC")
    parser.add_argument("--data-units-per-job", type=int, default=20, help="Lumisections per CRAB job for data (default 20)")
    parser.add_argument("--mc-units-per-job", type=int, default=1, help="Files per CRAB job for MC (default 1)")
    parser.add_argument("--submit", action="store_true", help="Submit generated configs (requires verified datasets, site, out-lfn, and user approval)")
    args = parser.parse_args()

    units_data = args.total_units_data if args.total_units_data > 0 else args.total_units
    units_mc = args.total_units_mc if args.total_units_mc > 0 else args.total_units
    if units_data <= 0 or units_mc <= 0:
        raise ValueError(f"CRAB total units must be strictly positive (data={units_data}, mc={units_mc}).")
    met_data = str(args.met_process).strip() or str(args.met_process_data).strip()
    met_mc = str(args.met_process).strip() or str(args.met_process_mc).strip()
    if not met_data or not met_mc:
        raise ValueError("MET TriggerResults process names must be non-empty for both data and MC.")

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
    cmssw_base = os.environ.get("CMSSW_BASE", "").strip()
    cmssw_pset = Path(cmssw_base) / "src/Analysis/DisplacedTrkEff2024/python/run2024_ntuplizer_cfg.py" if cmssw_base else None
    pset_path = str(cmssw_pset) if (cmssw_pset and cmssw_pset.exists()) else str(repo_root / "cmssw_ntuplizer/python/run2024_ntuplizer_cfg.py")
    out_dir = repo_root / ".work/tracking/crab_pilot_configs"
    out_dir.mkdir(parents=True, exist_ok=True)

    for tag, (ds, is_mc) in datasets.items():
        cfg_file = out_dir / f"crab_pilot_{tag}.py"
        proc_met = met_mc if is_mc else met_data
        t_units = units_mc if is_mc else units_data
        u_per_job = args.mc_units_per_job if is_mc else args.data_units_per_job
        cfg_file.write_text(
            render_crab_cfg(
                f"DispTrkPilot24_{tag}", ds, is_mc, site, args.out_lfn,
                args.golden_json, pset_path, t_units, proc_met,
                enable_fast_circle=(not args.disable_fast_circle),
                min_lxy_sig_ntuple=args.min_lxy_sig_ntuple,
                max_events_per_job=args.max_events_per_job,
                units_per_job_override=u_per_job,
            ),
            encoding="utf-8",
        )
        print(f"Wrote bounded pilot CRAB template: {cfg_file}")
        if args.submit:
            subprocess.run(["crab", "submit", "-c", str(cfg_file)], check=True)


if __name__ == "__main__":
    main()
