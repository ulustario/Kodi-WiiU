cmake_minimum_required(VERSION 3.13)
project(kodi_wiiu_control_core_gate LANGUAGES CXX)
if(NOT CAFEOS OR NOT CMAKE_CROSSCOMPILING)
 message(FATAL_ERROR "Usare WiiU.cmake ufficiale")
endif()
foreach(v LOG_PREFIX KODI_SOURCE INPUT_STAGE ACTION_STAGE CONTROL_STAGE VISIBLE_STAGE LOG_STAGE GRAPHIC_STAGE)
 if(NOT DEFINED ${v})
  message(FATAL_ERROR "Manca ${v}")
 endif()
endforeach()
find_package(fmt 9.1.0 EXACT CONFIG REQUIRED PATHS "${LOG_PREFIX}" NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH)
find_package(spdlog 1.10.0 EXACT CONFIG REQUIRED PATHS "${LOG_PREFIX}" NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH)
add_executable(kodi-wiiu-control-core-gate source/main.cpp source/control_boundary.cpp
 "../kodi-gui-action-gate/source/gui_action_dispatch.cpp"
 "../kodi-clog-gate/source/wiiu_platform_log_chunked.cpp"
 "${CONTROL_STAGE}/GUIControl-original.cpp" "${CONTROL_STAGE}/GUIInfoBool-original.cpp"
 "${CONTROL_STAGE}/GUIInfoColor-original.cpp" "${CONTROL_STAGE}/animation-condition-original.cpp"
 "${ACTION_STAGE}/GUIAction-native.cpp" "${ACTION_STAGE}/integer_original.cpp"
 "${INPUT_STAGE}/GUIMessage-native.cpp" "${INPUT_STAGE}/ActionTranslator-native.cpp" "${INPUT_STAGE}/action-string-utils.cpp"
 "${LOG_STAGE}/kodi_clog_original.cpp" "${VISIBLE_STAGE}/visible_original.cpp" "${VISIBLE_STAGE}/color_original.cpp"
 "${KODI_SOURCE}/xbmc/interfaces/info/InfoBool.cpp" "${KODI_SOURCE}/xbmc/input/actions/Action.cpp" "${KODI_SOURCE}/xbmc/input/keyboard/Key.cpp")
set_target_properties(kodi-wiiu-control-core-gate PROPERTIES CXX_STANDARD 17 CXX_STANDARD_REQUIRED YES CXX_EXTENSIONS OFF)
target_compile_definitions(kodi-wiiu-control-core-gate PRIVATE TARGET_POSIX)
target_compile_options(kodi-wiiu-control-core-gate PRIVATE -Wall -Wextra -Werror -Wno-unused-parameter -ffunction-sections -fdata-sections)
target_include_directories(kodi-wiiu-control-core-gate PRIVATE "${CMAKE_CURRENT_SOURCE_DIR}/source" "${CONTROL_STAGE}" "${LOG_STAGE}" "${GRAPHIC_STAGE}" "${CMAKE_CURRENT_SOURCE_DIR}/../kodi-gui-action-gate/source" "${KODI_SOURCE}/xbmc" "${KODI_SOURCE}/xbmc/input/actions" "${KODI_SOURCE}/xbmc/guilib")
target_link_libraries(kodi-wiiu-control-core-gate PRIVATE spdlog::spdlog fmt::fmt wut m)
target_link_options(kodi-wiiu-control-core-gate PRIVATE "-Wl,--gc-sections,-Map,${CMAKE_BINARY_DIR}/gate.map")
wut_create_rpx(kodi-wiiu-control-core-gate)
wut_create_wuhb(kodi-wiiu-control-core-gate NAME "Kodi Wii U Original Control Core Gate" SHORTNAME "Kodi Control Gate" AUTHOR "Kodi-WiiU contributors" OUTPUT "${CMAKE_BINARY_DIR}/kodi-wiiu-control-core-gate.wuhb")
get_target_property(gate_rpx kodi-wiiu-control-core-gate WUT_RPL)
file(GENERATE OUTPUT "${CMAKE_BINARY_DIR}/gate-files.txt" CONTENT "$<TARGET_FILE:kodi-wiiu-control-core-gate>\n${gate_rpx}\n${CMAKE_BINARY_DIR}/kodi-wiiu-control-core-gate.wuhb\n")
