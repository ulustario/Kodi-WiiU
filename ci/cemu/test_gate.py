"""Test solo del classificatore host: non è un test del Wii U guest."""
from gate import classify
p="KODI_WIIU_GATE0_"
def log(*markers):
    return "\n".join("[12:34:56] [OSConsole] "+p+m for m in markers)
good=["ABI ppc32 big_endian","AX_INIT owned=1 shared=0 rate=48000 samples=144 callback=1",
      "SURFACES tv=1280x720 drc=854x480","VIDEO frames=120 swaps=119 flips=118 submitted=1",
      "TOUCH valid_read=0 down=0 up=0 NOT_VERIFIED","AX_CLOCK callbacks=42 cleanup_ok=1",
      "CLEANUP resources_released=1 normal_exit=1","CORE_PASS rc=0 (not physical audio/video proof)"]
assert classify(log(*good))["status"]=="GUEST_CORE_PASS"
assert classify(log(good[-1]))["status"]=="GUEST_PASS_MARKER_INCOMPLETE_EVIDENCE"
assert classify(log(*good[:-1]))["status"]=="NO_GUEST_TERMINAL"
assert classify("host printed "+p+good[-1])["status"]=="NO_GUEST_TERMINAL"
assert classify(log(*good[:-1],"CORE_FAIL rc=1 (not physical audio/video proof)"))["status"]=="GUEST_FAIL"
assert classify(log("GFX_FAIL init"))["status"]=="GUEST_GRAPHICS_FAILURE_NO_TERMINAL"
assert classify(log(*good,"CORE_FAIL rc=1 (not physical audio/video proof)"))["status"]=="AMBIGUOUS_GUEST_TERMINAL"
bad=good.copy();bad[3]="VIDEO frames=119 swaps=119 flips=118 submitted=1"
assert classify(log(*bad))["status"]=="GUEST_PASS_MARKER_INCOMPLETE_EVIDENCE"
bad=good.copy();bad[5]="AX_CLOCK callbacks=0 cleanup_ok=1"
assert classify(log(*bad))["status"]=="GUEST_PASS_MARKER_INCOMPLETE_EVIDENCE"
print("CEMU_CLASSIFIER_HOST_TEST_PASS (not guest execution)")
