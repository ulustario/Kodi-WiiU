cmake_minimum_required(VERSION 3.13)
project(kodi_wiiu_local_file_playback_gate LANGUAGES C CXX)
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
find_package(Threads REQUIRED)
add_executable(kodi-wiiu-local-file-playback-gate source/main.cpp source/local_file_playback.cpp
    "${KODI_STAGE}/kodi_picture_original.cpp"
    "${KODI_STAGE}/kodi_original_buffer.cpp"
    "${KODI_STAGE}/ConversionMatrix.cpp")
target_compile_features(kodi-wiiu-local-file-playback-gate PRIVATE c_std_11 cxx_std_17)
set_target_properties(kodi-wiiu-local-file-playback-gate PROPERTIES CXX_STANDARD 17 CXX_STANDARD_REQUIRED YES CXX_EXTENSIONS OFF)
target_compile_definitions(kodi-wiiu-local-file-playback-gate PRIVATE TARGET_POSIX KODI_LOCAL_FILE_FAILURE_DIAG)
target_compile_options(kodi-wiiu-local-file-playback-gate PRIVATE -Wall -Wextra -Werror -Wno-unused-parameter -ffunction-sections -fdata-sections)
target_include_directories(kodi-wiiu-local-file-playback-gate SYSTEM PRIVATE "${FFMPEG_PREFIX}/include")
target_include_directories(kodi-wiiu-local-file-playback-gate PRIVATE
    "${KODI_STAGE}/locks" "${CMAKE_CURRENT_SOURCE_DIR}/../kodi-critical-gate/source"
    "${KODI_SOURCE}/xbmc" "${KODI_STAGE}"
    "${CMAKE_CURRENT_SOURCE_DIR}/../kodi-local-playback-gate/source"
    "${CMAKE_CURRENT_SOURCE_DIR}/../ffmpeg-gate/source"
    "${CMAKE_CURRENT_SOURCE_DIR}/../h264-gate/source"
    "${CMAKE_CURRENT_SOURCE_DIR}/../ffcodec-avcc-gate/source"
    "${CMAKE_CURRENT_SOURCE_DIR}/../ffcodec-mp4-gate/source")
target_link_libraries(kodi-wiiu-local-file-playback-gate PRIVATE
    "${FFMPEG_PREFIX}/lib/libavformat.a" "${FFMPEG_PREFIX}/lib/libavcodec.a"
    "${FFMPEG_PREFIX}/lib/libavutil.a" m wut Threads::Threads)
target_link_options(kodi-wiiu-local-file-playback-gate PRIVATE "-Wl,--gc-sections,-Map,${CMAKE_BINARY_DIR}/kodi-local-file-playback-gate.map")
wut_create_rpx(kodi-wiiu-local-file-playback-gate)
wut_create_wuhb(kodi-wiiu-local-file-playback-gate NAME "Kodi Wii U Local SD File Gate" SHORTNAME "Kodi SD File Gate" AUTHOR "Kodi-WiiU contributors"
    OUTPUT "${CMAKE_BINARY_DIR}/kodi-wiiu-local-file-playback-gate.wuhb")
get_target_property(gate_rpx kodi-wiiu-local-file-playback-gate WUT_RPL)
file(GENERATE OUTPUT "${CMAKE_BINARY_DIR}/gate-files.txt" CONTENT "$<TARGET_FILE:kodi-wiiu-local-file-playback-gate>\n${gate_rpx}\n${CMAKE_BINARY_DIR}/kodi-wiiu-local-file-playback-gate.wuhb\n")
