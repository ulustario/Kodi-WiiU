# Kodi add-on C ABI compile-only boundary

The exact Kodi Omega Add-on SDK a3a448d26b8d560a65655dab2cd122994dc4e146
declares 26 C VFS callback pointers in KodiToAddonFuncTable_VFSEntry.
This checkpoint checks every callback type and compiler-emitted pointer
slot offset, table size, instance pointers and directory callback table
on host and native PPC32. The original ADDONCREATOR macro produces the
three SDK exports. The compile-only class does not implement a VFS;
Create explicitly returns permanent failure. Nothing invokes the exports
and only an ELF relocatable object is produced. No executable or RPL.

Source review: CInstanceVFS::SetAddonStruct fills the actual callback
table; CAddonDll::Create uses DllAddon dynamic resolution of ADDON_Create,
ADDON_GetTypeVersion and optional ADDON_GetTypeMinVersion. CVFSAddonCache
eagerly starts enabled VFS add-ons. The original Omega vfs.smb2
CSMBFile constructor starts network discovery; neither the original add-on
nor an enabled entry is built or instantiated here. Wii U RPL loading,
Kodi service lifecycle, real network transport and user media integration
remain unresolved. No session creation, network or credentials.
