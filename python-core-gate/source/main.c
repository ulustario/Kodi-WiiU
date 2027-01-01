/* Exact CPython embedding boundary. The callback below is a synthetic probe,
 * not Kodi's xbmc/xbmcgui/xbmcplugin/xbmcvfs implementation. */
#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <stdio.h>
#include <string.h>
#ifdef __WIIU__
#include <coreinit/debug.h>
#include <whb/proc.h>
#include "wiiu_tss.h"
_Static_assert(sizeof(void*) == 4, "PPC32");
#if __BYTE_ORDER__ != __ORDER_BIG_ENDIAN__
#error "Wii U big endian required"
#endif
#define LOG(...) OSReport(__VA_ARGS__)
#else
#define LOG(...) printf(__VA_ARGS__)
#endif
#include "frozen_probe.h"
#ifdef KODI_PY_CORE_ALLOC_TRACE
#include "alloc_trace.h"
#endif

static unsigned callbacks;
static PyObject *record(PyObject *self, PyObject *args)
{
    (void)self;
    const char *label, *id;
    Py_ssize_t label_len, id_len;
    int ordinal;
    if (!PyArg_ParseTuple(args, "s#s#i:record", &label, &label_len, &id, &id_len, &ordinal))
        return NULL;
    static const char *const labels[] = {"caff\xc3\xa8", "\xe7\xb7\x91"};
    static const char *const ids[] = {"item-a", "item-b"};
    if (ordinal < 0 || ordinal > 1 || callbacks != (unsigned)ordinal ||
        label_len != (Py_ssize_t)strlen(labels[ordinal]) ||
        id_len != (Py_ssize_t)strlen(ids[ordinal]) ||
        memcmp(label, labels[ordinal], (size_t)label_len) != 0 ||
        memcmp(id, ids[ordinal], (size_t)id_len) != 0) {
        PyErr_SetString(PyExc_ValueError, "unexpected synthetic callback arguments");
        return NULL;
    }
    ++callbacks;
    LOG("KODI_PY_CORE_CALLBACK ordinal=%d utf8_bytes=%d id_bytes=%d\n", ordinal, (int)label_len, (int)id_len);
    return PyLong_FromLong(100 + ordinal);
}
static PyMethodDef methods[] = {{"record", record, METH_VARARGS, "Synthetic callback only"}, {NULL, NULL, 0, NULL}};
static struct PyModuleDef module = {PyModuleDef_HEAD_INIT, "wiiu_probe", "Synthetic offline C boundary", -1, methods, NULL, NULL, NULL, NULL};
static PyObject *PyInit_wiiu_probe(void) { return PyModule_Create(&module); }

static int status_ok(PyStatus status, const char *step)
{
    if (!PyStatus_Exception(status)) return 1;
#ifdef KODI_PY_CORE_ALLOC_TRACE
    LOG("KODI_PY_ALLOC_STATUS step=%s func=%s type=%d exitcode=%d\n",step,
        status.func ? status.func : "(none)",(int)status._type,status.exitcode);
#endif
    LOG("KODI_PY_CORE_FAIL step=%s error=%s\n", step, status.err_msg ? status.err_msg : "exit");
    return 0;
}

