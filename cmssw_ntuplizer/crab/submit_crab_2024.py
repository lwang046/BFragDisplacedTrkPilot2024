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
