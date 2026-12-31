# Adattatore per libhidapi-dev di Ubuntu Noble, che fornisce pkg-config
# invece di hidapiConfig.cmake. Usa la libreria HIDRAW reale, non uno stub.
find_package(PkgConfig REQUIRED)
pkg_check_modules(hidapi REQUIRED IMPORTED_TARGET GLOBAL hidapi-hidraw)
if(NOT TARGET hidapi::hidapi)
    add_library(hidapi::hidapi ALIAS PkgConfig::hidapi)
endif()
include(FindPackageHandleStandardArgs)
find_package_handle_standard_args(hidapi
    REQUIRED_VARS hidapi_LINK_LIBRARIES hidapi_FOUND
    VERSION_VAR hidapi_VERSION)
