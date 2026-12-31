#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Patch diagnostica Cemu v2.6. Non è una patch del programma Wii U."""
from pathlib import Path
import argparse
import hashlib
import subprocess

COMMIT = "a6fb0a48eb437a8a41c13b782ac8ae0433bf8f98"
OPC = "src/Cafe/HW/Espresso/Interpreter/PPCInterpreterOPC.hpp"
IMPL = "src/Cafe/HW/Espresso/Interpreter/PPCInterpreterImpl.cpp"
PINS = {OPC:"718162bebe1289d5ed4c96742599380dd1bfe01b",
        IMPL:"cacfa4a9aec706d040f61548025ceb8abd770122"}

OLD_TW = "static void PPCInterpreter_TW(PPCInterpreter_t* hCPU, uint32 opcode)\n{\n\tsint32 to, rA, rB;\n\tPPC_OPC_TEMPL_X(opcode, to, rA, rB);\n\n\tcemu_assert_debug(to == 0);\n\n    if (rA == DEBUGGER_BP_T_DEBUGGER)\n\t    debugger_enterTW(hCPU);\n    else if (rA == DEBUGGER_BP_T_GDBSTUB)\n        g_gdbstub->HandleTrapInstruction(hCPU);\n}\n"
NEW_TW = "// Conditional TO bits are ORed, with signed and unsigned comparisons\n// performed independently. XOR sign-bit transformation avoids host signed\n// overflow/implementation assumptions.\nstatic constexpr bool PPCTrapCondition(uint32 to, uint32 lhs, uint32 rhs)\n{\n\tconst uint32 signedLhs = lhs ^ 0x80000000;\n\tconst uint32 signedRhs = rhs ^ 0x80000000;\n\treturn ((to & 16) && signedLhs < signedRhs) ||\n\t       ((to & 8) && signedLhs > signedRhs) ||\n\t       ((to & 4) && lhs == rhs) ||\n\t       ((to & 2) && lhs < rhs) ||\n\t       ((to & 1) && lhs > rhs);\n}\n\nstruct PPCTrapExceptionState\n{\n\tuint32 srr0, srr1, msr, pc;\n};\n\nstatic constexpr PPCTrapExceptionState PPCTrapLLEState(uint32 oldMSR, uint32 oldPC)\n{\n\t// PowerPC OEA program exception, trap cause. SRR0 refers to the\n\t// faulting instruction, not the next one; SRR1[14] indicates trap.\n\t// Keep the same MSR save/clear mask used by the existing DSI path,\n\t// with LE explicitly set from ILE and vector chosen by IP.\n\treturn {oldPC, (oldMSR & 0x87C0FFFF) | 0x00020000,\n\t        (oldMSR & ~uint32(0x04EF37)) | ((oldMSR & MSR_ILE) ? MSR_LE : 0),\n\t        ((oldMSR & MSR_IP) ? 0xFFF00700 : 0x00000700)};\n}\n\nstatic void PPCInterpreter_TrapWord(PPCInterpreter_t* hCPU, uint32 opcode, uint32 to, uint32 lhs, uint32 rhs)\n{\n\tif (!PPCTrapCondition(to, lhs, rhs))\n\t{\n\t\tPPCInterpreter_nextInstruction(hCPU);\n\t\treturn;\n\t}\n\tif constexpr (ppcItpCtrl::allowSupervisorMode)\n\t{\n\t\tconst auto state = PPCTrapLLEState(hCPU->sprExtended.msr, hCPU->instructionPointer);\n\t\thCPU->sprExtended.srr0 = state.srr0;\n\t\thCPU->sprExtended.srr1 = state.srr1;\n\t\thCPU->sprExtended.msr = state.msr;\n\t\thCPU->instructionPointer = state.pc;\n\t}\n\telse\n\t{\n\t\t// Diagnostic, fail-closed. CafeOS HLE currently has no verified\n\t\t// OSSetExceptionCallback/program exception delivery path. Do not\n\t\t// pretend this is a genuine guest callback, and never advance PC.\n\t\tcemuLog_log(LogType::Force, \"CEMU_PPC_TRAP_TAKEN HLE pc=0x{:08x} opcode=0x{:08x}; guest program exception dispatch unsupported\", hCPU->instructionPointer, opcode);\n\t\tcemuLog_waitForFlush();\n\t\tstd::abort();\n\t}\n}\n\nstatic void PPCInterpreter_TW(PPCInterpreter_t* hCPU, uint32 opcode)\n{\n\t// Preserve only the exact synthetic debugger instructions.\n\tif (opcode == DEBUGGER_BP_T_DEBUGGER_TW)\n\t{\n\t\tdebugger_enterTW(hCPU);\n\t\treturn;\n\t}\n\tif (opcode == DEBUGGER_BP_T_GDBSTUB_TW)\n\t{\n\t\tg_gdbstub->HandleTrapInstruction(hCPU);\n\t\treturn;\n\t}\n\tuint32 to, rA, rB;\n\tPPC_OPC_TEMPL_X(opcode, to, rA, rB);\n\tPPCInterpreter_TrapWord(hCPU, opcode, to, hCPU->gpr[rA], hCPU->gpr[rB]);\n}\n\nstatic void PPCInterpreter_TWI(PPCInterpreter_t* hCPU, uint32 opcode)\n{\n\tuint32 to, rA, imm;\n\tPPC_OPC_TEMPL_D_SImm(opcode, to, rA, imm);\n\tPPCInterpreter_TrapWord(hCPU, opcode, to, hCPU->gpr[rA], imm);\n}\n"
OLD_INCLUDE = '#include "PPCInterpreterInternal.h"\n'
NEW_INCLUDE = '#include <cstdlib>\n' + OLD_INCLUDE
OLD_SWITCH = "\t\tcase 1: // virtual HLE\n\t\t\tPPCInterpreter_virtualHLE(hCPU, opcode);\n\t\t\tbreak;\n\t\tcase 4:"
NEW_SWITCH = "\t\tcase 1: // virtual HLE\n\t\t\tPPCInterpreter_virtualHLE(hCPU, opcode);\n\t\t\tbreak;\n\t\tcase 3:\n\t\t\tPPCInterpreter_TWI(hCPU, opcode);\n\t\t\tbreak;\n\t\tcase 4:"

def blob(data):
    return hashlib.sha1(f"blob {len(data)}\0".encode()+data).hexdigest()

def once(content, old, new):
    if content.count(old) != 1:
        raise ValueError("Contesto upstream non univoco")
    return content.replace(old, new, 1)

def patch(contents):
    if {k:blob(v) for k,v in contents.items()} != PINS:
        raise ValueError("Blob upstream non corrispondenti alla versione fissata")
    a = once(contents[OPC].decode(), OLD_TW, NEW_TW)
    b = once(contents[IMPL].decode(), OLD_INCLUDE, NEW_INCLUDE)
    b = once(b, OLD_SWITCH, NEW_SWITCH)
    return {OPC:a.encode(), IMPL:b.encode()}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source",type=Path)
    parser.add_argument("--check",action="store_true")
    args = parser.parse_args()
    root = args.source.resolve()
    sha = subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()
    if sha != COMMIT:
        raise ValueError("Cemu HEAD non corrisponde al pin")
    contents = {p:(root/p).read_bytes() for p in PINS}
    result = patch(contents)
    for path, data in result.items():
        print(path, "old", blob(contents[path]), "new", blob(data))
    if not args.check:
        for path, data in result.items():
            (root/path).write_bytes(data)

if __name__ == "__main__":
    main()
