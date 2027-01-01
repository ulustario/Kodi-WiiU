#!/usr/bin/env python3
"""Verify the union of two previously qualified disjoint source changes."""
import hashlib,sys
from pathlib import Path
CI=Path(__file__).resolve().parents[1]
PINS={
 CI/"cemu-readback-views-experiment/apply_readback_views_patch.py":"b1c157ae487a80fd8a1b499e1c475b5cf2fb0a37",
 CI/"cemu-readback-views-experiment/check_readback_views_logic.py":"747d80427ad92fa84b1124847142eb43c2437f47",
 CI/"cemu-readback-views-experiment/verify_views_package.py":"77947fbfae31f00306c3b3d1250b29aae1b08262",
 CI/"cemu-readback-views-experiment/run_app.py":"d88d1eaa9866e3baf5b23ae4e84024982f5a2d13",
 CI/"cemu-readback-views-experiment/run_screen.py":"a784e291fe1b61ae65c01f2aeb8fd16cc6f1668d",
 CI/"cemu-sd-experiment/apply_fs_patch.py":"7f94e32503f2622c36cb4e4d20a6df9aaabbc8bf",
 CI/"cemu-sd-experiment/sd-fsunmount.patch":"33c82d3d3efcae6332da3ebff70dd58dbd8a458e",
 CI/"cemu-sd-experiment/verify_sd_package.py":"92dfec3196c32b1486062f0860e24d986ada53f3",
 CI/"cemu-sd-experiment/remount_oracle.py":"53bf93b1ce8f865a099e641f2066981ada43da1e",
 CI/"cemu-sd-experiment/run_sd.py":"1ae52d00d274c88f23f160d1887c95425fb33f8d",
 CI/"kodi-local-file-playback-mask-cemu/run.py":"fe4dbeb261724279267accb1397c77dd620f2f2d",
}
def check_pins():
    for path,want in PINS.items():
        raw=path.read_bytes()
        if hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()!=want:raise ValueError("Input qualificato modificato: "+str(path))
def verify(root):
    check_pins()
    root=Path(root).resolve()
    sys.path.insert(0,str(CI/"cemu-readback-views-experiment"))
    from verify_views_package import verify as views
    sys.path.insert(0,str(CI/"cemu-sd-experiment"))
    from verify_sd_package import verify as sd
    a,b=views(root),sd(root)
    if a!=b:raise ValueError("Manifesto/provider non univoco")
    print("CEMU_COMBINED_SD_VIEWS_PACKAGE_VERIFIED",*a)
    return a
if __name__=="__main__":
    if len(sys.argv)==2 and sys.argv[1]=="--check-pins":check_pins()
    else:verify(Path(sys.argv[1]))
