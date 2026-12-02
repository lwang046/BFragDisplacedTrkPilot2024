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
