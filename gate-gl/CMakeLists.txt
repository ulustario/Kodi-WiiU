cmake_minimum_required(VERSION 3.13)
project(kodi_wiiu_gl_gate LANGUAGES C CXX)
if(NOT CAFEOS OR NOT CMAKE_CROSSCOMPILING)
    message(FATAL_ERROR "Usare il toolchain ufficiale WiiU.cmake di devkitPro")
endif()
find_package(Python3 REQUIRED COMPONENTS Interpreter)
find_package(Git REQUIRED)
set(KODI_ROOT "" CACHE PATH "Kodi 21.3 al pin")
set(GX2GL_ROOT "" CACHE PATH "gx2gl al pin")
set(GX2GL_CAFEGLSL_ROOT "" CACHE PATH "CafeGLSL al pin, compilato staticamente")
function(require_pin path pin)
    execute_process(COMMAND "${GIT_EXECUTABLE}" -C "${path}" rev-parse HEAD
                    RESULT_VARIABLE rc OUTPUT_VARIABLE head OUTPUT_STRIP_TRAILING_WHITESPACE)
    if(NOT rc EQUAL 0 OR NOT head STREQUAL pin)
        message(FATAL_ERROR "Commit inatteso: ${path}, atteso ${pin}, trovato ${head}")
    endif()
    # I checkout usati dal gate devono conservare i sorgenti tracciati originali.
    execute_process(COMMAND "${GIT_EXECUTABLE}" -C "${path}" diff --quiet HEAD --
                    RESULT_VARIABLE rc)
    if(NOT rc EQUAL 0)
        message(FATAL_ERROR "Checkout tracciato modificato: ${path}")
    endif()
endfunction()
require_pin("${KODI_ROOT}" a3a448d26b8d560a65655dab2cd122994dc4e146)
# I due provider sono stati modificati solo nei blob diagnostici dichiarati.
execute_process(COMMAND "${Python3_EXECUTABLE}" "${CMAKE_CURRENT_SOURCE_DIR}/provider_trace.py"
                "${GX2GL_CAFEGLSL_ROOT}" "${GX2GL_ROOT}" "${CMAKE_BINARY_DIR}/provider-trace.json" --verify
                RESULT_VARIABLE rc)
if(NOT rc EQUAL 0)
    message(FATAL_ERROR "Staging diagnostico dei provider non verificato")
endif()
file(MAKE_DIRECTORY "${CMAKE_BINARY_DIR}/generated")
execute_process(COMMAND "${Python3_EXECUTABLE}" "${CMAKE_CURRENT_SOURCE_DIR}/original_shaders.py"
                "${KODI_ROOT}" "${CMAKE_BINARY_DIR}/generated/original_gui_shaders.hpp"
                "${CMAKE_BINARY_DIR}/original-gui-shaders.sha256"
                RESULT_VARIABLE rc)
if(NOT rc EQUAL 0)
    message(FATAL_ERROR "Generazione shader originali fallita")
endif()
execute_process(COMMAND "${Python3_EXECUTABLE}" "${CMAKE_CURRENT_SOURCE_DIR}/original_matrix.py"
                "${KODI_ROOT}" "${CMAKE_BINARY_DIR}/matrix-source"
                "${CMAKE_BINARY_DIR}/original-matrix.sha256"
                "${CMAKE_BINARY_DIR}/staged-matrix.sha256"
                RESULT_VARIABLE rc)
if(NOT rc EQUAL 0)
    message(FATAL_ERROR "Staging matrice originale fallito")
endif()
execute_process(COMMAND "${Python3_EXECUTABLE}" "${CMAKE_CURRENT_SOURCE_DIR}/original_graphic_context.py"
                "${KODI_ROOT}" "${CMAKE_BINARY_DIR}/graphic-context-source"
                "${CMAKE_BINARY_DIR}/original-graphic-context.sha256"
                "${CMAKE_BINARY_DIR}/staged-graphic-context.sha256"
                RESULT_VARIABLE rc)
if(NOT rc EQUAL 0)
    message(FATAL_ERROR "Staging GraphicContext originale fallito")
endif()
add_library(kodi_original_graphic_context STATIC
    "${CMAKE_BINARY_DIR}/graphic-context-source/windowing/GraphicContext.cpp"
    "${CMAKE_BINARY_DIR}/graphic-context-source/windowing/Resolution.cpp"
    "${CMAKE_BINARY_DIR}/graphic-context-source/platform/posix/threads/RecursiveMutex.cpp")
