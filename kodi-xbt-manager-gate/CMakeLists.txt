cmake_minimum_required(VERSION 3.13)
project(kodi_wiiu_xbt_manager_gate LANGUAGES C CXX)
if(NOT CAFEOS OR NOT CMAKE_CROSSCOMPILING)
    message(FATAL_ERROR "Usare WiiU.cmake ufficiale")
endif()
foreach(v KODI_STAGE KODI_SOURCE LOG_PREFIX LZO_PREFIX)
    if(NOT DEFINED ${v})
        message(FATAL_ERROR "Manca ${v}")
    endif()
endforeach()
find_package(fmt 9.1.0 EXACT CONFIG REQUIRED PATHS "${LOG_PREFIX}" NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH)
find_package(spdlog 1.10.0 EXACT CONFIG REQUIRED PATHS "${LOG_PREFIX}" NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH)
add_executable(kodi-wiiu-xbt-manager-gate source/main.cpp source/manager_probe.cpp
    ../kodi-xbt-gate/source/reader_probe.cpp ../kodi-xbt-unpack-gate/source/unpack_probe.cpp
    ../kodi-clog-gate/source/wiiu_platform_log_chunked.cpp
    "${KODI_STAGE}/guilib/XBTF.cpp" "${KODI_STAGE}/guilib/XBTFReader.cpp"
    "${KODI_STAGE}/guilib/TextureBundleXBT.cpp" "${KODI_STAGE}/kodi_clog_original.cpp"
    "${KODI_STAGE}/filesystem/XbtManager.cpp" "${KODI_STAGE}/URL-local.cpp"
    "${KODI_STAGE}/utils/Variant.cpp" "${KODI_STAGE}/utils/UrlOptions.cpp"
    "${KODI_STAGE}/manager-string-utils.cpp")
set_target_properties(kodi-wiiu-xbt-manager-gate PROPERTIES CXX_STANDARD 17 CXX_STANDARD_REQUIRED YES CXX_EXTENSIONS OFF)
target_compile_definitions(kodi-wiiu-xbt-manager-gate PRIVATE TARGET_POSIX WORDS_BIGENDIAN KODI_XBT_LOCAL_ONLY)
target_compile_options(kodi-wiiu-xbt-manager-gate PRIVATE -Wall -Wextra -Werror -ffunction-sections -fdata-sections)
# Due parametri lambda inutilizzati nella sorgente Variant upstream: non
# alterare il corpo originale e non disabilitare gli altri warning.
set_source_files_properties("${KODI_STAGE}/utils/Variant.cpp" PROPERTIES COMPILE_OPTIONS "-Wno-error=unused-parameter")
target_include_directories(kodi-wiiu-xbt-manager-gate PRIVATE "${KODI_STAGE}" "${KODI_SOURCE}/xbmc"
    "${LZO_PREFIX}/include" "${CMAKE_CURRENT_SOURCE_DIR}/../kodi-xbt-gate/source"
    "${CMAKE_CURRENT_SOURCE_DIR}/../kodi-xbt-unpack-gate/source"
    "${CMAKE_CURRENT_SOURCE_DIR}/../kodi-critical-gate/source")
target_link_libraries(kodi-wiiu-xbt-manager-gate PRIVATE "${LZO_PREFIX}/lib/liblzo2.a" spdlog::spdlog fmt::fmt wut)
target_link_options(kodi-wiiu-xbt-manager-gate PRIVATE "-Wl,--gc-sections,-Map,${CMAKE_BINARY_DIR}/kodi-xbt-manager-gate.map")
wut_create_rpx(kodi-wiiu-xbt-manager-gate)
get_target_property(gate_rpx kodi-wiiu-xbt-manager-gate WUT_RPL)
file(GENERATE OUTPUT "${CMAKE_BINARY_DIR}/gate-files.txt" CONTENT "$<TARGET_FILE:kodi-wiiu-xbt-manager-gate>\n${gate_rpx}\n")
