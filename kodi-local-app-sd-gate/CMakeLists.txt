# SPDX-License-Identifier: GPL-2.0-or-later
cmake_minimum_required(VERSION 3.13)
project(kodi_wiiu_sd_app LANGUAGES C CXX)
if(NOT CAFEOS OR NOT CMAKE_CROSSCOMPILING)
 message(FATAL_ERROR "Usare WiiU.cmake ufficiale")
endif()
get_filename_component(REPO "${CMAKE_CURRENT_SOURCE_DIR}/.." ABSOLUTE)
foreach(v KODI_ROOT GX2GL_ROOT GX2GL_CAFEGLSL_ROOT SETTINGS_STAGE PLAYBACK_STAGE APP_CONTENT)
 if(NOT DEFINED ${v})
  message(FATAL_ERROR "Manca ${v}")
 endif()
endforeach()
find_package(Threads REQUIRED)
set(LOG_PREFIX "${REPO}/build/kodi-platform-log-prefix")
set(FFMPEG_PREFIX "${REPO}/build/ffcodec-mp4-prefix")
find_package(fmt 9.1.0 EXACT CONFIG REQUIRED PATHS "${LOG_PREFIX}" NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH)
find_package(spdlog 1.10.0 EXACT CONFIG REQUIRED PATHS "${LOG_PREFIX}" NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH)
# Riuso target originali settings/GUI/video; nessun target embedded compilato o collegato.
add_subdirectory("${REPO}/kodi-local-app-gate" "${CMAKE_BINARY_DIR}/embedded-app-targets" EXCLUDE_FROM_ALL)
add_library(kodi_sd_app_playback STATIC
 "${REPO}/kodi-local-file-playback-gate/source/local_file_playback.cpp"
 "${PLAYBACK_STAGE}/kodi_picture_original.cpp"
 "${PLAYBACK_STAGE}/kodi_original_buffer.cpp"
 "${PLAYBACK_STAGE}/ConversionMatrix.cpp")
set_target_properties(kodi_sd_app_playback PROPERTIES CXX_STANDARD 17 CXX_STANDARD_REQUIRED YES CXX_EXTENSIONS OFF)
# Stessa diagnostica failure-only del decoder nativo già verificato nei due backend.
target_compile_definitions(kodi_sd_app_playback PRIVATE TARGET_POSIX KODI_LOCAL_FILE_FAILURE_DIAG)
target_compile_options(kodi_sd_app_playback PRIVATE -Wall -Wextra -Werror -Wno-unused-parameter -ffunction-sections -fdata-sections)
target_include_directories(kodi_sd_app_playback SYSTEM PRIVATE "${FFMPEG_PREFIX}/include")
target_include_directories(kodi_sd_app_playback PRIVATE
 "${PLAYBACK_STAGE}/locks" "${REPO}/kodi-critical-gate/source"
 "${KODI_ROOT}/xbmc" "${PLAYBACK_STAGE}" "${REPO}/kodi-local-playback-gate/source"
 "${REPO}/ffmpeg-gate/source" "${REPO}/h264-gate/source" "${REPO}/ffcodec-avcc-gate/source" "${REPO}/ffcodec-mp4-gate/source")
target_link_libraries(kodi_sd_app_playback PRIVATE
 "${FFMPEG_PREFIX}/lib/libavformat.a" "${FFMPEG_PREFIX}/lib/libavcodec.a" "${FFMPEG_PREFIX}/lib/libavutil.a" m wut Threads::Threads)
# Il profilo di storage/composizione resta dichiarato e separato; nessun fallback automatico.
option(KODI_SD_APP_PADDED "Storage diagnostico 896x480 con viewport logico 854x480" OFF)
foreach(mode local selftest)
 set(target "kodi-wiiu-app-sd-${mode}")
 add_executable("${target}" source/main.cpp "${REPO}/kodi-local-app-gate/source/display.cpp")
 set_target_properties("${target}" PROPERTIES CXX_STANDARD 17 CXX_STANDARD_REQUIRED YES CXX_EXTENSIONS OFF)
 target_compile_definitions("${target}" PRIVATE TARGET_POSIX)
 if(mode STREQUAL "selftest")
  target_compile_definitions("${target}" PRIVATE KODI_SD_APP_SELFTEST=1)
 endif()
 if(KODI_SD_APP_PADDED)
  target_compile_definitions("${target}" PRIVATE KODI_LOCAL_APP_PADDED_SELFTEST=1)
 endif()
 target_compile_options("${target}" PRIVATE -Wall -Wextra -Werror -ffunction-sections -fdata-sections)
 target_include_directories("${target}" SYSTEM PRIVATE "${FFMPEG_PREFIX}/include")
 target_include_directories("${target}" PRIVATE
  "${REPO}/kodi-local-app-gate/source" "${REPO}/gate-gl/gui-image-local" "${REPO}/gate-gl/source" "${CMAKE_BINARY_DIR}/texture-source"
  "${REPO}/kodi-local-playback-gate/source" "${REPO}/kodi-local-file-playback-gate/source" "${REPO}/kodi-local-file-playback-gate/tests"
  "${REPO}/kodi-video-present-gate/source" "${KODI_ROOT}/xbmc")
 target_link_libraries("${target}" PRIVATE kodi_local_app_settings kodi_sd_app_playback kodi_local_app_video
  kodi_original_gui_control fmt::fmt spdlog::spdlog gl33_gx2_core wut m Threads::Threads)
 target_link_options("${target}" PRIVATE "-Wl,--gc-sections,-Map,${CMAKE_BINARY_DIR}/${target}.map")
 wut_create_rpx("${target}")
 get_target_property(rpx "${target}" WUT_RPL)
 wut_create_wuhb("${target}" NAME "Kodi Wii U SD Diagnostic" SHORTNAME "Kodi SD"
  AUTHOR "Kodi-WiiU contributors" CONTENT "${APP_CONTENT}" OUTPUT "${CMAKE_BINARY_DIR}/${target}.wuhb")
 file(GENERATE OUTPUT "${CMAKE_BINARY_DIR}/sd-${mode}-files.txt"
  CONTENT "$<TARGET_FILE:${target}>\n${rpx}\n${CMAKE_BINARY_DIR}/${target}.wuhb\n")
endforeach()
