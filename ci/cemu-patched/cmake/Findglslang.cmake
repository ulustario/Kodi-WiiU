# Ubuntu Noble glslang 15.1 esporta glslang::glslang, ma Cemu 2.6
# per >=15 usa glslang non qualificato. Il nome bare perde le librerie
# transitive del target statico (SPIRV-Tools-opt -> SPIRV-Tools-static).
# Risoluzione tramite veri config CMake dei pacchetti sistema.
find_package(SPIRV-Tools CONFIG REQUIRED)
find_package(SPIRV-Tools-opt CONFIG REQUIRED)
find_package(SPIRV-Tools-link CONFIG REQUIRED)
if(NOT TARGET SPIRV-Tools AND TARGET SPIRV-Tools-static)
    add_library(SPIRV-Tools ALIAS SPIRV-Tools-static)
endif()
find_package(glslang CONFIG REQUIRED)
if(NOT TARGET glslang::glslang OR NOT TARGET SPIRV-Tools-opt OR NOT TARGET SPIRV-Tools-static)
    message(FATAL_ERROR "Target reali glslang/SPIRV-Tools richiesti")
endif()
if(NOT TARGET glslang)
    add_library(glslang ALIAS glslang::glslang)
endif()
