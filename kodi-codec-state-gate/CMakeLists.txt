cmake_minimum_required(VERSION 3.13)
project(kodi_wiiu_original_codec_state_gate LANGUAGES C CXX)
if(NOT CAFEOS OR NOT CMAKE_CROSSCOMPILING)
    message(FATAL_ERROR "Usare WiiU.cmake ufficiale")
endif()
foreach(v FFMPEG_PREFIX KODI_SOURCE KODI_STAGE)
    if(NOT DEFINED ${v})
        message(FATAL_ERROR "Manca ${v}")
    endif()
endforeach()
foreach(lib avformat avcodec avutil)
    if(NOT EXISTS "${FFMPEG_PREFIX}/lib/lib${lib}.a")
        message(FATAL_ERROR "Manca lib${lib}.a target")
    endif()
endforeach()
add_executable(kodi-wiiu-codec-state-gate
    source/main.cpp source/state_bridge.c
    ../kodi-picture-gate/source/picture_bridge.c
    ../kodi-buffer-gate/source/decode_bridge.c
    "${KODI_STAGE}/kodi_picture_original.cpp"
    "${KODI_STAGE}/kodi_original_buffer.cpp"
    "${KODI_STAGE}/kodi_recursive_mutex.cpp")
target_compile_features(kodi-wiiu-codec-state-gate PRIVATE c_std_11 cxx_std_17)
target_compile_definitions(kodi-wiiu-codec-state-gate PRIVATE TARGET_POSIX)
# I metodi originali illustrano anche parametri virtuali volutamente inutilizzati.
target_compile_options(kodi-wiiu-codec-state-gate PRIVATE -Wall -Wextra -Werror -Wno-unused-parameter -ffunction-sections -fdata-sections)
target_include_directories(kodi-wiiu-codec-state-gate SYSTEM PRIVATE "${FFMPEG_PREFIX}/include")
target_include_directories(kodi-wiiu-codec-state-gate PRIVATE
    "${KODI_SOURCE}/xbmc" "${KODI_STAGE}"
    "${CMAKE_CURRENT_SOURCE_DIR}/../kodi-picture-gate/source"
    "${KODI_SOURCE}/xbmc/platform/posix/threads"
    "${CMAKE_CURRENT_SOURCE_DIR}/../ffmpeg-gate/source"
    "${CMAKE_CURRENT_SOURCE_DIR}/../h264-gate/source"
    "${CMAKE_CURRENT_SOURCE_DIR}/../ffcodec-avcc-gate/source"
    "${CMAKE_CURRENT_SOURCE_DIR}/../ffcodec-mp4-gate/source")
target_link_libraries(kodi-wiiu-codec-state-gate PRIVATE
    "${FFMPEG_PREFIX}/lib/libavformat.a" "${FFMPEG_PREFIX}/lib/libavcodec.a"
    "${FFMPEG_PREFIX}/lib/libavutil.a" m wut)
target_link_options(kodi-wiiu-codec-state-gate PRIVATE "-Wl,--gc-sections,-Map,${CMAKE_BINARY_DIR}/kodi-codec-state-gate.map")
wut_create_rpx(kodi-wiiu-codec-state-gate)
wut_create_wuhb(kodi-wiiu-codec-state-gate NAME "Kodi Wii U Original Codec State Gate" SHORTNAME "Kodi Codec State Gate" AUTHOR "Kodi-WiiU contributors"
    OUTPUT "${CMAKE_BINARY_DIR}/kodi-wiiu-codec-state-gate.wuhb")
get_target_property(gate_rpx kodi-wiiu-codec-state-gate WUT_RPL)
file(GENERATE OUTPUT "${CMAKE_BINARY_DIR}/gate-files.txt"
    CONTENT "$<TARGET_FILE:kodi-wiiu-codec-state-gate>\n${gate_rpx}\n${CMAKE_BINARY_DIR}/kodi-wiiu-codec-state-gate.wuhb\n")
