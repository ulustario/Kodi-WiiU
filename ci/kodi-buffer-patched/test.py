"""Solo regressione oracle sintetica; stesso classifier del run stock."""
from run import classify,oracle,launcher
cpu_probe=launcher.cpu_probe
oracle.self_test()
guest="\n".join("[OSConsole] "+l for l in oracle.expected_markers())+"\n"+oracle.EXIT
for mode,mode_marker in (("jit",cpu_probe.INITIALIZED),("interp",cpu_probe.DISABLED)):
    log=mode_marker+"\n"+guest
    assert classify(log,mode,"GUEST_TERMINAL",True,-15)["status"]=="GUEST_CORE_PASS"
    for bad in (guest,guest+"\n"+mode_marker,log+"\nCEMU_PPC_TRAP_TAKEN HLE",log.replace(oracle.EXIT,""),
                log+"\n"+cpu_probe.INITIALIZED+"\n"+cpu_probe.DISABLED):
        assert classify(bad,mode,"GUEST_TERMINAL",True,-15)["status"]!="GUEST_CORE_PASS"
    assert classify(log,mode,"LOG_LIMIT",True,-15)["status"]!="GUEST_CORE_PASS"
    assert classify(log,mode,"EMULATOR_EXITED",False,1)["status"]!="GUEST_CORE_PASS"
print("KODI_BUFFER_PATCHED_ORACLE_HOST_PASS (synthetic only)")
