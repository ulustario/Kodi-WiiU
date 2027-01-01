# SPDX-License-Identifier: GPL-2.0-or-later
cmake_minimum_required(VERSION 3.13)
project(kodi_wiiu_font_render LANGUAGES C CXX)
if(NOT CAFEOS OR NOT CMAKE_CROSSCOMPILING)
 message(FATAL_ERROR "Usare WiiU.cmake ufficiale")
endif()
find_package(Python3 REQUIRED COMPONENTS Interpreter)
find_package(Threads REQUIRED)
get_filename_component(REPO "${CMAKE_CURRENT_SOURCE_DIR}/.." ABSOLUTE)
set(GL "${REPO}/gate-gl")
foreach(v KODI_ROOT GX2GL_ROOT GX2GL_CAFEGLSL_ROOT FONT_PREFIX)
 if(NOT DEFINED ${v})
  message(FATAL_ERROR "Manca ${v}")
 endif()
endforeach()
# Stage only the exact existing independent GL/texture/graphics implementations.
function(run_stage script)
 execute_process(COMMAND "${Python3_EXECUTABLE}" -B "${script}" ${ARGN} RESULT_VARIABLE rc)
 if(NOT rc EQUAL 0)
  message(FATAL_ERROR "Staging failed: ${script}")
 endif()
endfunction()
run_stage("${GL}/provider_trace.py" "${GX2GL_CAFEGLSL_ROOT}" "${GX2GL_ROOT}" "${CMAKE_BINARY_DIR}/provider-trace.json" --verify)
foreach(pair "original_graphic_context;graphic-context" "original_matrix;matrix" "original_shader_class;shader-class" "original_real_shader;real-shader" "original_texture;texture")
 list(GET pair 0 script)
 list(GET pair 1 name)
 run_stage("${GL}/${script}.py" "${KODI_ROOT}" "${CMAKE_BINARY_DIR}/${name}-source" "${CMAKE_BINARY_DIR}/original-${name}.sha256" "${CMAKE_BINARY_DIR}/staged-${name}.sha256")
endforeach()
set(FONT_STAGE "${CMAKE_BINARY_DIR}/font-source")
set(LOG_STAGE "${CMAKE_BINARY_DIR}/log-source")
run_stage("${REPO}/kodi-font-render-stage/stage_font_gl.py" "${KODI_ROOT}" "${FONT_STAGE}")
run_stage("${CMAKE_CURRENT_SOURCE_DIR}/stage_base.py" "${KODI_ROOT}" "${FONT_STAGE}")
run_stage("${REPO}/kodi-clog-gate/stage_clog.py" "${KODI_ROOT}" "${LOG_STAGE}")
set(LOG_PREFIX "${REPO}/build/kodi-platform-log-prefix")
find_package(fmt 9.1.0 EXACT CONFIG REQUIRED PATHS "${LOG_PREFIX}" NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH)
find_package(spdlog 1.10.0 EXACT CONFIG REQUIRED PATHS "${LOG_PREFIX}" NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH)
add_subdirectory("${GX2GL_ROOT}" "${CMAKE_BINARY_DIR}/gx2gl" EXCLUDE_FROM_ALL)
add_executable(kodi-font-render source/main.cpp source/font_base_platform.cpp
 "${REPO}/kodi-font-render-stage/source/font_gl_platform.cpp"
 "${FONT_STAGE}/guilib/GUIFontTTF.cpp" "${FONT_STAGE}/guilib/GUIFontTTFGL.cpp"
 "${FONT_STAGE}/guilib/GUIFontCache.cpp"
 "${CMAKE_BINARY_DIR}/graphic-context-source/windowing/GraphicContext.cpp"
 "${CMAKE_BINARY_DIR}/graphic-context-source/windowing/Resolution.cpp"
 "${CMAKE_BINARY_DIR}/graphic-context-source/platform/posix/threads/RecursiveMutex.cpp"
 "${CMAKE_BINARY_DIR}/matrix-source/rendering/MatrixGL.cpp"
 "${CMAKE_BINARY_DIR}/shader-class-source/guilib/Shader.cpp"
 "${GL}/source/shader_platform.cpp"
 "${CMAKE_BINARY_DIR}/real-shader-source/rendering/gl/GLShader.cpp"
 "${GL}/source/real_shader_platform.cpp"
 "${CMAKE_BINARY_DIR}/texture-source/guilib/Texture.cpp"
 "${CMAKE_BINARY_DIR}/texture-source/guilib/TextureGL.cpp"
 "${CMAKE_BINARY_DIR}/texture-source/platform/linux/MemUtils.cpp"
 "${CMAKE_BINARY_DIR}/texture-source/utils/GLUtils.cpp"
 "${GL}/source/texture_platform.cpp"
 "${LOG_STAGE}/kodi_clog_original.cpp"
 "${REPO}/kodi-clog-gate/source/wiiu_platform_log_chunked.cpp")
set_target_properties(kodi-font-render PROPERTIES CXX_STANDARD 17 CXX_STANDARD_REQUIRED YES CXX_EXTENSIONS OFF)
target_compile_definitions(kodi-font-render PRIVATE HAS_GL TARGET_WIIU TARGET_POSIX)
target_compile_options(kodi-font-render PRIVATE -Wall -Wextra -Werror -Wno-unused-parameter -ffunction-sections -fdata-sections)
target_include_directories(kodi-font-render BEFORE PRIVATE
 "${FONT_STAGE}" "${CMAKE_CURRENT_SOURCE_DIR}/source" "${REPO}/kodi-font-render-stage/source"
 "${LOG_STAGE}" "${CMAKE_BINARY_DIR}/graphic-context-source"
 "${CMAKE_BINARY_DIR}/texture-source" "${CMAKE_BINARY_DIR}/matrix-source"
 "${CMAKE_BINARY_DIR}/shader-class-source" "${CMAKE_BINARY_DIR}/real-shader-source"
 "${GL}/source" "${GX2GL_ROOT}/include"
 "${KODI_ROOT}/xbmc")
target_include_directories(kodi-font-render SYSTEM PRIVATE "${FONT_PREFIX}/include" "${FONT_PREFIX}/include/freetype2")
target_link_libraries(kodi-font-render PRIVATE "${FONT_PREFIX}/lib/libharfbuzz.a" "${FONT_PREFIX}/lib/libfreetype.a"
 fmt::fmt spdlog::spdlog gl33_gx2_core wut Threads::Threads m)
target_link_options(kodi-font-render PRIVATE "-Wl,--gc-sections,-Map,${CMAKE_BINARY_DIR}/font-render.map")
wut_create_rpx(kodi-font-render)
get_target_property(rpx kodi-font-render WUT_RPL)
file(GENERATE OUTPUT "${CMAKE_BINARY_DIR}/native-files.txt" CONTENT "$<TARGET_FILE:kodi-font-render>\n${rpx}\n")
