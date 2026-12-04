#
# Copyright (c) 2014-2024 Key4hep-Project.
#
# This file is part of Key4hep.
# See https://key4hep.github.io/key4hep-doc/ for further info.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
#
# Multi-pass ACTS CKF track finding and fitting from k4ActsTracking. Needs the
# ActsGeoSvc which is set up in CLDReconstruction.py when --tracking=acts is used.
#
# The passes and their settings are the ones tuned on CLD_o2_v08 (muon guns,
# Z -> bb at 91 GeV) by J. Beirer in k4ActsTracking (key4hep/k4ActsTracking#157,
# test/options/CLD_CKFTracking.py). The chain follows make_multipass_tracking in
# test/options/_ckf_helpers.py there, which is not installed, hence it is
# spelled out here:
#   - every pass runs CKFTrackingAlg -> GreedyAmbiguityResolutionAlg
#   - every pass after the first only sees the hits that are not used by the
#     tracks kept by the previous passes (UnusedHitsAlg) and drops tracks that
#     are pieces of already kept ones (SplitTrackRemovalAlg)
#   - the kept tracks of all passes are merged and resolved once more into SiTracks
from Gaudi.Configuration import WARNING
from Configurables import (
    CollectionMerger,
    CKFTrackingAlg,
    GreedyAmbiguityResolutionAlg,
    SplitTrackRemovalAlg,
    UnusedHitsAlg,
)

# The CKF takes a single hit collection, so merge all tracker hits (and their
# relations, which are a required input) first
MergeTrackerHits = CollectionMerger(
    "MergeTrackerHits",
    InputCollections=["VXDTrackerHits", "VXDEndcapTrackerHits", "ITrackerHits", "OTrackerHits", "ITrackerEndcapHits", "OTrackerEndcapHits"],
    OutputCollection="AllTrackerHits",
    OutputLevel=WARNING,
)

MergeTrackerHitRelations = CollectionMerger(
    "MergeTrackerHitRelations",
    InputCollections=["VXDTrackerHitRelations", "VXDEndcapTrackerHitRelations", "InnerTrackerBarrelHitsRelations", "InnerTrackerEndcapHitsRelations", "OuterTrackerBarrelHitsRelations", "OuterTrackerEndcapHitsRelations"],
    OutputCollection="AllTrackerHitRelations",
    OutputLevel=WARNING,
)

# CKF settings shared by all passes (lengths in mm, pT in MeV)
ckf_common_args = {
    "RunCKF": True,
    "CKF_Chi2CutOff": 30,
    "CKF_NumMeasurementsCutOff": 1,
    "SeedFinding_RMax": 150,
    "SeedFinding_MinPt": 50,
    "SeedFinding_ImpactMax": 10,
    "SeedFinding_CollisionRegion": 6,
    "SeedFinding_SigmaScattering": 50,
    "SeedFinding_RadLengthPerSeed": 0.1,
    "TrackSelector_MinMeasurements": 4,
    # Pandora needs the AtCalorimeter track state
    "ExtrapolateToCalo": True,
}

# Track ambiguity resolution after every pass and for the merged tracks
ambiguity_args = {
    "MaximumSharedHits": 0,
    "NMeasurementsMin": 4,
}

# Max chi2 for a track to be considered a piece of an already kept track
SPLIT_TRACK_MAX_CHI2 = 50

