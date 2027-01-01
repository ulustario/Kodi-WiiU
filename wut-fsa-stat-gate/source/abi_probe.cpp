// Actual installed native headers, no host layout substitution.
#include <coreinit/filesystem.h>
#include <sys/stat.h>
#include <cstddef>
#include <cstdint>
#include <limits>
static_assert(sizeof(FSStat)==0x64 && offsetof(FSStat,size)==0x10 && offsetof(FSStat,allocSize)==0x14,"actual FSA stat layout");
static_assert(sizeof(((struct stat*)nullptr)->st_size)==8,"actual stat size64");
static_assert(std::numeric_limits<decltype(((struct stat*)nullptr)->st_blocks)>::max()>=8388608,"block estimate range");
