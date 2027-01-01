cmake_minimum_required(VERSION 3.13)
project(kodi_wiiu_local_cfile LANGUAGES C CXX)
if(NOT CAFEOS OR NOT CMAKE_CROSSCOMPILING)
  message(FATAL_ERROR "Usare WiiU.cmake ufficiale")
endif()
foreach(v LOG_PREFIX KODI_SOURCE KODI_STAGE PATCHED_STAGE HEADER_STAGE REPO)
  if(NOT DEFINED ${v})
    message(FATAL_ERROR "Manca ${v}")
  endif()
endforeach()
find_package(fmt 9.1.0 EXACT CONFIG REQUIRED PATHS "${LOG_PREFIX}" NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH)
find_package(spdlog 1.10.0 EXACT CONFIG REQUIRED PATHS "${LOG_PREFIX}" NO_DEFAULT_PATH NO_CMAKE_FIND_ROOT_PATH)
add_executable(kodi-wiiu-local-cfile main.cpp
  "${KODI_STAGE}/PosixFile.cpp" "${KODI_STAGE}/FileFactory.cpp"
  "${KODI_STAGE}/URL-local.cpp" "${KODI_STAGE}/UrlOptions-lifetime.cpp"
  "${KODI_STAGE}/StringUtils-local.cpp" "${KODI_STAGE}/IFile.cpp"
  "${KODI_STAGE}/AliasShortcutUtils.cpp" "${KODI_STAGE}/Variant.cpp"
  "${KODI_STAGE}/CFile-local.cpp" "${KODI_STAGE}/BitstreamStats.cpp"
  "${KODI_STAGE}/TimeUtils-host-clock.cpp" "${KODI_STAGE}/Exception.cpp"
  "${KODI_STAGE}/kodi_clog_original.cpp"
  "${REPO}/kodi-clog-gate/source/wiiu_platform_log_chunked.cpp"
  "${PATCHED_STAGE}/libraries/wutdevoptab/devoptab_fsa_utils.cpp"
  "${REPO}/wut-fsa-stat-gate/source/abi_probe.cpp")
set_target_properties(kodi-wiiu-local-cfile PROPERTIES CXX_STANDARD 17 CXX_STANDARD_REQUIRED YES CXX_EXTENSIONS OFF)
target_compile_definitions(kodi-wiiu-local-cfile PRIVATE TARGET_POSIX TARGET_WIIU KODI_WIIU_LOCAL_VFS_TEST KODI_WIIU_LOCAL_CFILE_TEST)
target_compile_options(kodi-wiiu-local-cfile PRIVATE -ffunction-sections -fdata-sections)
target_include_directories(kodi-wiiu-local-cfile PRIVATE "${KODI_STAGE}" "${KODI_SOURCE}/xbmc"
  "${KODI_SOURCE}/xbmc/platform/posix" "${KODI_SOURCE}/xbmc/platform/posix/filesystem"
  "${KODI_SOURCE}/xbmc/filesystem" "${KODI_SOURCE}/xbmc/utils"
  "${HEADER_STAGE}/pcre-host" "${HEADER_STAGE}/libcdio-0.80/include")
target_link_libraries(kodi-wiiu-local-cfile PRIVATE spdlog::spdlog fmt::fmt wut)
target_link_options(kodi-wiiu-local-cfile PRIVATE "-Wl,--gc-sections,-Map,${CMAKE_BINARY_DIR}/kodi-local-cfile.map")
wut_create_rpx(kodi-wiiu-local-cfile)
get_target_property(gate_rpx kodi-wiiu-local-cfile WUT_RPL)
file(GENERATE OUTPUT "${CMAKE_BINARY_DIR}/gate-files.txt" CONTENT "$<TARGET_FILE:kodi-wiiu-local-cfile>\n${gate_rpx}\n")
