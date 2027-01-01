/* Exact CPython static binary/JSON modules, no substitute Kodi API. */
#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <stdio.h>
#ifdef __WIIU__
#include <coreinit/debug.h>
#include <whb/proc.h>
#include "wiiu_tss.h"
#define LOG(...) OSReport(__VA_ARGS__)
_Static_assert(sizeof(void*)==4,"PPC32");
#endif
#ifndef LOG
#define LOG(...) printf(__VA_ARGS__)
#endif
#include "frozen_binary.h"

static int status_ok(PyStatus s,const char *step)
{
    if(!PyStatus_Exception(s))return 1;
    LOG("KODI_PY_BINARY_FAIL step=%s func=%s error=%s\n",step,s.func?s.func:"none",s.err_msg?s.err_msg:"none");return 0;
}
static int run_probe(void)
{
    PyImport_FrozenModules=probe_frozen;
    PyPreConfig pre;PyPreConfig_InitIsolatedConfig(&pre);pre.utf8_mode=1;pre.configure_locale=0;
    if(!status_ok(Py_PreInitialize(&pre),"preinitialize"))return 2;
    PyConfig cfg;PyConfig_InitIsolatedConfig(&cfg);cfg.site_import=0;cfg.user_site_directory=0;
    cfg.install_signal_handlers=0;cfg.write_bytecode=0;cfg.configure_c_stdio=0;cfg.module_search_paths_set=1;
    /* Isolated deterministic fixture only, not a secure random source. */
    cfg.use_hash_seed=1;cfg.hash_seed=123456;
    if(!status_ok(PyConfig_SetString(&cfg,&cfg.program_name,L"kodi-wiiu-binary-probe"),"program_name")||
       !status_ok(PyWideStringList_Append(&cfg.module_search_paths,L"/__kodi_wiiu_offline__"),"module_path")){
        PyConfig_Clear(&cfg);return 3;
    }
    PyStatus s=Py_InitializeFromConfig(&cfg);PyConfig_Clear(&cfg);if(!status_ok(s,"initialize"))return 4;
    LOG("KODI_PY_BINARY_INIT platform=%s version=%s\n",Py_GetPlatform(),Py_GetVersion());
    PyObject *module=PyImport_ImportModule("kodi_wiiu_binary_probe");
    PyObject *func=module?PyObject_GetAttrString(module,"run"):NULL;PyObject *value=func?PyObject_CallNoArgs(func):NULL;
    const unsigned short word=0x0102;const long big=*(const unsigned char*)&word==1;
    const long expected[]={7,7,74,2,3,(long)sizeof(void*),big,1};
    int ok=value&&PyTuple_CheckExact(value)&&PyTuple_GET_SIZE(value)==8;
    for(unsigned i=0;ok&&i<8;i++)ok=PyLong_CheckExact(PyTuple_GET_ITEM(value,i))&&PyLong_AsLong(PyTuple_GET_ITEM(value,i))==expected[i]&&!PyErr_Occurred();
    if(!ok){if(value)PyObject_Print(value,stderr,0);PyErr_Print();LOG("KODI_PY_BINARY_FAIL step=execute\n");}
    Py_XDECREF(value);Py_XDECREF(func);Py_XDECREF(module);
    const int final=Py_FinalizeEx();PyImport_FrozenModules=NULL;
    if(!ok||final!=0){LOG("KODI_PY_BINARY_FAIL finalize=%d\n",final);return 5;}
    LOG("KODI_PY_BINARY_PASS struct_be=7 struct_le=7 struct_negative=3 json_bytes=74 json_negative=2 accel=1 pointer=%u big=%u finalize=0 kodi_api=0\n",(unsigned)sizeof(void*),(unsigned)big);return 0;
}
int main(void)
{
#ifdef __WIIU__
    WHBProcInit();int rc;
    if(!WiiUTssInit()){LOG("KODI_PY_BINARY_FAIL step=tss_init\n");rc=6;}
    else{
        LOG("KODI_PY_BINARY_TSS installed=1\n");rc=run_probe();
        bool cleaned=WiiUTssCleanupCurrent();struct WiiUTssStats after=WiiUTssSnapshot();bool stopped=WiiUTssShutdown();
        LOG("KODI_PY_BINARY_TSS_SHUTDOWN cleanup=%u keys=%u records=%u cleanups=%u stopped=%u\n",(unsigned)cleaned,after.keys,after.records,after.cleanups,(unsigned)stopped);
        if(rc==0&&(!cleaned||!stopped||after.keys||after.records||!after.cleanups)){LOG("KODI_PY_BINARY_FAIL step=tss_shutdown\n");rc=7;}
    }
#else
    int rc=run_probe();
#endif
    LOG("KODI_PY_BINARY_EXIT rc=%d\n",rc);
#ifdef __WIIU__
    WHBProcShutdown();
#endif
    return rc;
}
