cmake_minimum_required(VERSION 3.13)
project(kodi_wiiu_h264_gate LANGUAGES C)
if(NOT CAFEOS OR NOT CMAKE_CROSSCOMPILING)
    message(FATAL_ERROR "Usare WiiU.cmake ufficiale")
endif()
add_executable(kodi-wiiu-h264-gate source/main.c)
target_compile_features(kodi-wiiu-h264-gate PRIVATE c_std_11)
target_compile_options(kodi-wiiu-h264-gate PRIVATE -Wall -Wextra -Werror)
target_include_directories(kodi-wiiu-h264-gate PRIVATE "${CMAKE_CURRENT_SOURCE_DIR}/../ffmpeg-gate/source")
target_link_options(kodi-wiiu-h264-gate PRIVATE "-Wl,-Map,${CMAKE_BINARY_DIR}/h264-gate.map")
wut_create_rpx(kodi-wiiu-h264-gate)
wut_create_wuhb(kodi-wiiu-h264-gate
    NAME "Kodi Wii U H264 API Gate" SHORTNAME "Kodi H264 Gate" AUTHOR "Kodi-WiiU contributors"
    OUTPUT "${CMAKE_BINARY_DIR}/kodi-wiiu-h264-gate.wuhb")
get_target_property(gate_rpx kodi-wiiu-h264-gate WUT_RPL)
file(GENERATE OUTPUT "${CMAKE_BINARY_DIR}/gate-files.txt"
    CONTENT "$<TARGET_FILE:kodi-wiiu-h264-gate>\n${gate_rpx}\n${CMAKE_BINARY_DIR}/kodi-wiiu-h264-gate.wuhb\n")
