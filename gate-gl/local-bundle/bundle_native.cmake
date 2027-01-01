# SPDX-License-Identifier: GPL-2.0-or-later
set(BUNDLE_REPO "${CMAKE_CURRENT_SOURCE_DIR}/..")
set(BUNDLE_LOCAL "${CMAKE_CURRENT_SOURCE_DIR}/local-bundle")
set(BUNDLE_STAGE "${CMAKE_BINARY_DIR}/texture-source")
set(BUNDLE_PROOF "${CMAKE_BINARY_DIR}/local-bundle-proof")
file(MAKE_DIRECTORY "${BUNDLE_PROOF}")
# Stesso file fisico di Texture e XBTF; nessuna duplicazione pragma once.
file(SHA256 "${BUNDLE_STAGE}/guilib/TextureFormats.h" format_before)
execute_process(COMMAND "${Python3_EXECUTABLE}" -B "${BUNDLE_REPO}/kodi-xbt-gate/stage_xbt.py"
 "${KODI_ROOT}" "${BUNDLE_STAGE}" "${BUNDLE_PROOF}" RESULT_VARIABLE rc)
if(NOT rc EQUAL 0)
 message(FATAL_ERROR "Staging XBT originale fallito")
endif()
file(SHA256 "${BUNDLE_STAGE}/guilib/TextureFormats.h" format_after)
if(NOT format_before STREQUAL format_after)
 message(FATAL_ERROR "TextureFormats ABI non identica")
endif()
# Un solo CriticalSection fisico: quello originale già adattato OSMutex nel context.
if(EXISTS "${BUNDLE_STAGE}/threads/CriticalSection.h")
 message(FATAL_ERROR "Doppio header CriticalSection")
endif()
execute_process(COMMAND "${Python3_EXECUTABLE}" -B "${BUNDLE_REPO}/kodi-xbt-manager-gate/stage_manager.py"
 "${KODI_ROOT}" "${BUNDLE_STAGE}" "${BUNDLE_PROOF}/manager-source-proof.txt" RESULT_VARIABLE rc)
if(NOT rc EQUAL 0)
 message(FATAL_ERROR "Staging XbtManager originale fallito")
endif()
execute_process(COMMAND "${Python3_EXECUTABLE}" -B "${BUNDLE_REPO}/kodi-clog-gate/stage_clog.py"
 "${KODI_ROOT}" "${BUNDLE_STAGE}" RESULT_VARIABLE rc)
if(NOT rc EQUAL 0)
 message(FATAL_ERROR "Staging CLog originale fallito")
endif()
execute_process(COMMAND "${Python3_EXECUTABLE}" -B "${BUNDLE_LOCAL}/stage_bundle.py"
 "${KODI_ROOT}" "${BUNDLE_STAGE}" "${BUNDLE_PROOF}/bundle-source-proof.txt" RESULT_VARIABLE rc)
if(NOT rc EQUAL 0)
 message(FATAL_ERROR "Staging CTextureBundleXBT fallito")
endif()
set(LZO_PREFIX "${BUNDLE_REPO}/build/kodi-lzo-prefix")
set(LOG_PREFIX "${BUNDLE_REPO}/build/kodi-platform-log-prefix")
find_package(fmt 9.1.0 EXACT CONFIG REQUIRED PATHS "${LOG_PREFIX}" NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH)
find_package(spdlog 1.10.0 EXACT CONFIG REQUIRED PATHS "${LOG_PREFIX}" NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH)
add_library(kodi_original_local_bundle STATIC
 "${BUNDLE_LOCAL}/bundle_probe.cpp"
 "${BUNDLE_REPO}/kodi-xbt-gate/source/reader_probe.cpp" "${BUNDLE_REPO}/kodi-xbt-unpack-gate/source/unpack_probe.cpp"
 "${BUNDLE_REPO}/kodi-xbt-manager-gate/source/manager_probe.cpp" "${BUNDLE_REPO}/kodi-clog-gate/source/wiiu_platform_log_chunked.cpp"
 "${BUNDLE_STAGE}/guilib/XBTF.cpp" "${BUNDLE_STAGE}/guilib/XBTFReader.cpp" "${BUNDLE_STAGE}/guilib/TextureBundleXBT.cpp"
 "${BUNDLE_STAGE}/kodi_clog_original.cpp" "${BUNDLE_STAGE}/filesystem/XbtManager.cpp" "${BUNDLE_STAGE}/URL-local.cpp"
 "${BUNDLE_STAGE}/utils/Variant.cpp" "${BUNDLE_STAGE}/utils/UrlOptions.cpp" "${BUNDLE_STAGE}/manager-string-utils.cpp"
 "${BUNDLE_STAGE}/bundle-string-utils.cpp")
set_target_properties(kodi_original_local_bundle PROPERTIES CXX_STANDARD 17 CXX_STANDARD_REQUIRED YES CXX_EXTENSIONS OFF)
target_compile_definitions(kodi_original_local_bundle PRIVATE TARGET_POSIX WORDS_BIGENDIAN KODI_XBT_LOCAL_ONLY)
target_compile_options(kodi_original_local_bundle PRIVATE -Wall -Wextra -Werror -ffunction-sections -fdata-sections)
set_source_files_properties("${BUNDLE_STAGE}/utils/Variant.cpp" PROPERTIES COMPILE_OPTIONS "-Wno-error=unused-parameter")
target_include_directories(kodi_original_local_bundle SYSTEM BEFORE PRIVATE "${BUNDLE_STAGE}" "${CMAKE_BINARY_DIR}/graphic-context-source")
target_include_directories(kodi_original_local_bundle PRIVATE "${BUNDLE_LOCAL}" "${BUNDLE_REPO}/kodi-xbt-gate/source" "${BUNDLE_REPO}/kodi-xbt-unpack-gate/source"
 "${BUNDLE_REPO}/kodi-xbt-manager-gate/source" "${LZO_PREFIX}/include")
# Original Kodi include fallback dopo i soli header staged canonici.
target_include_directories(kodi_original_local_bundle SYSTEM PRIVATE "${KODI_ROOT}/xbmc")
target_link_libraries(kodi_original_local_bundle PUBLIC kodi_original_texture
 PRIVATE "${LZO_PREFIX}/lib/liblzo2.a" spdlog::spdlog fmt::fmt wut)
target_include_directories(kodi-wiiu-gl-gate PRIVATE "${BUNDLE_LOCAL}" "${BUNDLE_REPO}/kodi-xbt-gate/source")
target_link_libraries(kodi-wiiu-gl-gate PRIVATE kodi_original_local_bundle)
