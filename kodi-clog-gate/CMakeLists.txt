cmake_minimum_required(VERSION 3.13)
project(kodi_wiiu_clog_gate LANGUAGES CXX)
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
add_executable(kodi-wiiu-clog-gate source/main.cpp source/previous_platform.cpp
    ../kodi-platform-log-gate/source/wiiu_platform_log.cpp
    "${KODI_STAGE}/kodi_clog_original.cpp")
target_compile_features(kodi-wiiu-clog-gate PRIVATE cxx_std_17)
# Il core Kodi/fmt 9 usa stringhe runtime in C++17; il default del GCC recente e' C++23.
set_target_properties(kodi-wiiu-clog-gate PROPERTIES CXX_STANDARD 17 CXX_STANDARD_REQUIRED YES CXX_EXTENSIONS OFF)
target_compile_options(kodi-wiiu-clog-gate PRIVATE -Wall -Wextra -Werror -ffunction-sections -fdata-sections)
target_include_directories(kodi-wiiu-clog-gate PRIVATE "${KODI_SOURCE}/xbmc" "${KODI_STAGE}")
target_link_libraries(kodi-wiiu-clog-gate PRIVATE spdlog::spdlog fmt::fmt wut)
target_link_options(kodi-wiiu-clog-gate PRIVATE "-Wl,--gc-sections,-Map,${CMAKE_BINARY_DIR}/kodi-clog-gate.map")
wut_create_rpx(kodi-wiiu-clog-gate)
wut_create_wuhb(kodi-wiiu-clog-gate NAME "Kodi Wii U Original CLog Gate" SHORTNAME "Kodi CLog Gate" AUTHOR "Kodi-WiiU contributors"
    OUTPUT "${CMAKE_BINARY_DIR}/kodi-wiiu-clog-gate.wuhb")
get_target_property(gate_rpx kodi-wiiu-clog-gate WUT_RPL)
file(GENERATE OUTPUT "${CMAKE_BINARY_DIR}/gate-files.txt"
    CONTENT "$<TARGET_FILE:kodi-wiiu-clog-gate>\n${gate_rpx}\n${CMAKE_BINARY_DIR}/kodi-wiiu-clog-gate.wuhb\n")
