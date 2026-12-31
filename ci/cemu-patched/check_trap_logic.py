#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Compila la logica effettiva della patch con un harness CPU host minimo.
Non è una prova Cemu né una prova di callback CafeOS."""
import argparse
import os
from pathlib import Path
import signal
import subprocess
import tempfile
from apply_trap_patch import NEW_TW

PRELUDE = r'''
#include <cassert>
#include <cstdint>
#include <cstdlib>
#include <cstring>
using uint32 = std::uint32_t;
using sint32 = std::int32_t;
using sint16 = std::int16_t;
#define MSR_IP 0x40
#define MSR_ILE 0x10000
#define MSR_LE 1
#define DEBUGGER_BP_T_DEBUGGER_TW 0x7C020008
#define DEBUGGER_BP_T_GDBSTUB_TW 0x7C010008
#define PPC_OPC_TEMPL_X(opc,rS,rA,rB) {rS=((opc)>>21)&0x1f;rA=((opc)>>16)&0x1f;rB=((opc)>>11)&0x1f;}
#define PPC_OPC_TEMPL_D_SImm(opc,rD,rA,imm) {rD=((opc)>>21)&0x1f;rA=((opc)>>16)&0x1f;imm=(uint32)(sint32)(sint16)((opc)&0xffff);}
struct PPCInterpreter_t {
    uint32 instructionPointer=0;
    uint32 gpr[32]{};
    struct {uint32 srr0=0,srr1=0,msr=0;} sprExtended;
};
static unsigned debug_calls=0,gdb_calls=0;
static void PPCInterpreter_nextInstruction(PPCInterpreter_t* p) {p->instructionPointer+=4;}
static void debugger_enterTW(PPCInterpreter_t*) {++debug_calls;}
struct GDB {void HandleTrapInstruction(PPCInterpreter_t*) {++gdb_calls;}};
static GDB gdb;
static GDB *g_gdbstub=&gdb;
enum class LogType {Force};
template<class... T> static void cemuLog_log(LogType,const char*,T...) {}
static void cemuLog_waitForFlush() {}
template<bool supervisor>
struct Harness {
    struct ppcItpCtrl {static constexpr bool allowSupervisorMode=supervisor;};
'''
POSTLUDE = r'''
};
using H=Harness<true>;
using U=Harness<false>;
static_assert(H::PPCTrapLLEState(0,0x200).srr0==0x200);
static_assert(H::PPCTrapLLEState(0,0x200).srr1==0x20000);
static_assert(H::PPCTrapLLEState(0,0x200).pc==0x700);
static_assert(H::PPCTrapLLEState(0x10040,0x200).pc==0xfff00700);
static_assert((H::PPCTrapLLEState(0x10040,0x200).msr&1)==1);
static_assert((H::PPCTrapLLEState(1,0x200).msr&1)==0);
static_assert(H::PPCTrapLLEState(0xffffffff,0x201).srr1==0x87c2ffff);
static_assert(H::PPCTrapLLEState(0xffffffff,0x201).msr==0xfffb10c9);
'''
MAIN = r'''
int main(int argc,char** argv)
{
    PPCInterpreter_t p;
    p.instructionPointer=0x200;
    p.gpr[10]=1; p.gpr[9]=0x7fffffff;
    if(argc==2 && !std::strcmp(argv[1],"tw-taken")) {
        p.gpr[9]=1; U::PPCInterpreter_TW(&p,0x7c8a4808); return 5;
    }
    if(argc==2 && !std::strcmp(argv[1],"twi-taken")) {
        p.gpr[9]=0; U::PPCInterpreter_TWI(&p,0x0c890000); return 5;
    }
    U::PPCInterpreter_TW(&p,0x7c8a4808);
    assert(p.instructionPointer==0x204 && p.gpr[9]==0x7fffffff && p.gpr[10]==1);
    p.gpr[9]=1;
    U::PPCInterpreter_TWI(&p,0x0c890000);
    assert(p.instructionPointer==0x208 && p.gpr[9]==1);
    U::PPCInterpreter_TW(&p,0x7c000008); // ordinary TO=0, no breakpoint
    assert(p.instructionPointer==0x20c && debug_calls==0 && gdb_calls==0);
    U::PPCInterpreter_TW(&p,DEBUGGER_BP_T_DEBUGGER_TW);
    U::PPCInterpreter_TW(&p,DEBUGGER_BP_T_GDBSTUB_TW);
    assert(p.instructionPointer==0x20c && debug_calls==1 && gdb_calls==1);
    p.gpr[9]=1; p.gpr[10]=1; p.sprExtended.msr=0x10040;
    H::PPCInterpreter_TW(&p,0x7c8a4808);
    assert(p.sprExtended.srr0==0x20c && p.sprExtended.srr1==0x20040
           && p.instructionPointer==0xfff00700 && p.sprExtended.msr==0x10041);
    // TWI sign extension: unsigned 0 < sign-extended -1 is true.
    p.instructionPointer=0x300; p.sprExtended.msr=0;
    p.gpr[9]=0;
    H::PPCInterpreter_TWI(&p,0x0c49ffff); // TO=2, r9, -1
    assert(p.sprExtended.srr0==0x300 && p.sprExtended.srr1==0x20000
           && p.instructionPointer==0x700);
}
'''
def signed(v):
    return v if v < 2**31 else v-2**32

def source():
    assertions=[]
    vals=[0,1,2,0x7fffffff,0x80000000,0x80000001,0xfffffffe,0xffffffff]
    for to in range(32):
        for lhs in vals:
            for rhs in vals:
                conds=(signed(lhs)<signed(rhs),signed(lhs)>signed(rhs),lhs==rhs,lhs<rhs,lhs>rhs)
                expected=any(bool(to&bit) and cond for bit,cond in zip((16,8,4,2,1),conds))
                assertions.append(f"static_assert(H::PPCTrapCondition({to},{lhs},{rhs})=={str(expected).lower()});")
    return PRELUDE+NEW_TW+POSTLUDE+"\n".join(assertions)+"\n"+MAIN

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--syntax-only",action="store_true")
    a=p.parse_args()
    cmd=[os.environ.get("CXX","g++"),"-std=c++20","-Wall","-Wextra","-Werror","-x","c++"]
    if a.syntax_only:
        subprocess.run(cmd+["-fsyntax-only","-"],input=source(),text=True,check=True)
    else:
        with tempfile.TemporaryDirectory(prefix="cemu-trap-host-") as temp:
            exe=Path(temp)/"trap-logic"
            subprocess.run(cmd+["-","-o",str(exe)],input=source(),text=True,check=True)
            subprocess.run([exe],check=True)
            for case in ("tw-taken","twi-taken"):
                proc=subprocess.run([exe,case],check=False)
                if proc.returncode != -signal.SIGABRT:
                    raise RuntimeError(f"{case}: no explicit abort, rc={proc.returncode}")
    print("CEMU_TRAP_LOGIC_HOST_PASS conditions=2048 (not emulator execution)")

if __name__=="__main__":
    main()
