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
