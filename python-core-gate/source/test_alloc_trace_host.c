#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <stdio.h>
#include <sys/resource.h>
#define LOG(...) printf(__VA_ARGS__)
#include "alloc_trace.h"
int main(void)
{
    PyPreConfig pre;PyPreConfig_InitIsolatedConfig(&pre);pre.utf8_mode=1;pre.configure_locale=0;
    if(PyStatus_Exception(Py_PreInitialize(&pre))) return 10;
    trace_install();
    struct rlimit rl={64*1024*1024,64*1024*1024};
    if(setrlimit(RLIMIT_AS,&rl)!=0)return 11;
    void *p=PyMem_RawMalloc(128*1024*1024);
    if(p){PyMem_RawFree(p);return 12;}
    trace_snapshot("real_host_heap_limit");
    return atomic_load(&alloc_trace_domains[0].failures)==1 && atomic_load(&alloc_trace_domains[0].first_kind)==1 && atomic_load(&alloc_trace_domains[0].first_size)==128*1024*1024 ? 0:13;
}
