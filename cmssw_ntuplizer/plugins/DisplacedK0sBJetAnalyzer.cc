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
  const double minV0LxySigNtuple_;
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
      minV0LxySigNtuple_(iConfig.getParameter<double>("minV0LxySigNtuple")),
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
      if (minV0LxySigNtuple_ > 0.0 && (r2d_err <= 0.0 || (r2d_pv / r2d_err) < minV0LxySigNtuple_)) continue;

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
  desc.add<double>("minV0LxySigNtuple", 0.0);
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
