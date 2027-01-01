#include <kodi/AddonBase.h>
#include <kodi/c-api/addon-instance/vfs.h>
#include <cstddef>
#include <cstdint>
#include <type_traits>

using T = KodiToAddonFuncTable_VFSEntry;
using I = const AddonInstance_VFSEntry*;
using U = const VFSURL*;
using H = VFS_FILE_HANDLE;
#define CALLBACK(name, signature) static_assert(std::is_same_v<decltype(T::name), signature>)
CALLBACK(open, H(*)(I,U));
CALLBACK(open_for_write, H(*)(I,U,bool));
CALLBACK(read, ssize_t(*)(I,H,uint8_t*,size_t));
CALLBACK(write, ssize_t(*)(I,H,const uint8_t*,size_t));
CALLBACK(seek, int64_t(*)(I,H,int64_t,int));
CALLBACK(truncate, int(*)(I,H,int64_t));
CALLBACK(get_length, int64_t(*)(I,H));
CALLBACK(get_position, int64_t(*)(I,H));
CALLBACK(get_chunk_size, int(*)(I,H));
CALLBACK(io_control_get_seek_possible, bool(*)(I,H));
CALLBACK(io_control_get_cache_status, bool(*)(I,H,VFS_CACHE_STATUS_DATA*));
CALLBACK(io_control_set_cache_rate, bool(*)(I,H,uint32_t));
CALLBACK(io_control_set_retry, bool(*)(I,H,bool));
CALLBACK(stat, int(*)(I,U,STAT_STRUCTURE*));
CALLBACK(close, bool(*)(I,H));
CALLBACK(exists, bool(*)(I,U));
CALLBACK(clear_out_idle, void(*)(I));
CALLBACK(disconnect_all, void(*)(I));
CALLBACK(delete_it, bool(*)(I,U));
CALLBACK(rename, bool(*)(I,U,U));
CALLBACK(directory_exists, bool(*)(I,U));
CALLBACK(remove_directory, bool(*)(I,U));
CALLBACK(create_directory, bool(*)(I,U));
CALLBACK(get_directory, bool(*)(I,U,VFSDirEntry**,int*,VFSGetDirectoryCallbacks*));
CALLBACK(contains_files, bool(*)(I,U,VFSDirEntry**,int*,char*));
CALLBACK(free_directory, void(*)(I,VFSDirEntry*,int));
#undef CALLBACK
static_assert(std::is_standard_layout_v<T>);
static_assert(sizeof(T)==27*sizeof(void*));
static_assert(sizeof(AddonInstance_VFSEntry)==3*sizeof(void*));
static_assert(sizeof(VFSGetDirectoryCallbacks)==4*sizeof(void*));

// Valori derivati esclusivamente dai tipi ABI originali; nessun callback viene invocato.
#define OFF(m) static_cast<uint32_t>(offsetof(T,m))
extern "C" __attribute__((used,section(".vfs_layout"))) const uint32_t kodi_vfs_abi_layout[] = {
  0x56465332, sizeof(void*), sizeof(T), OFF(addonInstance), OFF(open),
  OFF(open_for_write), OFF(read), OFF(write), OFF(seek), OFF(truncate),
  OFF(get_length), OFF(get_position), OFF(get_chunk_size), OFF(io_control_get_seek_possible),
  OFF(io_control_get_cache_status), OFF(io_control_set_cache_rate), OFF(io_control_set_retry),
  OFF(stat), OFF(close), OFF(exists), OFF(clear_out_idle), OFF(disconnect_all), OFF(delete_it),
  OFF(rename), OFF(directory_exists), OFF(remove_directory), OFF(create_directory),
  OFF(get_directory), OFF(contains_files), OFF(free_directory),
  sizeof(AddonInstance_VFSEntry),
  offsetof(AddonInstance_VFSEntry,props), offsetof(AddonInstance_VFSEntry,toKodi),
  offsetof(AddonInstance_VFSEntry,toAddon),
  sizeof(VFSGetDirectoryCallbacks),
  offsetof(VFSGetDirectoryCallbacks,get_keyboard_input),
  offsetof(VFSGetDirectoryCallbacks,set_error_dialog),
  offsetof(VFSGetDirectoryCallbacks,require_authentication),
  offsetof(VFSGetDirectoryCallbacks,ctx)
};
#undef OFF

// Il macro SDK originale produce i tre export; questa classe non è una VFS.
// Esclusivamente oggetto relocabile di compilazione, non installare o chiamare.
class ATTR_DLL_LOCAL CompileOnlyAddon final : public kodi::addon::CAddonBase
{
public:
  ADDON_STATUS Create() override { return ADDON_STATUS_PERMANENT_FAILURE; }
};
ADDONCREATOR(CompileOnlyAddon);
