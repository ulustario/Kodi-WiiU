# SPDX-License-Identifier: GPL-2.0-or-later
# Include only from a diagnostic build after original video shader generation.
function(kodi_add_uniform_stress_gate source_dir generated_dir)
 if(NOT TARGET gl33_gx2_core OR NOT EXISTS "${generated_dir}/original_video_shaders.hpp")
  message(FATAL_ERROR "Mancano provider GX2GL o shader originali verificati")
 endif()
 set(target kodi-uniform-stress)
 add_executable("${target}" EXCLUDE_FROM_ALL "${source_dir}/source/main.cpp")
 set_target_properties("${target}" PROPERTIES CXX_STANDARD 17 CXX_STANDARD_REQUIRED YES CXX_EXTENSIONS OFF)
 target_compile_definitions("${target}" PRIVATE TARGET_POSIX)
 target_compile_options("${target}" PRIVATE -Wall -Wextra -Werror -ffunction-sections -fdata-sections)
 target_include_directories("${target}" PRIVATE "${generated_dir}")
 target_link_libraries("${target}" PRIVATE gl33_gx2_core wut m)
 target_link_options("${target}" PRIVATE "-Wl,--gc-sections,-Map,${CMAKE_BINARY_DIR}/${target}.map")
 wut_create_rpx("${target}")
 get_target_property(rpx "${target}" WUT_RPL)
 file(GENERATE OUTPUT "${CMAKE_BINARY_DIR}/uniform-stress-files.txt"
  CONTENT "$<TARGET_FILE:${target}>\n${rpx}\n")
endfunction()
