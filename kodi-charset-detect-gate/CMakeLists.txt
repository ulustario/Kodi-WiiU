cmake_minimum_required(VERSION 3.13)
project(kodi_wiiu_charset_detect_gate LANGUAGES CXX)
if(NOT CAFEOS OR NOT CMAKE_CROSSCOMPILING)
    message(FATAL_ERROR "Usare WiiU.cmake ufficiale")
endif()
foreach(v LOG_PREFIX ICONV_PREFIX KODI_SOURCE KODI_STAGE)
    if(NOT DEFINED ${v})
        message(FATAL_ERROR "Manca ${v}")
    endif()
endforeach()
find_package(fmt 9.1.0 EXACT CONFIG REQUIRED PATHS "${LOG_PREFIX}" NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH)
find_package(spdlog 1.10.0 EXACT CONFIG REQUIRED PATHS "${LOG_PREFIX}" NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH)
add_executable(kodi-wiiu-charset-detect-gate source/main.cpp ../kodi-clog-gate/source/wiiu_platform_log_chunked.cpp
    "${KODI_STAGE}/kodi_clog_original.cpp" "${KODI_STAGE}/charset_static_original.cpp" "${KODI_STAGE}/charset_detect_original.cpp")
target_compile_features(kodi-wiiu-charset-detect-gate PRIVATE cxx_std_17)
# Il core Kodi/fmt 9 usa stringhe runtime in C++17; il default del GCC recente e' C++23.
set_target_properties(kodi-wiiu-charset-detect-gate PROPERTIES CXX_STANDARD 17 CXX_STANDARD_REQUIRED YES CXX_EXTENSIONS OFF)
target_compile_options(kodi-wiiu-charset-detect-gate PRIVATE -Wall -Wextra -Werror -ffunction-sections -fdata-sections)
# Interfaccia originale ISettingCallback.h: parametri inutilizzati nei metodi default,
# stessa eccezione mirata del gate host. Le altre warning restano errori.
set_source_files_properties(source/main.cpp "${KODI_STAGE}/charset_static_original.cpp" "${KODI_STAGE}/charset_detect_original.cpp" PROPERTIES COMPILE_OPTIONS "-Wno-unused-parameter")
target_include_directories(kodi-wiiu-charset-detect-gate PRIVATE "${KODI_STAGE}" "${KODI_SOURCE}/xbmc")
target_include_directories(kodi-wiiu-charset-detect-gate SYSTEM PRIVATE "${ICONV_PREFIX}/include")
target_link_libraries(kodi-wiiu-charset-detect-gate PRIVATE spdlog::spdlog fmt::fmt "${ICONV_PREFIX}/lib/libiconv.a" wut)
target_link_options(kodi-wiiu-charset-detect-gate PRIVATE "-Wl,--gc-sections,-Map,${CMAKE_BINARY_DIR}/kodi-charset-detect-gate.map")
wut_create_rpx(kodi-wiiu-charset-detect-gate)
wut_create_wuhb(kodi-wiiu-charset-detect-gate NAME "Kodi Wii U Original XML Charset Detection Gate" SHORTNAME "Kodi XML Charset Detection Gate" AUTHOR "Kodi-WiiU contributors"
    OUTPUT "${CMAKE_BINARY_DIR}/kodi-wiiu-charset-detect-gate.wuhb")
get_target_property(gate_rpx kodi-wiiu-charset-detect-gate WUT_RPL)
file(GENERATE OUTPUT "${CMAKE_BINARY_DIR}/gate-files.txt"
    CONTENT "$<TARGET_FILE:kodi-wiiu-charset-detect-gate>\n${gate_rpx}\n${CMAKE_BINARY_DIR}/kodi-wiiu-charset-detect-gate.wuhb\n")
