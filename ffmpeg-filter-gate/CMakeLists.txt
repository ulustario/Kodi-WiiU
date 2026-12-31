cmake_minimum_required(VERSION 3.13)
project(kodi_wiiu_ffmpeg_filter_gate LANGUAGES C)
if(NOT CAFEOS OR NOT CMAKE_CROSSCOMPILING)
    message(FATAL_ERROR "Usare WiiU.cmake di devkitPro")
endif()
if(NOT DEFINED FFMPEG_PREFIX)
    message(FATAL_ERROR "FFMPEG_PREFIX target obbligatorio")
endif()
foreach(lib avfilter swscale avformat avcodec avutil)
    if(NOT EXISTS "${FFMPEG_PREFIX}/lib/lib${lib}.a")
        message(FATAL_ERROR "Manca lib${lib}.a target")
    endif()
endforeach()
add_executable(kodi-wiiu-ffmpeg-filter-gate source/main.c)
target_compile_features(kodi-wiiu-ffmpeg-filter-gate PRIVATE c_std_11)
target_compile_options(kodi-wiiu-ffmpeg-filter-gate PRIVATE -Wall -Wextra -Werror)
target_include_directories(kodi-wiiu-ffmpeg-filter-gate SYSTEM PRIVATE "${FFMPEG_PREFIX}/include")
target_link_libraries(kodi-wiiu-ffmpeg-filter-gate PRIVATE
    "${FFMPEG_PREFIX}/lib/libavfilter.a" "${FFMPEG_PREFIX}/lib/libswscale.a"
    "${FFMPEG_PREFIX}/lib/libavformat.a" "${FFMPEG_PREFIX}/lib/libavcodec.a" "${FFMPEG_PREFIX}/lib/libavutil.a" m wut)
target_link_options(kodi-wiiu-ffmpeg-filter-gate PRIVATE "-Wl,-Map,${CMAKE_BINARY_DIR}/ffmpeg-filter-gate.map")
wut_create_rpx(kodi-wiiu-ffmpeg-filter-gate)
wut_create_wuhb(kodi-wiiu-ffmpeg-filter-gate
    NAME "Kodi Wii U FFmpeg Filter Gate" SHORTNAME "FFmpeg Filter Gate" AUTHOR "Kodi-WiiU contributors"
    OUTPUT "${CMAKE_BINARY_DIR}/kodi-wiiu-ffmpeg-filter-gate.wuhb")
get_target_property(gate_rpx kodi-wiiu-ffmpeg-filter-gate WUT_RPL)
file(GENERATE OUTPUT "${CMAKE_BINARY_DIR}/gate-files.txt"
    CONTENT "$<TARGET_FILE:kodi-wiiu-ffmpeg-filter-gate>\n${gate_rpx}\n${CMAKE_BINARY_DIR}/kodi-wiiu-ffmpeg-filter-gate.wuhb\n")
