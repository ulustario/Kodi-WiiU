cmake_minimum_required(VERSION 3.13)
project(kodi_wiiu_original_buffer_gate LANGUAGES C CXX)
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
add_executable(kodi-wiiu-buffer-gate
    source/main.cpp source/decode_bridge.c
    "${KODI_STAGE}/kodi_original_buffer.cpp"
    "${KODI_STAGE}/kodi_recursive_mutex.cpp")
target_compile_features(kodi-wiiu-buffer-gate PRIVATE c_std_11 cxx_std_17)
target_compile_definitions(kodi-wiiu-buffer-gate PRIVATE TARGET_POSIX)
# I metodi originali illustrano anche parametri virtuali volutamente inutilizzati.
target_compile_options(kodi-wiiu-buffer-gate PRIVATE -Wall -Wextra -Werror -Wno-unused-parameter -ffunction-sections -fdata-sections)
target_include_directories(kodi-wiiu-buffer-gate SYSTEM PRIVATE "${FFMPEG_PREFIX}/include")
target_include_directories(kodi-wiiu-buffer-gate PRIVATE
    "${KODI_SOURCE}/xbmc" "${KODI_STAGE}"
    "${KODI_SOURCE}/xbmc/platform/posix/threads"
    "${CMAKE_CURRENT_SOURCE_DIR}/../ffmpeg-gate/source"
    "${CMAKE_CURRENT_SOURCE_DIR}/../h264-gate/source"
    "${CMAKE_CURRENT_SOURCE_DIR}/../ffcodec-avcc-gate/source"
    "${CMAKE_CURRENT_SOURCE_DIR}/../ffcodec-mp4-gate/source")
target_link_libraries(kodi-wiiu-buffer-gate PRIVATE
    "${FFMPEG_PREFIX}/lib/libavformat.a" "${FFMPEG_PREFIX}/lib/libavcodec.a"
    "${FFMPEG_PREFIX}/lib/libavutil.a" m wut)
target_link_options(kodi-wiiu-buffer-gate PRIVATE "-Wl,--gc-sections,-Map,${CMAKE_BINARY_DIR}/kodi-buffer-gate.map")
wut_create_rpx(kodi-wiiu-buffer-gate)
wut_create_wuhb(kodi-wiiu-buffer-gate NAME "Kodi Wii U Original Buffer Gate" SHORTNAME "Kodi Buffer Gate" AUTHOR "Kodi-WiiU contributors"
    OUTPUT "${CMAKE_BINARY_DIR}/kodi-wiiu-buffer-gate.wuhb")
get_target_property(gate_rpx kodi-wiiu-buffer-gate WUT_RPL)
file(GENERATE OUTPUT "${CMAKE_BINARY_DIR}/gate-files.txt"
    CONTENT "$<TARGET_FILE:kodi-wiiu-buffer-gate>\n${gate_rpx}\n${CMAKE_BINARY_DIR}/kodi-wiiu-buffer-gate.wuhb\n")
