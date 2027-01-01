cmake_minimum_required(VERSION 3.13)
project(kodi_wiiu_original_datacache_gate LANGUAGES CXX)
if(NOT CAFEOS OR NOT CMAKE_CROSSCOMPILING)
    message(FATAL_ERROR "Usare WiiU.cmake ufficiale")
endif()
foreach(v LOG_PREFIX KODI_SOURCE KODI_STAGE)
    if(NOT DEFINED ${v})
        message(FATAL_ERROR "Manca ${v}")
    endif()
endforeach()
find_package(fmt 9.1.0 EXACT CONFIG REQUIRED PATHS "${LOG_PREFIX}" NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH)
find_package(spdlog 1.10.0 EXACT CONFIG REQUIRED PATHS "${LOG_PREFIX}" NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH)
find_package(Threads REQUIRED)
add_executable(kodi-wiiu-datacache-gate source/main.cpp
    ../kodi-clog-gate/source/wiiu_platform_log_chunked.cpp
    "${KODI_STAGE}/cores/DataCacheCore.cpp"
    "${KODI_STAGE}/kodi_clog_original.cpp")
set_target_properties(kodi-wiiu-datacache-gate PROPERTIES CXX_STANDARD 17 CXX_STANDARD_REQUIRED YES CXX_EXTENSIONS OFF)
target_compile_definitions(kodi-wiiu-datacache-gate PRIVATE TARGET_POSIX)
target_compile_options(kodi-wiiu-datacache-gate PRIVATE -Wall -Wextra -Werror -Wno-unused-parameter -ffunction-sections -fdata-sections)
target_include_directories(kodi-wiiu-datacache-gate PRIVATE "${KODI_STAGE}" "${CMAKE_CURRENT_SOURCE_DIR}/../kodi-critical-gate/source" "${KODI_SOURCE}/xbmc" "${KODI_SOURCE}/xbmc/platform/posix/threads")
target_link_libraries(kodi-wiiu-datacache-gate PRIVATE spdlog::spdlog fmt::fmt wut Threads::Threads)
target_link_options(kodi-wiiu-datacache-gate PRIVATE "-Wl,--gc-sections,-Map,${CMAKE_BINARY_DIR}/kodi-datacache-gate.map")
wut_create_rpx(kodi-wiiu-datacache-gate)
wut_create_wuhb(kodi-wiiu-datacache-gate NAME "Kodi Wii U Original DataCache Gate" SHORTNAME "Kodi DataCache Gate" AUTHOR "Kodi-WiiU contributors"
    OUTPUT "${CMAKE_BINARY_DIR}/kodi-wiiu-datacache-gate.wuhb")
get_target_property(gate_rpx kodi-wiiu-datacache-gate WUT_RPL)
file(GENERATE OUTPUT "${CMAKE_BINARY_DIR}/gate-files.txt"
    CONTENT "$<TARGET_FILE:kodi-wiiu-datacache-gate>\n${gate_rpx}\n${CMAKE_BINARY_DIR}/kodi-wiiu-datacache-gate.wuhb\n")