target_compile_features(kodi_original_graphic_context PUBLIC cxx_std_17)
target_compile_definitions(kodi_original_graphic_context PUBLIC TARGET_POSIX)
target_compile_options(kodi_original_graphic_context PRIVATE -Wall -Wextra -Werror -ffunction-sections -fdata-sections)
target_include_directories(kodi_original_graphic_context SYSTEM PUBLIC "${CMAKE_BINARY_DIR}/graphic-context-source")
add_subdirectory("${GX2GL_ROOT}" "${CMAKE_BINARY_DIR}/gx2gl")
add_library(kodi_original_matrix STATIC "${CMAKE_BINARY_DIR}/matrix-source/rendering/MatrixGL.cpp")
target_compile_features(kodi_original_matrix PUBLIC cxx_std_17)
target_compile_definitions(kodi_original_matrix PUBLIC HAS_GL TARGET_WIIU)
target_compile_options(kodi_original_matrix PRIVATE -Wall -Wextra -Werror -ffunction-sections -fdata-sections)
target_include_directories(kodi_original_matrix PUBLIC "${CMAKE_BINARY_DIR}/matrix-source" "${GX2GL_ROOT}/include")
execute_process(COMMAND "${Python3_EXECUTABLE}" "${CMAKE_CURRENT_SOURCE_DIR}/original_shader_class.py"
                "${KODI_ROOT}" "${CMAKE_BINARY_DIR}/shader-class-source"
                "${CMAKE_BINARY_DIR}/original-shader-class.sha256"
                "${CMAKE_BINARY_DIR}/staged-shader-class.sha256"
                RESULT_VARIABLE rc)
if(NOT rc EQUAL 0)
    message(FATAL_ERROR "Staging Shader originale fallito")
endif()
add_library(kodi_original_shader_class STATIC
    "${CMAKE_BINARY_DIR}/shader-class-source/guilib/Shader.cpp"
    source/shader_platform.cpp)
target_compile_features(kodi_original_shader_class PUBLIC cxx_std_17)
target_compile_definitions(kodi_original_shader_class PUBLIC HAS_GL TARGET_WIIU)
target_compile_options(kodi_original_shader_class PRIVATE -Wall -Wextra -Werror -ffunction-sections -fdata-sections)
target_include_directories(kodi_original_shader_class PUBLIC
    "${CMAKE_BINARY_DIR}/shader-class-source" "${CMAKE_BINARY_DIR}/matrix-source"
    "${GX2GL_ROOT}/include" "${CMAKE_CURRENT_SOURCE_DIR}/source")
execute_process(COMMAND "${Python3_EXECUTABLE}" "${CMAKE_CURRENT_SOURCE_DIR}/original_real_shader.py"
                "${KODI_ROOT}" "${CMAKE_BINARY_DIR}/real-shader-source"
                "${CMAKE_BINARY_DIR}/original-real-shader.sha256"
                "${CMAKE_BINARY_DIR}/staged-real-shader.sha256"
                RESULT_VARIABLE rc)
if(NOT rc EQUAL 0)
    message(FATAL_ERROR "Staging CGLShader originale fallito")
endif()
add_library(kodi_original_real_shader STATIC
    "${CMAKE_BINARY_DIR}/real-shader-source/rendering/gl/GLShader.cpp"
    source/real_shader_platform.cpp
    source/real_shader_probe.cpp)
target_compile_features(kodi_original_real_shader PUBLIC cxx_std_17)
target_compile_options(kodi_original_real_shader PRIVATE -Wall -Wextra -Werror -ffunction-sections -fdata-sections)
target_include_directories(kodi_original_real_shader PUBLIC
    "${CMAKE_BINARY_DIR}/real-shader-source" "${CMAKE_CURRENT_SOURCE_DIR}/source")
target_link_libraries(kodi_original_real_shader PUBLIC kodi_original_matrix
    kodi_original_graphic_context kodi_original_shader_class gl33_gx2_core)
execute_process(COMMAND "${Python3_EXECUTABLE}" "${CMAKE_CURRENT_SOURCE_DIR}/original_texture.py"
                "${KODI_ROOT}" "${CMAKE_BINARY_DIR}/texture-source"
                "${CMAKE_BINARY_DIR}/original-texture.sha256"
                "${CMAKE_BINARY_DIR}/staged-texture.sha256"
                RESULT_VARIABLE rc)
if(NOT rc EQUAL 0)
    message(FATAL_ERROR "Staging Texture Kodi originale fallito")
