cmake_minimum_required(VERSION 3.13)
project(kodi_wiiu_vpad_touch_gate LANGUAGES CXX)
if(NOT CAFEOS OR NOT CMAKE_CROSSCOMPILING)
 message(FATAL_ERROR "Usare WiiU.cmake ufficiale")
endif()
foreach(v LOG_PREFIX KODI_SOURCE KODI_STAGE TOUCH_STAGE CRITICAL_STAGE INPUT_STAGE)
 if(NOT DEFINED ${v})
  message(FATAL_ERROR "Manca ${v}")
 endif()
endforeach()
find_package(fmt 9.1.0 EXACT CONFIG REQUIRED PATHS "${LOG_PREFIX}" NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH)
find_package(spdlog 1.10.0 EXACT CONFIG REQUIRED PATHS "${LOG_PREFIX}" NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH)
set(G "${TOUCH_STAGE}/input/touch/generic")
add_executable(kodi-wiiu-vpad-touch-gate source/main.cpp source/bridge.cpp source/touch_dispatch.cpp source/vpad_source.cpp
 "../kodi-clog-gate/source/wiiu_platform_log_chunked.cpp"
 "${KODI_STAGE}/kodi_clog_original.cpp" "${INPUT_STAGE}/GUIMessage-native.cpp"
 "${G}/GenericTouchActionHandler.cpp" "${G}/GenericTouchInputHandler.cpp"
 "${G}/GenericTouchSwipeDetector.cpp" "${G}/GenericTouchPinchDetector.cpp" "${G}/GenericTouchRotateDetector.cpp"
 "${TOUCH_STAGE}/input/touch/ITouchInputHandling.cpp" "${TOUCH_STAGE}/utils/Vector.cpp")
set_target_properties(kodi-wiiu-vpad-touch-gate PROPERTIES CXX_STANDARD 17 CXX_STANDARD_REQUIRED YES CXX_EXTENSIONS OFF)
target_compile_definitions(kodi-wiiu-vpad-touch-gate PRIVATE TARGET_POSIX)
# I callback/parametri non utilizzati appartengono alle interfacce touch originali.
target_compile_options(kodi-wiiu-vpad-touch-gate PRIVATE -Wall -Wextra -Werror -Wno-unused-parameter -ffunction-sections -fdata-sections)
target_include_directories(kodi-wiiu-vpad-touch-gate PRIVATE "${CMAKE_CURRENT_SOURCE_DIR}/source" "${TOUCH_STAGE}" "${TOUCH_STAGE}/guilib" "${G}" "${CRITICAL_STAGE}" "${KODI_STAGE}" "${KODI_SOURCE}/xbmc" "${CMAKE_CURRENT_SOURCE_DIR}/../gate0/source")
target_link_libraries(kodi-wiiu-vpad-touch-gate PRIVATE spdlog::spdlog fmt::fmt wut m)
target_link_options(kodi-wiiu-vpad-touch-gate PRIVATE "-Wl,--gc-sections,-Map,${CMAKE_BINARY_DIR}/gate.map")
wut_create_rpx(kodi-wiiu-vpad-touch-gate)
wut_create_wuhb(kodi-wiiu-vpad-touch-gate NAME "Kodi Wii U Original VPAD Touch Gate" SHORTNAME "Kodi Touch Gate" AUTHOR "Kodi-WiiU contributors" OUTPUT "${CMAKE_BINARY_DIR}/kodi-wiiu-vpad-touch-gate.wuhb")
get_target_property(gate_rpx kodi-wiiu-vpad-touch-gate WUT_RPL)
file(GENERATE OUTPUT "${CMAKE_BINARY_DIR}/gate-files.txt" CONTENT "$<TARGET_FILE:kodi-wiiu-vpad-touch-gate>\n${gate_rpx}\n${CMAKE_BINARY_DIR}/kodi-wiiu-vpad-touch-gate.wuhb\n")
