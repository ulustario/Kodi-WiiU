# SPDX-License-Identifier: GPL-2.0-or-later
cmake_minimum_required(VERSION 3.13)
project(kodi_wiiu_local_app LANGUAGES C CXX)
if(NOT CAFEOS OR NOT CMAKE_CROSSCOMPILING)
 message(FATAL_ERROR "Usare WiiU.cmake ufficiale")
endif()
find_package(Python3 REQUIRED COMPONENTS Interpreter)
find_package(Threads REQUIRED)
get_filename_component(REPO "${CMAKE_CURRENT_SOURCE_DIR}/.." ABSOLUTE)
foreach(v KODI_ROOT GX2GL_ROOT GX2GL_CAFEGLSL_ROOT SETTINGS_STAGE PLAYBACK_STAGE APP_CONTENT)
 if(NOT DEFINED ${v})
  message(FATAL_ERROR "Manca ${v}")
 endif()
endforeach()
# Tutti i provider GL, menu, input e CLog rimangono i target originali verificati.
add_subdirectory("${REPO}/gate-gl" "${CMAKE_BINARY_DIR}/gl-targets" EXCLUDE_FROM_ALL)
set(XML_PREFIX "${REPO}/build/kodi-settings-xml-prefix")
set(LOG_PREFIX "${REPO}/build/kodi-platform-log-prefix")
set(FFMPEG_PREFIX "${REPO}/build/ffcodec-mp4-prefix")
find_package(fmt 9.1.0 EXACT CONFIG REQUIRED PATHS "${LOG_PREFIX}" NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH)
find_package(spdlog 1.10.0 EXACT CONFIG REQUIRED PATHS "${LOG_PREFIX}" NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH)
execute_process(COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_CURRENT_SOURCE_DIR}/stage_app_settings.py"
 "${KODI_ROOT}" "${SETTINGS_STAGE}" "${CMAKE_BINARY_DIR}" RESULT_VARIABLE rc)
if(NOT rc EQUAL 0)
 message(FATAL_ERROR "Deduplicazione dei corpi originali settings fallita")
endif()
set(settings_sources)
foreach(n ISetting ISettingControl Setting SettingCategoryAccess SettingConditions
  SettingDependency SettingRequirement SettingSection SettingsManager SettingUpdate BooleanLogic
  SettingControl SettingUtils SettingsValueXmlSerializer XBMCTinyXML SettingsBase app_settings_utils)
 list(APPEND settings_sources "${SETTINGS_STAGE}/${n}.cpp")
endforeach()
# Copia byte-esatta dei due header canonici: CMake può spostare un include
# SYSTEM transitivo dopo gli include Kodi. Lo stage locale resta prioritario.
file(MAKE_DIRECTORY "${SETTINGS_STAGE}/threads")
foreach(header threads/CriticalSection.h threads/Lockables.h wiiu_recursive_mutex.h)
 configure_file("${CMAKE_BINARY_DIR}/graphic-context-source/${header}" "${SETTINGS_STAGE}/${header}" COPYONLY)
endforeach()
# Variant, mutex e CLog sono le implementazioni originali già presenti nel target GL.
add_library(kodi_local_app_settings STATIC source/app_settings.cpp ${settings_sources})
set_target_properties(kodi_local_app_settings PROPERTIES CXX_STANDARD 17 CXX_STANDARD_REQUIRED YES CXX_EXTENSIONS OFF)
target_compile_definitions(kodi_local_app_settings PRIVATE TARGET_POSIX)
target_compile_options(kodi_local_app_settings PRIVATE -Wall -Wextra -Werror -Wno-unused-parameter -ffunction-sections -fdata-sections)
target_include_directories(kodi_local_app_settings BEFORE PRIVATE "${SETTINGS_STAGE}"
 "${KODI_ROOT}/xbmc" "${KODI_ROOT}/xbmc/settings" "${KODI_ROOT}/xbmc/settings/lib" "${KODI_ROOT}/xbmc/utils")
target_include_directories(kodi_local_app_settings SYSTEM PRIVATE "${XML_PREFIX}/include")
target_link_libraries(kodi_local_app_settings PUBLIC kodi_original_gui_control PRIVATE
 "${XML_PREFIX}/lib/libtinyxml.a" "${XML_PREFIX}/lib/libtinyxml2.a" fmt::fmt spdlog::spdlog wut)
# Stessi sorgenti e ABI PowerPC del decoder locale verificato, senza il main standalone.
add_library(kodi_local_app_playback STATIC
 "${REPO}/kodi-local-playback-gate/source/local_playback.cpp"
 "${REPO}/kodi-picture-gate/source/picture_bridge.c"
 "${PLAYBACK_STAGE}/kodi_picture_original.cpp"
 "${PLAYBACK_STAGE}/kodi_original_buffer.cpp"
 "${PLAYBACK_STAGE}/ConversionMatrix.cpp")
