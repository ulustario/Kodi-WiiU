# SPDX-License-Identifier: GPL-2.0-or-later
"""Oracolo diagnostico per il solo ciclo SD; nessuna simulazione FS."""
EXPECTED = [
    "CEMU_SD_REMOUNT_FIRST bytes=10061 crc=d764e49b",
    "CEMU_SD_REMOUNT_WRONG_TARGET rejected=1 mount_intact=1",
    "CEMU_SD_REMOUNT_ABSENT actual_open_not_found=1",
    "CEMU_SD_REMOUNT_REPEAT actual_not_found=1",
    "CEMU_SD_REMOUNT_SECOND bytes=10061 crc=d764e49b",
    "CEMU_SD_REMOUNT_FINAL actual_open_not_found=1",
    "CEMU_SD_REMOUNT_PASS rc=0",
]
FAIL = "CEMU_SD_REMOUNT_FAIL rc=1"
APIS = ("fsaddclient","fsdelclient","fsinitcmdblock","fsgetmountsource","fsmount","fsunmount","fsaunmount","fsopenfile","fsreadfile","fsclosefile")
def unsupported(raw):
    return [x for x in raw.splitlines() if any(a in x.lower() for a in APIS)
            and any(y in x.lower() for y in ("unsupported","unimplemented","unknown","missing"))]
def classify(log, host_console=""):
    markers=[]; exits=[]; terminal=[]
    for i,line in enumerate(log.splitlines()):
        if "The title terminated the process by calling coreinit.exit(" in line: exits.append((i,line))
        if "[OSConsole] " not in line:continue
        value=line.split("[OSConsole] ",1)[1].strip()
        if value.startswith("CEMU_SD_REMOUNT_"):markers.append(value)
        if value in (EXPECTED[-1],FAIL):terminal.append((i,value))
    bad=unsupported(log)+unsupported(host_console)
    traps=[x for x in (log+"\n"+host_console).splitlines() if "CEMU_PPC_TRAP_TAKEN HLE" in x]
    guest_terminal=(len(terminal)==1 and len(exits)==1 and exits[0][0]>terminal[0][0]
        and ((terminal[0][1]==EXPECTED[-1] and exits[0][1].endswith("coreinit.exit(0)"))
             or (terminal[0][1]==FAIL and exits[0][1].endswith("coreinit.exit(1)"))))
    ok=guest_terminal and markers==EXPECTED and not bad and not traps
    return dict(ok=ok,markers=markers,guest_terminal=guest_terminal,
                unsupported=bad,trap_diagnostics=traps,guest_exit=[x[1] for x in exits])
def self_test():
    def log(lines,rc=0):return "\n".join("[OSConsole] "+x for x in lines)+"\nThe title terminated the process by calling coreinit.exit("+str(rc)+")"
    assert classify(log(EXPECTED))["ok"]
    for i in range(len(EXPECTED)):
        assert not classify(log(EXPECTED[:i]+EXPECTED[i+1:]))["ok"]
        assert not classify(log(EXPECTED[:i]+[EXPECTED[i]]+EXPECTED[i:]))["ok"]
    assert not classify(log(EXPECTED[:1]+EXPECTED[2:3]+EXPECTED[1:2]+EXPECTED[3:]))["ok"]
    assert not classify(log(EXPECTED)+"\nUnsupported lib call: coreinit.FSUnmount")["ok"]
    assert not classify(log(EXPECTED),"Unimplemented lib call: coreinit.FSAUnmount")["ok"]
    assert not classify(log(EXPECTED)+"\nCEMU_PPC_TRAP_TAKEN HLE")["ok"]
    assert not classify(log(EXPECTED,1))["ok"]
    assert not classify(log(EXPECTED).split("The title terminated")[0])["ok"]
    failed=classify(log(EXPECTED[:-1]+[FAIL],1))
    assert failed["guest_terminal"] and not failed["ok"]
    print("CEMU_SD_REMOUNT_CLASSIFIER_SELF_TEST_PASS")
if __name__=="__main__":self_test()
