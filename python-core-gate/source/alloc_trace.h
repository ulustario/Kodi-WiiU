/* Optional diagnostic: observe the original CPython allocators without changing
 * their behavior, memory, return values, or context. No allocation from tracing. */
#ifndef KODI_PY_CORE_ALLOC_TRACE_H
#define KODI_PY_CORE_ALLOC_TRACE_H
#include <stdatomic.h>
#include <stdint.h>

struct alloc_trace_domain {
    PyMemAllocatorEx previous;
    const char *name;
    atomic_uint allocs, callocs, reallocs, frees, failures;
    atomic_uint first_kind, first_n, first_size;
};
static struct alloc_trace_domain alloc_trace_domains[3];
static unsigned trace_size(size_t value)
{
#if SIZE_MAX > UINT32_MAX
    return value > UINT32_MAX ? UINT32_MAX : (unsigned)value;
#else
    return (unsigned)value;
#endif
}
static void trace_failure(struct alloc_trace_domain *d, unsigned kind, size_t n, size_t size)
{
    if (atomic_fetch_add_explicit(&d->failures, 1, memory_order_relaxed) == 0) {
        atomic_store_explicit(&d->first_kind, kind, memory_order_relaxed);
        atomic_store_explicit(&d->first_n, trace_size(n), memory_order_relaxed);
        atomic_store_explicit(&d->first_size, trace_size(size), memory_order_relaxed);
    }
}
static void *trace_malloc(void *ctx, size_t size)
{
    struct alloc_trace_domain *d = ctx;
    atomic_fetch_add_explicit(&d->allocs, 1, memory_order_relaxed);
    void *value = d->previous.malloc(d->previous.ctx,size);
    if (!value) trace_failure(d,1,1,size);
    return value;
}
static void *trace_calloc(void *ctx, size_t n, size_t size)
{
    struct alloc_trace_domain *d = ctx;
    atomic_fetch_add_explicit(&d->callocs, 1, memory_order_relaxed);
    void *value = d->previous.calloc(d->previous.ctx,n,size);
    if (!value) trace_failure(d,2,n,size);
    return value;
}
static void *trace_realloc(void *ctx, void *ptr, size_t size)
{
    struct alloc_trace_domain *d = ctx;
    atomic_fetch_add_explicit(&d->reallocs, 1, memory_order_relaxed);
    void *value = d->previous.realloc(d->previous.ctx,ptr,size);
    if (!value) trace_failure(d,3,1,size);
    return value;
}
static void trace_free(void *ctx, void *ptr)
{
    struct alloc_trace_domain *d = ctx;
    atomic_fetch_add_explicit(&d->frees, 1, memory_order_relaxed);
    d->previous.free(d->previous.ctx,ptr);
}
static void trace_install(void)
{
    static const PyMemAllocatorDomain domains[] = {PYMEM_DOMAIN_RAW,PYMEM_DOMAIN_MEM,PYMEM_DOMAIN_OBJ};
    static const char *const names[] = {"raw","mem","obj"};
    for (unsigned i=0;i<3;i++) {
        struct alloc_trace_domain *d = &alloc_trace_domains[i];
        d->name=names[i];
        PyMem_GetAllocator(domains[i],&d->previous);
        PyMemAllocatorEx hooks = {d,trace_malloc,trace_calloc,trace_realloc,trace_free};
        PyMem_SetAllocator(domains[i],&hooks);
    }
    LOG("KODI_PY_ALLOC_DIAG installed=3 delegates=original\n");
}
static void trace_snapshot(const char *step)
{
    for (unsigned i=0;i<3;i++) {
        struct alloc_trace_domain *d=&alloc_trace_domains[i];
        LOG("KODI_PY_ALLOC_DIAG step=%s domain=%s malloc=%u calloc=%u realloc=%u free=%u failures=%u first_kind=%u first_n=%u first_size=%u\n",
            step,d->name,atomic_load(&d->allocs),atomic_load(&d->callocs),atomic_load(&d->reallocs),
            atomic_load(&d->frees),atomic_load(&d->failures),atomic_load(&d->first_kind),
            atomic_load(&d->first_n),atomic_load(&d->first_size));
    }
}
#endif
