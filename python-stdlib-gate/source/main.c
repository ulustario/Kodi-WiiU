/* Exact CPython offline stdlib viability probe, no substitute Kodi modules. */
#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <stdio.h>
#ifdef __WIIU__
#include <coreinit/debug.h>
#include <coreinit/thread.h>
#include <coreinit/time.h>
#include <whb/proc.h>
#include "wiiu_tss.h"
#define LOG(...) OSReport(__VA_ARGS__)
#else
#define LOG(...) printf(__VA_ARGS__)
#endif
#include "frozen_stdlib.h"

static int status_ok(PyStatus s,const char *step)
{
    if (!PyStatus_Exception(s)) return 1;
    LOG("KODI_PY_STDLIB_FAIL step=%s func=%s error=%s\n",step,s.func?s.func:"none",s.err_msg?s.err_msg:"none");
    return 0;
}
static int run_probe(void)
{
    PyImport_FrozenModules=probe_frozen;
    PyPreConfig pre;PyPreConfig_InitIsolatedConfig(&pre);pre.utf8_mode=1;pre.configure_locale=0;
    if(!status_ok(Py_PreInitialize(&pre),"preinitialize"))return 2;
    PyConfig cfg;PyConfig_InitIsolatedConfig(&cfg);cfg.site_import=0;cfg.user_site_directory=0;
    cfg.install_signal_handlers=0;cfg.write_bytecode=0;cfg.configure_c_stdio=0;cfg.module_search_paths_set=1;
    /* Isolated deterministic test; not a cryptographic random source. */
    cfg.use_hash_seed=1;cfg.hash_seed=123456;
    if(!status_ok(PyConfig_SetString(&cfg,&cfg.program_name,L"kodi-wiiu-stdlib-probe"),"program_name")||
       !status_ok(PyWideStringList_Append(&cfg.module_search_paths,L"/__kodi_wiiu_offline__"),"module_path")){
        PyConfig_Clear(&cfg);return 3;
    }
    PyStatus s=Py_InitializeFromConfig(&cfg);PyConfig_Clear(&cfg);
    if(!status_ok(s,"initialize"))return 4;
    LOG("KODI_PY_STDLIB_INIT platform=%s version=%s\n",Py_GetPlatform(),Py_GetVersion());
    PyObject *module=PyImport_ImportModule("kodi_wiiu_stdlib_probe");
    PyObject *function=module?PyObject_GetAttrString(module,"run"):NULL;
    PyObject *value=function?PyObject_CallNoArgs(function):NULL;
    int ok=value&&PyTuple_CheckExact(value)&&PyTuple_GET_SIZE(value)==6;
    static const long expected[]={74,2,1,1,1,1};
    for(unsigned i=0;ok&&i<6;i++)ok=PyLong_CheckExact(PyTuple_GET_ITEM(value,i))&&PyLong_AsLong(PyTuple_GET_ITEM(value,i))==expected[i]&&!PyErr_Occurred();
    if(!ok){if(value)PyObject_Print(value,stderr,0);PyErr_Print();LOG("KODI_PY_STDLIB_FAIL step=execute\n");}
    Py_XDECREF(value);Py_XDECREF(function);Py_XDECREF(module);
#ifdef __WIIU__
    // Python Thread.join waits for its thread-state sentinel, not necessarily
    // the native WUT thread-exit callback. Observe actual provider cleanup
    // before finalization, with a bounded wait; do not remove worker records.
    if(ok){
        struct WiiUTssStats worker=WiiUTssSnapshot();
        for(unsigned i=0;i<200 && (worker.records!=1 || worker.cleanups<1);++i){
            OSSleepTicks(OSMillisecondsToTicks(5));worker=WiiUTssSnapshot();
        }
        LOG("KODI_PY_STDLIB_TSS_WORKER keys=%u records=%u cleanups=%u\n",worker.keys,worker.records,worker.cleanups);
        if(worker.records!=1 || worker.cleanups<1 || !worker.keys)ok=0;
    }
#endif
    const int final=Py_FinalizeEx();PyImport_FrozenModules=NULL;
    if(!ok||final!=0){LOG("KODI_PY_STDLIB_FAIL finalize=%d\n",final);return 5;}
    LOG("KODI_PY_STDLIB_PASS json_bytes=74 strict=2 pure_json=1 thread=1 joined=1 ident_distinct=1 finalize=0 kodi_api=0\n");
    return 0;
}
int main(void)
{
#ifdef __WIIU__
    WHBProcInit();int rc;
    if(!WiiUTssInit()){LOG("KODI_PY_STDLIB_FAIL step=tss_init\n");rc=6;}
    else{
        LOG("KODI_PY_STDLIB_TSS installed=1\n");rc=run_probe();
        bool cleaned=WiiUTssCleanupCurrent();struct WiiUTssStats after=WiiUTssSnapshot();bool stopped=WiiUTssShutdown();
        LOG("KODI_PY_STDLIB_TSS_SHUTDOWN cleanup=%u keys=%u records=%u cleanups=%u stopped=%u\n",(unsigned)cleaned,after.keys,after.records,after.cleanups,(unsigned)stopped);
        if(rc==0&&(!cleaned||!stopped||after.keys||after.records||after.cleanups<2)){LOG("KODI_PY_STDLIB_FAIL step=tss_shutdown\n");rc=7;}
    }
#else
    int rc=run_probe();
#endif
    LOG("KODI_PY_STDLIB_EXIT rc=%d\n",rc);
#ifdef __WIIU__
    WHBProcShutdown();
#endif
    return rc;
}
