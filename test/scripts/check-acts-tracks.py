#!/usr/bin/env python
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

# Check the output of the multi-pass ACTS CKF tracking (Tracking/ActsTracking.py):
# every track has an AtIP state and enough hits, no hit is on two tracks (the
# ambiguity resolution allows no shared hits). The tracks kept by each pass are
# printed for information.
# Follows test/scripts/multipass_check_tracks.py in k4ActsTracking
import argparse

import edm4hep
from podio.reading import get_reader

parser = argparse.ArgumentParser(description="Check the multi-pass ACTS CKF tracking output")
parser.add_argument("file", help="Reconstruction output file")
parser.add_argument("--tracks", default="SiTracks", help="Track collection")
parser.add_argument("--minHits", type=int, default=4, help="Minimum hits per track")
# The ctest sample (3 events) gives about 130 tracks
parser.add_argument("--minTracks", type=int, default=100, help="Minimum number of tracks in the file")
args = parser.parse_args()

PASSES = ["LowPt", "Displaced", "Outer", "OT"]  # the passes after the first one

n_tracks = 0
n_pass_tracks = {p: 0 for p in PASSES}
for i, frame in enumerate(get_reader(args.file).get("events")):
    seen = set()
    for j, track in enumerate(frame.get(args.tracks)):
        n_tracks += 1
        tag = f"event {i}, track {j}"
        hits = [(h.getObjectID().collectionID, h.getObjectID().index) for h in track.getTrackerHits()]
        assert len(hits) >= args.minHits, f"{tag}: {len(hits)} hits"
        assert track.getTrackState(edm4hep.TrackState.AtIP).has_value(), f"{tag}: no AtIP state"
        shared = seen.intersection(hits)
        assert not shared, f"{tag}: {len(shared)} hits also on another track"
        seen.update(hits)
    for p in PASSES:
        n_pass_tracks[p] += len(frame.get(f"SiTracksCKF{p}Kept"))

print(f"{n_tracks} tracks, kept per pass after the first: {n_pass_tracks}")
assert n_tracks >= args.minTracks, f"Sharp drop in tracks (less than {args.minTracks})"
