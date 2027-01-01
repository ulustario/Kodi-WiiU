# SPDX-License-Identifier: GPL-2.0-or-later
set(GUI_CONTROL_LOCAL "${CMAKE_CURRENT_SOURCE_DIR}/gui-control-local")
set(GUI_CONTROL_PROOF "${CMAKE_BINARY_DIR}/gui-control-proof")
file(MAKE_DIRECTORY "${GUI_CONTROL_PROOF}")
execute_process(COMMAND "${Python3_EXECUTABLE}" -B "${GUI_CONTROL_LOCAL}/stage_gui_control.py"
 "${KODI_ROOT}" "${CMAKE_BINARY_DIR}/gui-batch-source" "${GUI_CONTROL_PROOF}/control-source-proof.txt" RESULT_VARIABLE rc)
if(NOT rc EQUAL 0)
 message(FATAL_ERROR "Staging CGUITexture locale fallito")
endif()
add_library(kodi_original_gui_control STATIC
 "${GUI_CONTROL_LOCAL}/gui_control_probe.cpp" "${GUI_CONTROL_LOCAL}/gui_local_control.cpp"
 "${CMAKE_BINARY_DIR}/gui-batch-source/guilib/GUITexture-local-control.cpp")
set_target_properties(kodi_original_gui_control PROPERTIES CXX_STANDARD 17 CXX_STANDARD_REQUIRED YES CXX_EXTENSIONS OFF)
target_compile_definitions(kodi_original_gui_control PRIVATE TARGET_POSIX KODI_XBT_LOCAL_ONLY)
target_compile_options(kodi_original_gui_control PRIVATE -Wall -Wextra -Werror -ffunction-sections -fdata-sections)
target_include_directories(kodi_original_gui_control SYSTEM BEFORE PRIVATE "${CMAKE_BINARY_DIR}/gui-batch-source" "${BUNDLE_STAGE}" "${CMAKE_BINARY_DIR}/graphic-context-source")
target_include_directories(kodi_original_gui_control PRIVATE "${GUI_CONTROL_LOCAL}" "${GUI_MANAGER_LOCAL}" "${BUNDLE_REPO}/kodi-xbt-gate/source")
target_include_directories(kodi_original_gui_control SYSTEM PRIVATE "${KODI_ROOT}/xbmc")
target_link_libraries(kodi_original_gui_control PUBLIC kodi_original_gui_manager PRIVATE spdlog::spdlog fmt::fmt wut)
target_include_directories(kodi-wiiu-gl-gate PRIVATE "${GUI_CONTROL_LOCAL}")
target_link_libraries(kodi-wiiu-gl-gate PRIVATE kodi_original_gui_control)
