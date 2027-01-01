# SPDX-License-Identifier: GPL-2.0-or-later
"""Oracolo PPC: nessuna condizione vera/falsa ignorata."""
EXPECTED=[
    "CEMU_PACKET_PREDICATE_HOT passes=512 actual_values=1 asm=1 cpp=1 mask=1",
    "CEMU_PACKET_PREDICATE_MATRIX rounds=64 cases=20 exact_asm_cases=19 all_bounds=1",
    "CEMU_PACKET_PREDICATE_CR rounds=64 cases=7 exact_branch=1 traced_branch=1 cr0=1",
    "CEMU_PACKET_PREDICATE_UNCERTAIN rounds=64 cases=7 bclr=1 traced=1 cr0=1",
    "CEMU_PACKET_PREDICATE_PASS rc=0",
]
FAIL="CEMU_PACKET_PREDICATE_FAIL rc=1"
def classify(log):
    markers=[];exits=[];terminal=[]
    for i,line in enumerate(log.splitlines()):
        if "The title terminated the process by calling coreinit.exit(" in line: exits.append((i,line))
        if "[OSConsole] " not in line:continue
        value=line.split("[OSConsole] ",1)[1].strip()
        if value.startswith("CEMU_PACKET_PREDICATE_"):markers.append(value)
        if value in (EXPECTED[-1],FAIL):terminal.append((i,value))
    traps=[x for x in log.splitlines() if "CEMU_PPC_TRAP_TAKEN HLE" in x]
    guest_terminal=(len(terminal)==1 and len(exits)==1 and exits[0][0]>terminal[0][0]
        and ((terminal[0][1]==EXPECTED[-1] and exits[0][1].endswith("coreinit.exit(0)"))
             or (terminal[0][1]==FAIL and exits[0][1].endswith("coreinit.exit(1)"))))
    ok=guest_terminal and markers==EXPECTED and not traps
    return dict(ok=ok,markers=markers,guest_terminal=guest_terminal,trap_diagnostics=traps,
                predicate_failures=[x for x in markers if x.startswith("CEMU_PACKET_PREDICATE_DIAG ")],
                guest_exit=[x[1] for x in exits])
def self_test():
    def log(lines,rc=0):return "\n".join("[OSConsole] "+x for x in lines)+"\nThe title terminated the process by calling coreinit.exit("+str(rc)+")"
    assert classify(log(EXPECTED))["ok"]
    for i in range(len(EXPECTED)):
        assert not classify(log(EXPECTED[:i]+EXPECTED[i+1:]))["ok"]
        assert not classify(log(EXPECTED[:i]+[EXPECTED[i]]+EXPECTED[i:]))["ok"]
    assert not classify(log(EXPECTED[:1]+EXPECTED[2:3]+EXPECTED[1:2]+EXPECTED[3:]))["ok"]
    assert not classify(log(EXPECTED)+"\nCEMU_PPC_TRAP_TAKEN HLE")["ok"]
    assert not classify(log(EXPECTED,1))["ok"]
    assert not classify(log(EXPECTED).split("The title terminated")[0])["ok"]
    failed=classify(log(EXPECTED[:1]+["CEMU_PACKET_PREDICATE_DIAG uncertain round=0 case=1 exact=1 traced=0 want=0 cr0=20000000 cr1=20000000",FAIL],1))
    assert failed["guest_terminal"] and not failed["ok"] and len(failed["predicate_failures"])==1
    print("CEMU_PACKET_PREDICATE_CLASSIFIER_SELF_TEST_PASS")
if __name__=="__main__":self_test()
