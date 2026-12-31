"""Solo prove del classificatore host sintetiche."""
from run_probe import classify,TAKEN,stock
import signal

def guest(*rows):
    return "\n".join("[OSConsole] "+stock.MARKER+r for r in rows)

for case,(pc,opcode) in TAKEN.items():
    lhs,rhs=stock.OPERANDS[case]
    start=guest(f"BEGIN case={case}",f"BEFORE case={case} lhs={lhs} rhs={rhs}")
    diag=f"CEMU_PPC_TRAP_TAKEN HLE pc=0x{pc} opcode=0x{opcode}; guest program exception dispatch unsupported"
    for mode,mode_line in (("jit",stock.INITIALIZED),("interp",stock.DISABLED)):
        log="\n".join((mode_line,start,diag))
        assert classify(log,case,mode,"EMULATOR_EXITED",False,-signal.SIGABRT)["status"]=="TAKEN_FAIL_CLOSED_CONFIRMED"
        assert classify(log+"\nError: signal 6:",case,mode,"EMULATOR_EXITED",False,1)["status"]=="TAKEN_FAIL_CLOSED_CONFIRMED"
        for reason,stopped,rc in (("TIMEOUT",True,-15),("EMULATOR_EXITED",False,-11),("EMULATOR_EXITED",False,0),("EMULATOR_EXITED",False,1)):
            assert classify(log,case,mode,reason,stopped,rc)["status"]!="TAKEN_FAIL_CLOSED_CONFIRMED"
        for bad in (log.replace(diag,""),log.replace(opcode,"12345678"),log+"\n"+stock.EXIT0,
                    log+"\n"+guest(f"ERROR_TAKEN_CONTINUED case={case}"),log+"\n"+diag,
                    log.replace("[OSConsole] ",""),start+"\n"+mode_line+"\n"+diag):
            assert classify(bad,case,mode,"EMULATOR_EXITED",False,-signal.SIGABRT)["status"]!="TAKEN_FAIL_CLOSED_CONFIRMED"
print("CEMU_PATCHED_PROBE_ORACLE_HOST_PASS (synthetic only)")
