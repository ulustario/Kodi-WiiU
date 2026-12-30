cmake_minimum_required(VERSION 3.13)
project(kodi_wiiu_gate0 LANGUAGES C)
if(NOT CAFEOS OR NOT CMAKE_CROSSCOMPILING)
    message(FATAL_ERROR "Usare il toolchain ufficiale WiiU.cmake di devkitPro")
endif()
add_executable(kodi-wiiu-gate0 source/main.c)
target_compile_features(kodi-wiiu-gate0 PRIVATE c_std_11)
target_compile_options(kodi-wiiu-gate0 PRIVATE -Wall -Wextra -Werror)
target_link_options(kodi-wiiu-gate0 PRIVATE "-Wl,-Map,${CMAKE_BINARY_DIR}/gate0.map")
wut_create_rpx(kodi-wiiu-gate0)
wut_create_wuhb(kodi-wiiu-gate0
    NAME "Kodi Wii U Gate 0" SHORTNAME "Kodi Gate 0" AUTHOR "Kodi-WiiU contributors"
    OUTPUT "${CMAKE_BINARY_DIR}/kodi-wiiu-gate0.wuhb")
get_target_property(gate0_rpx kodi-wiiu-gate0 WUT_RPL)
file(GENERATE OUTPUT "${CMAKE_BINARY_DIR}/gate0-files.txt"
    CONTENT "$<TARGET_FILE:kodi-wiiu-gate0>\n${gate0_rpx}\n${CMAKE_BINARY_DIR}/kodi-wiiu-gate0.wuhb\n")
