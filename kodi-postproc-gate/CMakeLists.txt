cmake_minimum_required(VERSION 3.13)
project(kodi_wiiu_original_postproc_gate LANGUAGES C CXX)
if(NOT CAFEOS OR NOT CMAKE_CROSSCOMPILING)
    message(FATAL_ERROR "Usare WiiU.cmake ufficiale")
endif()
foreach(v FFMPEG_PREFIX LOG_PREFIX KODI_SOURCE KODI_STAGE)
    if(NOT DEFINED ${v})
        message(FATAL_ERROR "Manca ${v}")
    endif()
endforeach()
foreach(lib postproc avutil)
    if(NOT EXISTS "${FFMPEG_PREFIX}/lib/lib${lib}.a")
        message(FATAL_ERROR "Manca lib${lib}.a target")
    endif()
endforeach()
find_package(fmt 9.1.0 EXACT CONFIG REQUIRED PATHS "${LOG_PREFIX}" NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH)
find_package(spdlog 1.10.0 EXACT CONFIG REQUIRED PATHS "${LOG_PREFIX}" NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH)
add_executable(kodi-wiiu-postproc-wrapper-gate source/main.cpp
    ../kodi-cpu-service-gate/source/wiiu_cpu_info.cpp
    "${KODI_SOURCE}/xbmc/utils/CPUInfo.cpp"
    "${KODI_STAGE}/kodi_postproc_original.cpp"
    ../kodi-clog-gate/source/wiiu_platform_log_chunked.cpp
    "${KODI_STAGE}/kodi_original_buffer.cpp"
    "${KODI_STAGE}/kodi_recursive_mutex.cpp"
    "${KODI_STAGE}/kodi_clog_original.cpp")
target_compile_features(kodi-wiiu-postproc-wrapper-gate PRIVATE c_std_11 cxx_std_17)
set_target_properties(kodi-wiiu-postproc-wrapper-gate PROPERTIES CXX_STANDARD 17 CXX_STANDARD_REQUIRED YES CXX_EXTENSIONS OFF)
target_compile_definitions(kodi-wiiu-postproc-wrapper-gate PRIVATE TARGET_POSIX)
target_compile_options(kodi-wiiu-postproc-wrapper-gate PRIVATE -Wall -Wextra -Werror -Wno-unused-parameter -ffunction-sections -fdata-sections)
target_include_directories(kodi-wiiu-postproc-wrapper-gate SYSTEM PRIVATE "${FFMPEG_PREFIX}/include")
target_include_directories(kodi-wiiu-postproc-wrapper-gate PRIVATE
    "${KODI_STAGE}" "${KODI_SOURCE}/xbmc" "${KODI_SOURCE}/xbmc/platform/posix/threads"
    "${CMAKE_CURRENT_SOURCE_DIR}/../ffmpeg-gate/source"
    "${CMAKE_CURRENT_SOURCE_DIR}/../h264-gate/source"
    "${CMAKE_CURRENT_SOURCE_DIR}/../ffcodec-avcc-gate/source"
    "${CMAKE_CURRENT_SOURCE_DIR}/../ffcodec-mp4-gate/source")
target_link_libraries(kodi-wiiu-postproc-wrapper-gate PRIVATE
    "${FFMPEG_PREFIX}/lib/libpostproc.a"
    "${FFMPEG_PREFIX}/lib/libavutil.a" spdlog::spdlog fmt::fmt m wut)
target_link_options(kodi-wiiu-postproc-wrapper-gate PRIVATE "-Wl,--gc-sections,-Map,${CMAKE_BINARY_DIR}/kodi-postproc-gate.map")
wut_create_rpx(kodi-wiiu-postproc-wrapper-gate)
wut_create_wuhb(kodi-wiiu-postproc-wrapper-gate NAME "Kodi Wii U Original CDVDVideoPPFFmpeg Gate" SHORTNAME "Kodi Original Postproc" AUTHOR "Kodi-WiiU contributors"
    OUTPUT "${CMAKE_BINARY_DIR}/kodi-wiiu-postproc-wrapper-gate.wuhb")
get_target_property(gate_rpx kodi-wiiu-postproc-wrapper-gate WUT_RPL)
file(GENERATE OUTPUT "${CMAKE_BINARY_DIR}/gate-files.txt"
    CONTENT "$<TARGET_FILE:kodi-wiiu-postproc-wrapper-gate>\n${gate_rpx}\n${CMAKE_BINARY_DIR}/kodi-wiiu-postproc-wrapper-gate.wuhb\n")
