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
