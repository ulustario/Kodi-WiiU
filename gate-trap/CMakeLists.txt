cmake_minimum_required(VERSION 3.13)
project(kodi_wiiu_trap_probe LANGUAGES C)
if(NOT CAFEOS OR NOT CMAKE_CROSSCOMPILING)
    message(FATAL_ERROR "Usare WiiU.cmake ufficiale di devkitPro")
endif()
# Ogni istruzione è isolata in un RPX. I casi taken non sono un PASS
# sul Cemu originale e non sono usati da Kodi.
foreach(name control tw twi tw_taken twi_taken)
    add_executable(trap-${name} source/main.c)
    target_compile_features(trap-${name} PRIVATE c_std_11)
    target_compile_options(trap-${name} PRIVATE -Wall -Wextra -Werror)
    target_compile_definitions(trap-${name} PRIVATE PROBE_${name}=1)
    wut_create_rpx(trap-${name})
    get_target_property(rpx trap-${name} WUT_RPL)
    file(GENERATE OUTPUT "${CMAKE_BINARY_DIR}/${name}-files.txt"
        CONTENT "$<TARGET_FILE:trap-${name}>\n${rpx}\n")
endforeach()
