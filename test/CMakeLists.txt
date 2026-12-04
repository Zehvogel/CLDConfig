#[[
Copyright (c) 2014-2024 Key4hep-Project.

This file is part of Key4hep.
See https://key4hep.github.io/key4hep-doc/ for further info.

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.
]]
set(DETECTOR $ENV{K4GEO}/FCCee/CLD/compact/CLD_o2_v07/CLD_o2_v07.xml)
# k4ActsTracking only provides an ACTS material map for this version
set(DETECTOR_ACTS $ENV{K4GEO}/FCCee/CLD/compact/CLD_o2_v08/CLD_o2_v08.xml)
set(CLDConfig_DIR ${CMAKE_CURRENT_LIST_DIR}/../CLDConfig)

add_test(NAME ddsim_lcio
         WORKING_DIRECTORY ${CLDConfig_DIR}
         COMMAND ddsim -S cld_steer.py -N 3 --inputFile ../test/yyxyev_000.stdhep --outputFile test.slcio --compactFile ${DETECTOR}
)

add_test(NAME ddsim_cld_arc
         WORKING_DIRECTORY ${CLDConfig_DIR}
         COMMAND ddsim -S cld_arc_steer.py -N 10 -G --gun.direction "1 0 0"
)

# FIXME: need to call k4run from CLDConfig dir where the pandora config lives
add_test(NAME lcio_input
         WORKING_DIRECTORY ${CLDConfig_DIR}
         COMMAND k4run --inputFiles=test.slcio --outputBasename=rec_test_lcio CLDReconstruction.py --compactFile=${DETECTOR}
)
set_property(TEST lcio_input APPEND PROPERTY DEPENDS ddsim_lcio)

add_test(NAME ddsim_edm4hep
         WORKING_DIRECTORY ${CLDConfig_DIR}
         COMMAND ddsim -S cld_steer.py -N 3 --inputFile ../test/yyxyev_000.stdhep --outputFile test.edm4hep.root --compactFile ${DETECTOR}
)

add_test(NAME edm4hep_input
         WORKING_DIRECTORY ${CLDConfig_DIR}
         COMMAND k4run --inputFiles=test.edm4hep.root --outputBasename=rec_test_edm4hep CLDReconstruction.py --compactFile=${DETECTOR}
)
set_property(TEST edm4hep_input APPEND PROPERTY DEPENDS ddsim_edm4hep)

add_test(NAME trkOnly
         WORKING_DIRECTORY ${CLDConfig_DIR}
         COMMAND k4run --trackingOnly --inputFiles=test.edm4hep.root --outputBasename=trkOnly_test_edm4hep CLDReconstruction.py --compactFile=${DETECTOR}
)
set_property(TEST trkOnly APPEND PROPERTY DEPENDS ddsim_edm4hep)

add_test(NAME LCFIJet
         WORKING_DIRECTORY ${CLDConfig_DIR}
         COMMAND k4run --enableLCFIJet --inputFiles=test.edm4hep.root --outputBasename=trkOnly_test_edm4hep CLDReconstruction.py --compactFile=${DETECTOR}
)
set_property(TEST LCFIJet APPEND PROPERTY DEPENDS ddsim_edm4hep)

add_test(NAME tracking_truth
         WORKING_DIRECTORY ${CLDConfig_DIR}
         COMMAND k4run --trackingOnly --tracking=truth --inputFiles=test.edm4hep.root --outputBasename=trkOnly_truth_test_edm4hep CLDReconstruction.py --compactFile=${DETECTOR}
)
set_property(TEST tracking_truth APPEND PROPERTY DEPENDS ddsim_edm4hep)

add_test(NAME tracking_conformal
         WORKING_DIRECTORY ${CLDConfig_DIR}
         COMMAND k4run --trackingOnly --tracking=conformal --inputFiles=test.edm4hep.root --outputBasename=trkOnly_conformal_test_edm4hep CLDReconstruction.py --compactFile=${DETECTOR}
)
set_property(TEST tracking_conformal APPEND PROPERTY DEPENDS ddsim_edm4hep)

add_test(NAME tracking_acts
         WORKING_DIRECTORY ${CLDConfig_DIR}
         COMMAND k4run --trackingOnly --tracking=acts --actsMaterialMap=none --inputFiles=test.edm4hep.root --outputBasename=trkOnly_acts_test_edm4hep CLDReconstruction.py --compactFile=${DETECTOR}
)
set_property(TEST tracking_acts APPEND PROPERTY DEPENDS ddsim_edm4hep)

add_test(NAME tracking_acts_no_material_map
         WORKING_DIRECTORY ${CLDConfig_DIR}
         COMMAND k4run --trackingOnly --tracking=acts CLDReconstruction.py --compactFile=${DETECTOR}
)
set_property(TEST tracking_acts_no_material_map APPEND PROPERTY PASS_REGULAR_EXPRESSION "error: k4ActsTracking provides no ACTS material map")

add_test(NAME ddsim_edm4hep_acts
         WORKING_DIRECTORY ${CLDConfig_DIR}
         COMMAND ddsim -S cld_steer.py -N 3 --inputFile ../test/yyxyev_000.stdhep --outputFile test_acts.edm4hep.root --compactFile ${DETECTOR_ACTS}
)

