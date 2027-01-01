cmake_minimum_required(VERSION 3.13)
project(kodi_wiiu_touch_keymap_gate LANGUAGES CXX)
if(NOT CAFEOS OR NOT CMAKE_CROSSCOMPILING)
 message(FATAL_ERROR "Usare WiiU.cmake ufficiale")
endif()
foreach(v LOG_PREFIX XML_PREFIX KODI_SOURCE KODI_STAGE TOUCH_STAGE CRITICAL_STAGE INPUT_STAGE KEYMAP_STAGE)
 if(NOT DEFINED ${v})
  message(FATAL_ERROR "Manca ${v}")
 endif()
endforeach()
find_package(fmt 9.1.0 EXACT CONFIG REQUIRED PATHS "${LOG_PREFIX}" NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH)
find_package(spdlog 1.10.0 EXACT CONFIG REQUIRED PATHS "${LOG_PREFIX}" NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH)
set(G "${TOUCH_STAGE}/input/touch/generic")
add_executable(kodi-wiiu-touch-keymap-gate source/main.cpp source/route_context.cpp
 "../kodi-vpad-touch-gate/source/bridge.cpp" "../kodi-vpad-touch-gate/source/touch_dispatch.cpp"
 "../kodi-clog-gate/source/wiiu_platform_log_chunked.cpp"
 "${KODI_STAGE}/kodi_clog_original.cpp" "${INPUT_STAGE}/GUIMessage-native.cpp"
 "${INPUT_STAGE}/ActionTranslator-native.cpp" "${INPUT_STAGE}/action-string-utils.cpp"
 "${KODI_SOURCE}/xbmc/input/actions/Action.cpp" "${KODI_SOURCE}/xbmc/input/keyboard/Key.cpp"
 "${G}/GenericTouchActionHandler.cpp" "${G}/GenericTouchInputHandler.cpp"
 "${G}/GenericTouchSwipeDetector.cpp" "${G}/GenericTouchPinchDetector.cpp" "${G}/GenericTouchRotateDetector.cpp"
 "${TOUCH_STAGE}/input/touch/ITouchInputHandling.cpp" "${TOUCH_STAGE}/utils/Vector.cpp"
 "${KEYMAP_STAGE}/window_original.cpp" "${KEYMAP_STAGE}/route_original.cpp" "${KEYMAP_STAGE}/TouchTranslator-native.cpp")
set_target_properties(kodi-wiiu-touch-keymap-gate PROPERTIES CXX_STANDARD 17 CXX_STANDARD_REQUIRED YES CXX_EXTENSIONS OFF)
target_compile_definitions(kodi-wiiu-touch-keymap-gate PRIVATE TARGET_POSIX)
target_compile_options(kodi-wiiu-touch-keymap-gate PRIVATE -Wall -Wextra -Werror -Wno-unused-parameter -ffunction-sections -fdata-sections)
target_include_directories(kodi-wiiu-touch-keymap-gate PRIVATE "${CMAKE_CURRENT_SOURCE_DIR}/source" "${TOUCH_STAGE}" "${TOUCH_STAGE}/guilib" "${G}" "${CRITICAL_STAGE}" "${KODI_STAGE}" "${KODI_SOURCE}/xbmc" "${KODI_SOURCE}/xbmc/input/actions" "${KODI_SOURCE}/xbmc/input/keymaps/touch" "${CMAKE_CURRENT_SOURCE_DIR}/../gate0/source" "${CMAKE_CURRENT_SOURCE_DIR}/../kodi-vpad-touch-gate/source")
target_include_directories(kodi-wiiu-touch-keymap-gate SYSTEM PRIVATE "${XML_PREFIX}/include")
target_link_libraries(kodi-wiiu-touch-keymap-gate PRIVATE "${XML_PREFIX}/lib/libtinyxml2.a" spdlog::spdlog fmt::fmt wut m)
target_link_options(kodi-wiiu-touch-keymap-gate PRIVATE "-Wl,--gc-sections,-Map,${CMAKE_BINARY_DIR}/gate.map")
wut_create_rpx(kodi-wiiu-touch-keymap-gate)
wut_create_wuhb(kodi-wiiu-touch-keymap-gate NAME "Kodi Wii U Original Touch Keymap Gate" SHORTNAME "Kodi Keymap Gate" AUTHOR "Kodi-WiiU contributors" OUTPUT "${CMAKE_BINARY_DIR}/kodi-wiiu-touch-keymap-gate.wuhb")
get_target_property(gate_rpx kodi-wiiu-touch-keymap-gate WUT_RPL)
file(GENERATE OUTPUT "${CMAKE_BINARY_DIR}/gate-files.txt" CONTENT "$<TARGET_FILE:kodi-wiiu-touch-keymap-gate>\n${gate_rpx}\n${CMAKE_BINARY_DIR}/kodi-wiiu-touch-keymap-gate.wuhb\n")
