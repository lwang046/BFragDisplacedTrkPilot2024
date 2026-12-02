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