add_test(NAME tracking_acts_material
         WORKING_DIRECTORY ${CLDConfig_DIR}
         COMMAND k4run --trackingOnly --tracking=acts --inputFiles=test_acts.edm4hep.root --outputBasename=trkOnly_acts_material_test_edm4hep CLDReconstruction.py --compactFile=${DETECTOR_ACTS}
)
set_property(TEST tracking_acts_material APPEND PROPERTY DEPENDS ddsim_edm4hep_acts)
# Make sure the material map is actually applied
set_property(TEST tracking_acts_material APPEND PROPERTY FAIL_REGULAR_EXPRESSION "No surface in the tracking geometry carries material;[1-9][0-9]* of them a proto-material placeholder")

add_test(NAME check_tracking_acts_material
         WORKING_DIRECTORY ${CLDConfig_DIR}
         COMMAND ${CMAKE_CURRENT_LIST_DIR}/scripts/check-acts-tracks.py trkOnly_acts_material_test_edm4hep_REC.edm4hep.root
)
set_property(TEST check_tracking_acts_material APPEND PROPERTY DEPENDS tracking_acts_material)

add_test(NAME tracking_invalid
         WORKING_DIRECTORY ${CLDConfig_DIR}
         COMMAND k4run --trackingOnly --tracking=invalid CLDReconstruction.py
)
set_property(TEST tracking_invalid APPEND PROPERTY PASS_REGULAR_EXPRESSION "error: argument --tracking: invalid choice: 'invalid'")

add_test(NAME Help
         WORKING_DIRECTORY ${CLDConfig_DIR}
         COMMAND k4run --help CLDReconstruction.py
)
set_property(TEST Help APPEND PROPERTY PASS_REGULAR_EXPRESSION "show this help message and exit")

add_test(NAME marlin
         WORKING_DIRECTORY ${CLDConfig_DIR}
         COMMAND Marlin --global.LCIOInputFiles=test.slcio --InitDD4hep.DD4hepXMLFile=${DETECTOR} CLDReconstruction.xml
)
set_property(TEST marlin APPEND PROPERTY DEPENDS ddsim_lcio)

add_test(NAME edm4hep_input_no_overlay
         WORKING_DIRECTORY ${CLDConfig_DIR}
         COMMAND k4run --overlay=Skip --inputFiles=test.edm4hep.root --outputBasename=rec_test_edm4hep_no_overlay CLDReconstruction.py --compactFile=${DETECTOR}
)
set_property(TEST edm4hep_input_no_overlay APPEND PROPERTY DEPENDS ddsim_edm4hep)


add_test(NAME tracking_digi_only
         WORKING_DIRECTORY ${CLDConfig_DIR}
         COMMAND k4run ${CMAKE_CURRENT_LIST_DIR}/drop_non_digi_collections.py --IOSvc.Input rec_test_edm4hep_no_overlay_REC.edm4hep.root --IOSvc.Output tracking_digi_only_REC.edm4hep.root
)
set_property(TEST tracking_digi_only APPEND PROPERTY DEPENDS edm4hep_input_no_overlay)

add_test(NAME run_native
         WORKING_DIRECTORY ${CLDConfig_DIR}
         COMMAND k4run CLDReconstruction.py --inputFiles tracking_digi_only_REC.edm4hep.root --native --outputBasename output_native --compactFile=${DETECTOR}
                 --VXDBarrelDigitiser.TrackerHitCollectionName=VXDTrackerHits_native
                 --VXDBarrelDigitiser.SimTrkHitRelCollection=VXDTrackerHitRelations_native
                 --VXDEndcapDigitiser.TrackerHitCollectionName=VXDEndcapTrackerHits_native
                 --VXDEndcapDigitiser.SimTrkHitRelCollection=VXDEndcapTrackerHitRelations_native
                 --InnerPlanarDigiProcessor.TrackerHitCollectionName=ITrackerHits_native
                 --InnerPlanarDigiProcessor.SimTrkHitRelCollection=InnerTrackerBarrelHitsRelations_native
                 --InnerEndcapPlanarDigiProcessor.TrackerHitCollectionName=ITrackerEndcapHits_native
                 --InnerEndcapPlanarDigiProcessor.SimTrkHitRelCollection=InnerTrackerEndcapHitsRelations_native
                 --OuterPlanarDigiProcessor.TrackerHitCollectionName=OTrackerHits_native
                 --OuterPlanarDigiProcessor.SimTrkHitRelCollection=OuterTrackerBarrelHitsRelations_native
                 --OuterEndcapPlanarDigiProcessor.TrackerHitCollectionName=OTrackerEndcapHits_native
                 --OuterEndcapPlanarDigiProcessor.SimTrkHitRelCollection=OuterTrackerEndcapHitsRelations_native
)
set_property(TEST run_native APPEND PROPERTY DEPENDS "tracking_digi_only")

add_test(NAME compare_native
         WORKING_DIRECTORY ${CLDConfig_DIR}
         COMMAND ${CMAKE_CURRENT_LIST_DIR}/scripts/compare-native.py --wrapped-file rec_test_edm4hep_no_overlay_REC.edm4hep.root --native-file output_native_REC.edm4hep.root
)
set_property(TEST compare_native APPEND PROPERTY DEPENDS "run_native;edm4hep_input_no_overlay")
