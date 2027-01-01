// SPDX-License-Identifier: GPL-2.0-or-later
// ABI link probe only; never executes file operations.
#include <sys/types.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
#include <dirent.h>
#include <cstdio>
#include <cstdint>
#include <limits>

static_assert(sizeof(off_t)==8,"local file offsets must be 64-bit");
static_assert(sizeof(((struct stat*)nullptr)->st_size)==8,"stat size must be 64-bit");
static_assert(std::numeric_limits<ssize_t>::is_signed,"ssize_t must be signed");
#ifdef __WIIU__
static_assert(sizeof(void*)==4 && sizeof(size_t)==4 && sizeof(ssize_t)==4,"PPC32 ABI");
static_assert(std::numeric_limits<ssize_t>::max()==INT32_MAX,"ssize limit");
#endif

// Volatile genuine function addresses defeat optimized declaration-only tests.
#define REF(symbol) static auto volatile p_##symbol = &symbol
REF(stat); REF(fstat); REF(lseek); REF(open); REF(close); REF(read); REF(write);
REF(fsync); REF(ftruncate); REF(rename); REF(unlink); REF(opendir); REF(readdir);
REF(closedir); REF(mkdir); REF(rmdir);
int main()
{
    return !(p_stat && p_fstat && p_lseek && p_open && p_close && p_read && p_write &&
             p_fsync && p_ftruncate && p_rename && p_unlink && p_opendir && p_readdir &&
             p_closedir && p_mkdir && p_rmdir);
}
