# SPDX-License-Identifier: GPL-2.0-or-later
set(IMAGE_LOCAL "${CMAKE_CURRENT_SOURCE_DIR}/gui-image-local")
set(IMAGE_PROOF "${CMAKE_BINARY_DIR}/gui-image-proof")
set(IMAGE_WORK "${CMAKE_BINARY_DIR}/gui-image-stage")
file(MAKE_DIRECTORY "${IMAGE_PROOF}" "${IMAGE_WORK}")
function(image_stage script dest)
 execute_process(COMMAND "${Python3_EXECUTABLE}" -B "${script}" "${KODI_ROOT}" "${dest}" RESULT_VARIABLE rc)
 if(NOT rc EQUAL 0)
  message(FATAL_ERROR "Staging immagine fallito: ${script}")
 endif()
endfunction()
image_stage("${BUNDLE_REPO}/kodi-control-core-gate/stage.py" "${IMAGE_WORK}/control")
image_stage("${BUNDLE_REPO}/kodi-gui-action-gate/stage.py" "${IMAGE_WORK}/action")
image_stage("${BUNDLE_REPO}/kodi-input-action-gate/stage.py" "${IMAGE_WORK}/input")
image_stage("${BUNDLE_REPO}/kodi-visible-effect-gate/stage.py" "${IMAGE_WORK}/visible")
image_stage("${BUNDLE_REPO}/kodi-image-label-gate/stage.py" "${IMAGE_WORK}/label")
image_stage("${BUNDLE_REPO}/kodi-control-graphics-gate/stage.py" "${IMAGE_WORK}/graphics")
image_stage("${BUNDLE_REPO}/kodi-vpad-touch-gate/stage.py" "${IMAGE_WORK}/touch")
image_stage("${BUNDLE_REPO}/kodi-touch-keymap-gate/stage.py" "${IMAGE_WORK}/keymap")
execute_process(COMMAND "${Python3_EXECUTABLE}" -B "${IMAGE_LOCAL}/stage_image.py" "${KODI_ROOT}" "${IMAGE_WORK}/image" "${CMAKE_BINARY_DIR}/gui-batch-source" RESULT_VARIABLE rc)
if(NOT rc EQUAL 0)
 message(FATAL_ERROR "CGUIImage staging fallito")
endif()
execute_process(COMMAND "${Python3_EXECUTABLE}" -B "${IMAGE_LOCAL}/adapt_canonical.py" "${KODI_ROOT}" "${IMAGE_WORK}/control" "${IMAGE_WORK}/touch" "${CMAKE_BINARY_DIR}/graphic-context-source" "${IMAGE_PROOF}/canonical-source-proof.txt" RESULT_VARIABLE rc)
if(NOT rc EQUAL 0)
 message(FATAL_ERROR "ABI touch/GUI canonica fallita")
