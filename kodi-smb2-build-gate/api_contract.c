// SPDX-License-Identifier: GPL-2.0-or-later
// Solo contratto di compilazione; nessuna inizializzazione o chiamata SMB.
#include <stdint.h>
#include <stddef.h>
#include <sys/types.h>
#include <smb2/smb2.h>
#include <smb2/libsmb2.h>
#define MATCH(name, type) _Static_assert(__builtin_types_compatible_p(__typeof__(&name), type), #name)
typedef int (*open_fn)(struct smb2_context*,const char*,int,smb2_command_cb,void*);
typedef int (*read_fn)(struct smb2_context*,struct smb2fh*,uint8_t*,uint32_t,smb2_command_cb,void*);
typedef int (*pread_fn)(struct smb2_context*,struct smb2fh*,uint8_t*,uint32_t,uint64_t,smb2_command_cb,void*);
typedef int64_t (*seek_fn)(struct smb2_context*,struct smb2fh*,int64_t,int,uint64_t*);
typedef int (*stat_fn)(struct smb2_context*,const char*,struct smb2_stat_64*,smb2_command_cb,void*);
typedef int (*opendir_fn)(struct smb2_context*,const char*,smb2_command_cb,void*);
typedef struct smb2dirent* (*readdir_fn)(struct smb2_context*,struct smb2dir*);
typedef void (*closedir_fn)(struct smb2_context*,struct smb2dir*);
typedef int (*close_fn)(struct smb2_context*,struct smb2fh*,smb2_command_cb,void*);
typedef int (*share_enum_fn)(struct smb2_context*,enum smb2_share_info_level,smb2_command_cb,void*);
MATCH(smb2_open_async,open_fn);
MATCH(smb2_read_async,read_fn);
MATCH(smb2_pread_async,pread_fn);
MATCH(smb2_lseek,seek_fn);
MATCH(smb2_stat_async,stat_fn);
MATCH(smb2_opendir_async,opendir_fn);
MATCH(smb2_readdir,readdir_fn);
MATCH(smb2_closedir,closedir_fn);
MATCH(smb2_close_async,close_fn);
MATCH(smb2_share_enum_async,share_enum_fn);
_Static_assert(sizeof(((struct smb2_stat_64*)0)->smb2_size)==8,"dimensione file a 64 bit");
_Static_assert(SMB2_VERSION_0202==0x0202&&SMB2_VERSION_0210==0x0210,"dialetti SMB2");
_Static_assert(SMB2_VERSION_0300==0x0300&&SMB2_VERSION_0302==0x0302&&SMB2_VERSION_0311==0x0311,"dialetti SMB3");
#if defined(__WIIU__)
_Static_assert(sizeof(void*)==4&&__BYTE_ORDER__==__ORDER_BIG_ENDIAN__,"PPC32 big endian");
#endif
// Oggetto di compilazione riconoscibile; non contiene codice di rete.
const unsigned kodi_smb2_readonly_api_contract=7;