endif()
add_library(kodi_original_texture STATIC
    "${CMAKE_BINARY_DIR}/texture-source/guilib/Texture.cpp"
    "${CMAKE_BINARY_DIR}/texture-source/guilib/TextureGL.cpp"
    "${CMAKE_BINARY_DIR}/texture-source/platform/linux/MemUtils.cpp"
    "${CMAKE_BINARY_DIR}/texture-source/guilib/GUITextureGL.cpp"
    "${CMAKE_BINARY_DIR}/texture-source/utils/GLUtils.cpp"
    source/texture_platform.cpp source/texture_probe.cpp)
target_compile_features(kodi_original_texture PUBLIC cxx_std_17)
target_compile_options(kodi_original_texture PRIVATE -Wall -Wextra -Werror -ffunction-sections -fdata-sections)
target_include_directories(kodi_original_texture PUBLIC
    "${CMAKE_BINARY_DIR}/texture-source" "${CMAKE_CURRENT_SOURCE_DIR}/source")
target_link_libraries(kodi_original_texture PUBLIC kodi_original_real_shader)
execute_process(COMMAND "${Python3_EXECUTABLE}" "${CMAKE_CURRENT_SOURCE_DIR}/original_gui_batch.py"
                "${KODI_ROOT}" "${CMAKE_BINARY_DIR}/gui-batch-source"
                "${CMAKE_BINARY_DIR}/original-gui-batch.sha256"
                "${CMAKE_BINARY_DIR}/staged-gui-batch.sha256"
                RESULT_VARIABLE rc)
if(NOT rc EQUAL 0)
    message(FATAL_ERROR "Staging CGUITextureGL batch originale fallito")
endif()
add_library(kodi_original_gui_batch STATIC
    "${CMAKE_BINARY_DIR}/gui-batch-source/guilib/TextureManager.cpp"
    "${CMAKE_BINARY_DIR}/gui-batch-source/guilib/GUITexture.cpp"
    "${CMAKE_BINARY_DIR}/gui-batch-source/guilib/GUITextureGL.cpp"
    "${CMAKE_BINARY_DIR}/gui-batch-source/windowing/GraphicContext.cpp"
    source/gui_batch_probe.cpp source/gui_render_probe.cpp)
target_compile_features(kodi_original_gui_batch PUBLIC cxx_std_17)
target_compile_definitions(kodi_original_gui_batch PUBLIC KODI_GUI_BATCH_GATE)
target_compile_options(kodi_original_gui_batch PRIVATE -Wall -Wextra -Werror -ffunction-sections -fdata-sections)
target_include_directories(kodi_original_gui_batch PUBLIC
    "${CMAKE_BINARY_DIR}/gui-batch-source" "${CMAKE_CURRENT_SOURCE_DIR}/source")
target_link_libraries(kodi_original_gui_batch PUBLIC kodi_original_texture)
add_executable(kodi-wiiu-gl-gate source/main.cpp)
target_compile_features(kodi-wiiu-gl-gate PRIVATE cxx_std_17)
target_compile_options(kodi-wiiu-gl-gate PRIVATE -Wall -Wextra -Werror)
target_include_directories(kodi-wiiu-gl-gate PRIVATE "${CMAKE_BINARY_DIR}/generated")
target_link_libraries(kodi-wiiu-gl-gate PRIVATE kodi_original_matrix kodi_original_graphic_context kodi_original_shader_class kodi_original_real_shader kodi_original_texture kodi_original_gui_batch gl33_gx2_core wut m)
include(local-bundle/bundle_native.cmake)
include(gui-manager-local/manager_native.cmake)
include(gui-control-local/control_native.cmake)
include(gui-image-local/image_native.cmake)
target_link_options(kodi-wiiu-gl-gate PRIVATE "-Wl,-Map,${CMAKE_BINARY_DIR}/gl-gate.map")
wut_create_rpx(kodi-wiiu-gl-gate)
wut_create_wuhb(kodi-wiiu-gl-gate
    NAME "Kodi Wii U GL compatibility" SHORTNAME "Kodi GL Gate" AUTHOR "Kodi-WiiU contributors"
    OUTPUT "${CMAKE_BINARY_DIR}/kodi-wiiu-gl-gate.wuhb")
get_target_property(gate_rpx kodi-wiiu-gl-gate WUT_RPL)
file(GENERATE OUTPUT "${CMAKE_BINARY_DIR}/gl-gate-files.txt"
    CONTENT "$<TARGET_FILE:kodi-wiiu-gl-gate>\n${gate_rpx}\n${CMAKE_BINARY_DIR}/kodi-wiiu-gl-gate.wuhb\n")