endif()
# Originali provider gia' collegati allo stesso target: CLog, Replace, Split,
# ToLower, MatrixGL, GraphicContext e OSMutex. Non ricompilarli sotto altri simboli.
set(TOUCH "${IMAGE_WORK}/touch/input/touch/generic")
set(IMAGE_SOURCES
 "${IMAGE_LOCAL}/screen.cpp" "${IMAGE_WORK}/image/GUIImage-original.cpp" "${IMAGE_WORK}/image/GUITexture-image-original.cpp" "${IMAGE_WORK}/image/label-bracket-original.cpp"
 "${IMAGE_WORK}/control/GUIControl-original.cpp" "${IMAGE_WORK}/control/GUIInfoBool-original.cpp" "${IMAGE_WORK}/control/GUIInfoColor-original.cpp" "${IMAGE_WORK}/control/animation-condition-original.cpp"
 "${IMAGE_WORK}/graphics/control-graphic-context-original.cpp" "${IMAGE_WORK}/graphics/control-project-original.cpp"
 "${IMAGE_WORK}/action/GUIAction-native.cpp" "${IMAGE_WORK}/action/integer_original.cpp"
 "${IMAGE_WORK}/input/GUIMessage-native.cpp" "${IMAGE_WORK}/input/ActionTranslator-native.cpp"
 "${IMAGE_WORK}/visible/visible_original.cpp" "${IMAGE_WORK}/visible/color_original.cpp"
 "${IMAGE_WORK}/label/GUIInfoLabel-original.cpp"
 "${IMAGE_WORK}/keymap/window_original.cpp" "${IMAGE_WORK}/keymap/route_original.cpp" "${IMAGE_WORK}/keymap/TouchTranslator-native.cpp"
 "${TOUCH}/GenericTouchActionHandler.cpp" "${TOUCH}/GenericTouchInputHandler.cpp" "${TOUCH}/GenericTouchSwipeDetector.cpp" "${TOUCH}/GenericTouchPinchDetector.cpp" "${TOUCH}/GenericTouchRotateDetector.cpp"
 "${IMAGE_WORK}/touch/input/touch/ITouchInputHandling.cpp" "${IMAGE_WORK}/touch/utils/Vector.cpp"
 "${KODI_ROOT}/xbmc/interfaces/info/InfoBool.cpp" "${KODI_ROOT}/xbmc/input/actions/Action.cpp" "${KODI_ROOT}/xbmc/input/keyboard/Key.cpp"
 "${BUNDLE_REPO}/kodi-control-core-gate/source/control_boundary.cpp" "${BUNDLE_REPO}/kodi-control-graphics-gate/source/control_graphics.cpp"
 "${BUNDLE_REPO}/kodi-gui-action-gate/source/gui_action_dispatch.cpp" "${BUNDLE_REPO}/kodi-image-label-gate/source/label_boundary.cpp"
 "${BUNDLE_REPO}/kodi-touch-keymap-gate/source/route_context.cpp" "${BUNDLE_REPO}/kodi-vpad-touch-gate/source/bridge.cpp" "${BUNDLE_REPO}/kodi-vpad-touch-gate/source/touch_dispatch.cpp" "${BUNDLE_REPO}/kodi-vpad-touch-gate/source/vpad_source.cpp")
target_sources(kodi_original_gui_control PRIVATE ${IMAGE_SOURCES})
set_source_files_properties(${IMAGE_SOURCES} PROPERTIES COMPILE_OPTIONS "-Wno-unused-parameter")
target_include_directories(kodi_original_gui_control PUBLIC "${IMAGE_LOCAL}")
target_include_directories(kodi_original_gui_control SYSTEM BEFORE PRIVATE "${CMAKE_BINARY_DIR}/gui-batch-source/guilib" "${CMAKE_BINARY_DIR}/graphic-context-source/windowing")
target_include_directories(kodi_original_gui_control PRIVATE "${IMAGE_WORK}/control" "${IMAGE_WORK}/touch" "${TOUCH}"
 "${BUNDLE_REPO}/kodi-control-core-gate/source" "${BUNDLE_REPO}/kodi-control-graphics-gate/source" "${BUNDLE_REPO}/kodi-gui-action-gate/source" "${BUNDLE_REPO}/kodi-image-label-gate/source"
 "${BUNDLE_REPO}/kodi-touch-keymap-gate/source" "${BUNDLE_REPO}/kodi-vpad-touch-gate/source" "${BUNDLE_REPO}/gate0/source")
target_include_directories(kodi_original_gui_control SYSTEM PRIVATE "${KODI_ROOT}/xbmc/guilib" "${KODI_ROOT}/xbmc/input/actions" "${KODI_ROOT}/xbmc/input/keymaps/touch")
set(XML_PREFIX "${BUNDLE_REPO}/build/kodi-settings-xml-prefix")
if(NOT EXISTS "${XML_PREFIX}/lib/libtinyxml2.a")
 message(FATAL_ERROR "Prefix XML originale non disponibile")
endif()
target_include_directories(kodi_original_gui_control SYSTEM PRIVATE "${XML_PREFIX}/include")
target_link_libraries(kodi_original_gui_control PUBLIC "${XML_PREFIX}/lib/libtinyxml2.a")
foreach(dir control action input visible label graphics touch keymap image)
 file(GLOB proofs "${IMAGE_WORK}/${dir}/*source-proof.txt")
 foreach(p IN LISTS proofs)
  get_filename_component(proof_name "${p}" NAME)
  configure_file("${p}" "${IMAGE_PROOF}/${proof_name}" COPYONLY)
 endforeach()
endforeach()
