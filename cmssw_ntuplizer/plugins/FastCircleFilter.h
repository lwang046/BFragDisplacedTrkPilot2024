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
