cmake_minimum_required(VERSION 3.13)
project(kodi_wiiu_settings_controls_gate LANGUAGES CXX)
if(NOT CAFEOS OR NOT CMAKE_CROSSCOMPILING)
    message(FATAL_ERROR "Usare WiiU.cmake ufficiale")
endif()
foreach(v XML_PREFIX LOG_PREFIX KODI_SOURCE KODI_STAGE)
    if(NOT DEFINED ${v})
        message(FATAL_ERROR "Manca ${v}")
    endif()
endforeach()
find_package(fmt 9.1.0 EXACT CONFIG REQUIRED PATHS "${LOG_PREFIX}" NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH)
find_package(spdlog 1.10.0 EXACT CONFIG REQUIRED PATHS "${LOG_PREFIX}" NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH)
set(names ISetting ISettingControl Setting SettingCategoryAccess SettingConditions
    SettingDependency SettingRequirement SettingSection SettingsManager SettingUpdate BooleanLogic Variant
    SettingControl SettingUtils SettingsValueXmlSerializer XBMCTinyXML
    kodi_settings_utils kodi_settings_mutex kodi_clog_original)
set(sources)
foreach(n IN LISTS names)
    list(APPEND sources "${KODI_STAGE}/${n}.cpp")
endforeach()
add_executable(kodi-wiiu-settings-controls-gate source/main.cpp ${sources}
    ../kodi-clog-gate/source/wiiu_platform_log_chunked.cpp)
set_target_properties(kodi-wiiu-settings-controls-gate PROPERTIES CXX_STANDARD 17 CXX_STANDARD_REQUIRED YES CXX_EXTENSIONS OFF)
target_compile_definitions(kodi-wiiu-settings-controls-gate PRIVATE TARGET_POSIX)
target_compile_options(kodi-wiiu-settings-controls-gate PRIVATE -Wall -Wextra -Werror -Wno-unused-parameter -ffunction-sections -fdata-sections)
target_include_directories(kodi-wiiu-settings-controls-gate PRIVATE "${KODI_STAGE}" "${KODI_SOURCE}/xbmc"
    "${KODI_SOURCE}/xbmc/settings" "${KODI_SOURCE}/xbmc/settings/lib" "${KODI_SOURCE}/xbmc/utils" "${KODI_SOURCE}/xbmc/platform/posix/threads")
target_include_directories(kodi-wiiu-settings-controls-gate SYSTEM PRIVATE "${XML_PREFIX}/include")
target_link_libraries(kodi-wiiu-settings-controls-gate PRIVATE "${XML_PREFIX}/lib/libtinyxml.a" "${XML_PREFIX}/lib/libtinyxml2.a"
    spdlog::spdlog fmt::fmt wut)
target_link_options(kodi-wiiu-settings-controls-gate PRIVATE "-Wl,--gc-sections,-Map,${CMAKE_BINARY_DIR}/kodi-settings-controls-gate.map")
wut_create_rpx(kodi-wiiu-settings-controls-gate)
wut_create_wuhb(kodi-wiiu-settings-controls-gate NAME "Kodi Wii U Original Settings Controls Gate" SHORTNAME "Kodi Settings Gate" AUTHOR "Kodi-WiiU contributors"
    OUTPUT "${CMAKE_BINARY_DIR}/kodi-wiiu-settings-controls-gate.wuhb")
get_target_property(gate_rpx kodi-wiiu-settings-controls-gate WUT_RPL)
file(GENERATE OUTPUT "${CMAKE_BINARY_DIR}/gate-files.txt"
    CONTENT "$<TARGET_FILE:kodi-wiiu-settings-controls-gate>\n${gate_rpx}\n${CMAKE_BINARY_DIR}/kodi-wiiu-settings-controls-gate.wuhb\n")