# The passes in the order in which they run: name, seeding layers and the
# overrides of ckf_common_args. Seeding layers: system 1|2 vertex
# barrel|endcap, 3|4 inner tracker barrel|endcap, 5|6 outer tracker barrel|endcap
ckf_passes = [
    # prompt tracks
    ("Main", ["system:1|2", "system:3|4,layer:0"], {}),
    # soft prompt tracks; the seeding grid needs pT / (0.3 B) >= RMax / 2
    ("LowPt", ["system:1|2"], {
        "SeedFinding_RMax": 70,
        "SeedFinding_DeltaRMax": 50,
        "SeedFinding_MinPt": 25,
        "SeedFinding_ImpactMax": 30,
        "SeedFinding_CollisionRegion": 30,
    }),
    # tracks from decays inside the vertex detector
    ("Displaced", ["system:1|2", "system:3|4,layer:0"], {
        "SeedFinding_MinPt": 100,
        "SeedFinding_ImpactMax": 100,
        "SeedFinding_CollisionRegion": 200,
    }),
    # tracks starting outside the vertex detector
    ("Outer", ["system:3|4", "system:5,layer:0"], {
        "SeedFinding_RMax": 1050,
        "SeedFinding_ZMax": 2300,
        "SeedFinding_DeltaRMax": 400,
        "SeedFinding_MinPt": 400,
        "SeedFinding_ImpactMax": 300,
        "SeedFinding_CollisionRegion": 1000,
    }),
    # tracks starting in the outer tracker
    ("OT", ["system:5|6"], {
        "SeedFinding_RMax": 2200,
        "SeedFinding_ZMax": 2300,
        "SeedFinding_DeltaRMax": 700,
        "SeedFinding_MinPt": 700,
        "SeedFinding_ImpactMax": 1000,
        "SeedFinding_CollisionRegion": 2000,
    }),
]

ActsTrackingSequence = [
    MergeTrackerHits,
    MergeTrackerHitRelations,
]

kept_tracks = []  # the tracks kept by each pass
hits = MergeTrackerHits.OutputCollection
for name, seeding_cellids, pass_args in ckf_passes:
    if kept_tracks:
        # The hits left by the previous pass, without those of its kept tracks
        ActsTrackingSequence.append(UnusedHitsAlg(
            f"UnusedHits{name}",
            InputTrackerHitCollection=hits,
            InputTrackCollections=[kept_tracks[-1]],
            OutputTrackerHitCollection=f"UnusedTrackerHits{name}",
            OutputLevel=WARNING,
        ))
        hits = f"UnusedTrackerHits{name}"

    ActsTrackingSequence.append(CKFTrackingAlg(
        f"CKFTracking{name}",
        **{**ckf_common_args, **pass_args},
        SeedingSensorsCellIDs=seeding_cellids,
        InputTrackerHitCollection=hits,
        InputTrackerHitRelationCollection=MergeTrackerHitRelations.OutputCollection,
        OutputSeedCollection=f"SiTrackSeedsCKF{name}",
        OutputTrackCollection=f"SiTracksCKF{name}",
        OutputLevel=WARNING,
    ))
    ActsTrackingSequence.append(GreedyAmbiguityResolutionAlg(
        f"AmbiguityResolution{name}",
        **ambiguity_args,
        InputTrackCollectionName=[f"SiTracksCKF{name}"],
        OutputTrackCollectionName=[f"SiTracksCKF{name}Resolved"],
        OutputLevel=WARNING,
    ))

    if not kept_tracks:
        kept_tracks.append(f"SiTracksCKF{name}Resolved")
        continue
    ActsTrackingSequence.append(SplitTrackRemovalAlg(
        f"SplitTrackRemoval{name}",
        InputTrackCollection=f"SiTracksCKF{name}Resolved",
        KeptTrackCollections=list(kept_tracks),
        OutputTrackCollection=f"SiTracksCKF{name}Kept",
        MaxChi2=SPLIT_TRACK_MAX_CHI2,
        OutputLevel=WARNING,
    ))
    kept_tracks.append(f"SiTracksCKF{name}Kept")

ActsTrackingSequence.append(CollectionMerger(
    "MergeCKFTracks",
    InputCollections=list(kept_tracks),
    OutputCollection="SiTracksCKFAll",
    OutputLevel=WARNING,
))
ActsTrackingSequence.append(GreedyAmbiguityResolutionAlg(
    "AmbiguityResolution",
    **ambiguity_args,
    InputTrackCollectionName=["SiTracksCKFAll"],
    OutputTrackCollectionName=["SiTracks"],
    OutputLevel=WARNING,
))