static int run_probe(void)
{
    if (PyImport_AppendInittab("wiiu_probe", PyInit_wiiu_probe) != 0) {
        LOG("KODI_PY_CORE_FAIL inittab\n"); return 1;
    }
    PyImport_FrozenModules = probe_frozen;
    PyPreConfig pre;
    PyPreConfig_InitIsolatedConfig(&pre);
    pre.utf8_mode = 1;
    pre.configure_locale = 0;
    if (!status_ok(Py_PreInitialize(&pre), "preinitialize")) return 2;
#ifdef KODI_PY_CORE_ALLOC_TRACE
    trace_install();
#endif
    PyConfig config;
    PyConfig_InitIsolatedConfig(&config);
    config.site_import = 0;
    config.user_site_directory = 0;
    config.install_signal_handlers = 0;
    config.write_bytecode = 0;
    config.configure_c_stdio = 0;
    config.pathconfig_warnings = 0;
    config.module_search_paths_set = 1;
    /* Deterministic isolated test only. Not a source of secure randomness. */
    config.use_hash_seed = 1;
    config.hash_seed = 123456;
    if (!status_ok(PyConfig_SetString(&config, &config.program_name, L"kodi-wiiu-offline-probe"), "program_name") ||
        !status_ok(PyWideStringList_Append(&config.module_search_paths, L"/__kodi_wiiu_offline__"), "module_path")) {
        PyConfig_Clear(&config); return 3;
    }
#ifdef KODI_PY_CORE_ALLOC_TRACE
    trace_snapshot("before_initialize");
#endif
    PyStatus status = Py_InitializeFromConfig(&config);
#ifdef KODI_PY_CORE_ALLOC_TRACE
    trace_snapshot("after_initialize");
#endif
    PyConfig_Clear(&config);
    if (!status_ok(status, "initialize")) return 4;
    LOG("KODI_PY_CORE_INIT version=%s platform=%s isolated=1\n", Py_GetVersion(), Py_GetPlatform());
    PyObject *probe = PyImport_ImportModule("kodi_wiiu_offline_probe");
    PyObject *run = probe ? PyObject_GetAttrString(probe, "run") : NULL;
    PyObject *value = run ? PyObject_CallNoArgs(run) : NULL;
    int ok = value && PyTuple_CheckExact(value) && PyTuple_GET_SIZE(value) == 2 &&
             PyLong_AsLong(PyTuple_GET_ITEM(value, 0)) == 100 &&
             PyLong_AsLong(PyTuple_GET_ITEM(value, 1)) == 101 && callbacks == 2 && !PyErr_Occurred();
    if (!ok) { PyErr_Print(); LOG("KODI_PY_CORE_FAIL execute callbacks=%u\n", callbacks); }
    Py_XDECREF(value); Py_XDECREF(run); Py_XDECREF(probe);
    int final = Py_FinalizeEx();
    PyImport_FrozenModules = NULL;
    if (!ok || final != 0) { LOG("KODI_PY_CORE_FAIL finalize=%d\n", final); return 5; }
    LOG("KODI_PY_CORE_PASS frozen_import=1 strict_utf8=1 callback=2 negative=2 finalize=0\n");
    return 0;
}

int main(void)
{
#ifdef __WIIU__
    WHBProcInit();
    /* The real provider must exist before any Python initialization/TSS API. */
    int rc;
    if (!WiiUTssInit()) {
        LOG("KODI_PY_CORE_FAIL step=tss_init\n");
        rc=6;
    } else {
        LOG("KODI_PY_TSS_INTEG_INIT installed=1\n");
        rc=run_probe();
        /* run_probe owns original Py_FinalizeEx on the initialized path.
         * On a failed partial initialization, never force-delete any keys. */
        struct WiiUTssStats before=WiiUTssSnapshot();
        LOG("KODI_PY_TSS_INTEG_STATE stage=after_python keys=%u records=%u cleanups=%u\n",
            before.keys,before.records,before.cleanups);
        bool cleaned=WiiUTssCleanupCurrent();
        struct WiiUTssStats after=WiiUTssSnapshot();
        bool stopped=WiiUTssShutdown();
        LOG("KODI_PY_TSS_INTEG_SHUTDOWN cleanup=%u keys=%u records=%u cleanups=%u stopped=%u\n",
            (unsigned)cleaned,after.keys,after.records,after.cleanups,(unsigned)stopped);
        if (rc==0 && (!cleaned || !stopped || after.keys || after.records || !after.cleanups)) {
            LOG("KODI_PY_CORE_FAIL step=tss_shutdown\n");
            rc=7;
        }
    }
#else
    int rc=run_probe();
#endif
    LOG("KODI_PY_CORE_EXIT rc=%d\n",rc);
#ifdef __WIIU__
    WHBProcShutdown();
#endif
    return rc;
}