target_compile_features(kodi_local_app_playback PRIVATE c_std_11)
set_target_properties(kodi_local_app_playback PROPERTIES CXX_STANDARD 17 CXX_STANDARD_REQUIRED YES CXX_EXTENSIONS OFF)
target_compile_definitions(kodi_local_app_playback PRIVATE TARGET_POSIX)
target_compile_options(kodi_local_app_playback PRIVATE -Wall -Wextra -Werror -Wno-unused-parameter -ffunction-sections -fdata-sections)
target_include_directories(kodi_local_app_playback SYSTEM PRIVATE "${FFMPEG_PREFIX}/include")
target_include_directories(kodi_local_app_playback PRIVATE
 "${PLAYBACK_STAGE}/locks" "${REPO}/kodi-critical-gate/source"
 "${KODI_ROOT}/xbmc" "${PLAYBACK_STAGE}"
 "${REPO}/kodi-picture-gate/source" "${REPO}/ffmpeg-gate/source"
 "${REPO}/h264-gate/source" "${REPO}/ffcodec-avcc-gate/source" "${REPO}/ffcodec-mp4-gate/source")
target_link_libraries(kodi_local_app_playback PRIVATE
 "${FFMPEG_PREFIX}/lib/libavformat.a" "${FFMPEG_PREFIX}/lib/libavcodec.a" "${FFMPEG_PREFIX}/lib/libavutil.a" m wut Threads::Threads)
execute_process(COMMAND "${Python3_EXECUTABLE}" -B "${REPO}/kodi-video-present-gate/stage_video.py"
 "${KODI_ROOT}" "${CMAKE_BINARY_DIR}/video-generated" RESULT_VARIABLE rc)
if(NOT rc EQUAL 0)
 message(FATAL_ERROR "Staging renderer video originale fallito")
endif()
add_library(kodi_local_app_video STATIC "${REPO}/kodi-video-present-gate/source/video_presenter.cpp")
set_target_properties(kodi_local_app_video PROPERTIES CXX_STANDARD 17 CXX_STANDARD_REQUIRED YES CXX_EXTENSIONS OFF)
target_compile_options(kodi_local_app_video PRIVATE -Wall -Wextra -Werror -ffunction-sections -fdata-sections)
target_include_directories(kodi_local_app_video PRIVATE "${CMAKE_BINARY_DIR}/video-generated"
 "${REPO}/kodi-video-present-gate/source" "${REPO}/kodi-local-playback-gate/source")
target_link_libraries(kodi_local_app_video PUBLIC gl33_gx2_core wut)
foreach(mode local selftest padded-selftest)
 set(target "kodi-wiiu-app-${mode}")
 add_executable("${target}" source/main.cpp source/display.cpp)
 set_target_properties("${target}" PROPERTIES CXX_STANDARD 17 CXX_STANDARD_REQUIRED YES CXX_EXTENSIONS OFF)
 target_compile_options("${target}" PRIVATE -Wall -Wextra -Werror -ffunction-sections -fdata-sections)
 target_include_directories("${target}" PRIVATE
  "${REPO}/gate-gl/gui-image-local" "${REPO}/gate-gl/source" "${CMAKE_BINARY_DIR}/texture-source"
  "${REPO}/kodi-local-playback-gate/source" "${REPO}/kodi-video-present-gate/source"
  "${KODI_ROOT}/xbmc")
 target_compile_definitions("${target}" PRIVATE TARGET_POSIX)
 if(NOT mode STREQUAL "local")
  target_compile_definitions("${target}" PRIVATE KODI_LOCAL_APP_SELFTEST=1)
 endif()
 if(mode STREQUAL "padded-selftest")
  target_compile_definitions("${target}" PRIVATE KODI_LOCAL_APP_PADDED_SELFTEST=1)
 endif()
 target_link_libraries("${target}" PRIVATE kodi_local_app_settings kodi_local_app_playback kodi_local_app_video
  kodi_original_gui_control fmt::fmt spdlog::spdlog gl33_gx2_core wut m Threads::Threads)
 target_link_options("${target}" PRIVATE "-Wl,--gc-sections,-Map,${CMAKE_BINARY_DIR}/${target}.map")
 wut_create_rpx("${target}")
 get_target_property(rpx "${target}" WUT_RPL)
 wut_create_wuhb("${target}" NAME "Kodi Wii U Local Diagnostic" SHORTNAME "Kodi Local"
   AUTHOR "Kodi-WiiU contributors" CONTENT "${APP_CONTENT}" OUTPUT "${CMAKE_BINARY_DIR}/${target}.wuhb")
 file(GENERATE OUTPUT "${CMAKE_BINARY_DIR}/${mode}-files.txt"
  CONTENT "$<TARGET_FILE:${target}>\n${rpx}\n${CMAKE_BINARY_DIR}/${target}.wuhb\n")
endforeach()
