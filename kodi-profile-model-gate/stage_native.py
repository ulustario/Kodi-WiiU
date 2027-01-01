#!/usr/bin/env python3
"""Native platform header adaptation and diagnostics only; model code unchanged."""
from pathlib import Path
import hashlib
import subprocess
import sys
src=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
pin="a3a448d26b8d560a65655dab2cd122994dc4e146"
p="xbmc/platform/posix/PlatformDefs.h"
raw=(src/p).read_bytes()
assert raw==subprocess.check_output(["git","-C",str(src),"show",pin+":"+p])
# The model and XML helper do not use Linux sysinfo. Do not invent it.
old=b"#else\n#include <sys/sysinfo.h>\n#endif"
new=b"#elif !defined(__WIIU__)\n#include <sys/sysinfo.h>\n#endif"
assert raw.count(old)==1
(out/"PlatformDefs.h").write_bytes(raw.replace(old,new))
print("original PlatformDefs.h",hashlib.sha256(raw).hexdigest(),
      "only Linux sysinfo include omitted on Wii U")
test=(Path(__file__).with_name("test.cpp")).read_text()
def replace(old,new):
    global test
    assert test.count(old)==1,old
    test=test.replace(old,new)
replace("#include <string>","#include <string>\n#include <coreinit/debug.h>\n#include <whb/proc.h>")
replace('std::fprintf(stderr,"PROFILE_BAD check=%u\\n", checks);',
        'OSReport("KODI_PROFILE_MODEL_NATIVE_BAD check=%u\\n", checks);')
replace("int main()\n{","int main()\n{\n  WHBProcInit();")
replace('std::printf("KODI_PROFILE_MODEL_HOST_PASS checks=%u original=1 memory_only=1\\n",checks);',
        'OSReport("KODI_PROFILE_MODEL_NATIVE_PASS checks=%u original=1 memory_only=1 rc=0\\n",checks);\n  WHBProcShutdown();')
(out/"test_native.cpp").write_text(test)
