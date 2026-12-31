"""Solo oracle host sintetico, non esecuzione Cemu."""
from probe import classify, DISABLED, INITIALIZED, EXIT0, MARKER

def guest(*rows):
    return "\n".join("[OSConsole] "+MARKER+r for r in rows)

start = guest("BEGIN case=tw", "BEFORE case=tw lhs=1 rhs=2147483647")
end = guest("AFTER case=tw","PASS case=tw rc=0")
for mode, mode_line in (("jit",INITIALIZED), ("interp",DISABLED)):
    log = "\n".join((mode_line,start,end,EXIT0))
    assert classify(log,"tw",mode,"GUEST_TERMINAL")["status"] == "PASS"
    assert classify(log,"tw",mode,"LOG_LIMIT")["status"] != "PASS"
    assert classify(log.replace(EXIT0,""),"tw",mode,"TIMEOUT")["status"] != "PASS"
    assert classify(mode_line+"\n"+start,"tw",mode,"TIMEOUT")["status"] == "NO_PROGRESS_AFTER_PROBE"
    assert classify(log.replace("[OSConsole] ",""),"tw",mode,"GUEST_TERMINAL")["status"] != "PASS"
    assert classify(log+"\n"+DISABLED+"\n"+INITIALIZED,"tw",mode,"GUEST_TERMINAL")["status"] != "PASS"
    assert classify(start+"\n"+mode_line+"\n"+end+"\n"+EXIT0,"tw",mode,"GUEST_TERMINAL")["status"] != "PASS"
    assert classify(log+"\n"+end,"tw",mode,"GUEST_TERMINAL")["status"] != "PASS"
    assert classify(log,"twi",mode,"GUEST_TERMINAL")["status"] != "PASS"
    taken = guest("BEGIN case=tw_taken","BEFORE case=tw_taken lhs=1 rhs=1")
    assert classify(mode_line+"\n"+taken,"tw_taken",mode,"TIMEOUT")["status"] == "TAKEN_TRAP_UNVERIFIED"
    assert classify(mode_line+"\n"+taken+"\n"+guest("ERROR_TAKEN_CONTINUED case=tw_taken"),"tw_taken",mode,"GUEST_TERMINAL")["status"] == "TAKEN_TRAP_CONTINUED"
print("KODI_TRAP_PROBE_ORACLE_HOST_PASS (synthetic logs only)")
