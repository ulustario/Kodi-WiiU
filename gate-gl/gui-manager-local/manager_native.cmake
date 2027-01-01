# SPDX-License-Identifier: GPL-2.0-or-later
set(GUI_MANAGER_LOCAL "${CMAKE_CURRENT_SOURCE_DIR}/gui-manager-local")
set(GUI_MANAGER_PROOF "${CMAKE_BINARY_DIR}/gui-manager-proof")
file(MAKE_DIRECTORY "${GUI_MANAGER_PROOF}")
# Append only the explicitly selected original wrapper methods, not a second ABI.
execute_process(COMMAND "${Python3_EXECUTABLE}" -B "${GUI_MANAGER_LOCAL}/stage_wrapper.py"
 "${KODI_ROOT}" "${BUNDLE_STAGE}" "${GUI_MANAGER_PROOF}/wrapper-source-proof.txt" RESULT_VARIABLE rc)
if(NOT rc EQUAL 0)
 message(FATAL_ERROR "Staging TextureBundle wrapper fallito")
endif()
# Full header replaces the prior CTextureMap/Array-only projection in the same path.
execute_process(COMMAND "${Python3_EXECUTABLE}" -B "${GUI_MANAGER_LOCAL}/stage_gui_manager.py"
 "${KODI_ROOT}" "${CMAKE_BINARY_DIR}/gui-batch-source" "${BUNDLE_STAGE}" "${GUI_MANAGER_PROOF}/manager-source-proof.txt" RESULT_VARIABLE rc)
if(NOT rc EQUAL 0)
 message(FATAL_ERROR "Staging CGUITextureManager locale fallito")
endif()
target_sources(kodi_original_local_bundle PRIVATE "${BUNDLE_STAGE}/guilib/TextureBundle.cpp")
add_library(kodi_original_gui_manager STATIC
 "${GUI_MANAGER_LOCAL}/gui_manager_probe.cpp" "${CMAKE_BINARY_DIR}/gui-batch-source/guilib/TextureManager-local.cpp")
set_target_properties(kodi_original_gui_manager PROPERTIES CXX_STANDARD 17 CXX_STANDARD_REQUIRED YES CXX_EXTENSIONS OFF)
target_compile_definitions(kodi_original_gui_manager PRIVATE TARGET_POSIX KODI_XBT_LOCAL_ONLY)
target_compile_options(kodi_original_gui_manager PRIVATE -Wall -Wextra -Werror -ffunction-sections -fdata-sections)
target_include_directories(kodi_original_gui_manager SYSTEM BEFORE PRIVATE "${CMAKE_BINARY_DIR}/gui-batch-source" "${BUNDLE_STAGE}" "${CMAKE_BINARY_DIR}/graphic-context-source")
target_include_directories(kodi_original_gui_manager PRIVATE "${GUI_MANAGER_LOCAL}" "${BUNDLE_LOCAL}" "${BUNDLE_REPO}/kodi-xbt-gate/source")
target_include_directories(kodi_original_gui_manager SYSTEM PRIVATE "${KODI_ROOT}/xbmc")
target_link_libraries(kodi_original_gui_manager PUBLIC kodi_original_gui_batch kodi_original_local_bundle PRIVATE spdlog::spdlog fmt::fmt wut)
target_include_directories(kodi-wiiu-gl-gate PRIVATE "${GUI_MANAGER_LOCAL}")
target_link_libraries(kodi-wiiu-gl-gate PRIVATE kodi_original_gui_manager)
