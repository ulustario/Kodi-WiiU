/* SPDX-License-Identifier: GPL-2.0-or-later */
#include "wiiu_tss.h"
#include <coreinit/debug.h>
#include <coreinit/thread.h>
#include <whb/proc.h>
#include <errno.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdint.h>
static pthread_key_t shared;
static int parent_value, child_value, poison;
static atomic_uint chained;
static void Previous(OSThread *thread, void *stack)
{
    (void)stack;
    if (thread==OSGetCurrentThread() && !OSGetThreadSpecific(OS_THREAD_SPECIFIC_13)) ++chained;
}
static void UnsupportedDestructor(void *p){(void)p;}
static void *Worker(void *unused)
{
    (void)unused;
    OSThread *me=OSGetCurrentThread();
    if (!me || OSGetThreadSpecific(OS_THREAD_SPECIFIC_13) || pthread_getspecific(shared)) return (void *)(uintptr_t)1;
    if (OSSetThreadCleanupCallback(me,Previous)) return (void *)(uintptr_t)2;
    if (pthread_setspecific(shared,&child_value) || pthread_getspecific(shared)!=&child_value) return (void *)(uintptr_t)3;
    return NULL;
}
static int Run(void)
{
    OSSetThreadSpecific(OS_THREAD_SPECIFIC_13,&poison);
    if (WiiUTssInit() || OSGetThreadSpecific(OS_THREAD_SPECIFIC_13)!=&poison) return 1;
    OSSetThreadSpecific(OS_THREAD_SPECIFIC_13,NULL);
    if (!WiiUTssInit() || WiiUTssInit()) return 2;
    pthread_key_t denied=0;int unsupported=pthread_key_create(&denied,UnsupportedDestructor);
    if (unsupported!=ENOTSUP || WiiUTssSnapshot().keys) return 3;
    if (pthread_key_create(&shared,NULL) || pthread_getspecific(shared)) return 4;
    OSSetThreadSpecific(OS_THREAD_SPECIFIC_13,&poison);
    if (pthread_setspecific(shared,&parent_value)!=EBUSY || pthread_getspecific(shared) || OSGetThreadSpecific(OS_THREAD_SPECIFIC_13)!=&poison) return 5;
    OSSetThreadSpecific(OS_THREAD_SPECIFIC_13,NULL);
    if (pthread_setspecific(shared,&parent_value)||pthread_getspecific(shared)!=&parent_value) return 6;
    pthread_t thread;void *result=(void *)(uintptr_t)99;
    if (pthread_create(&thread,NULL,Worker,NULL)||pthread_join(thread,&result)||result) return 7;
    struct WiiUTssStats stats=WiiUTssSnapshot();
    if (stats.keys!=1||stats.records!=1||stats.cleanups!=1||chained!=1||pthread_getspecific(shared)!=&parent_value) return 8;
    OSReport("KODI_PY_TSS_THREAD keys=1 records=1 cleanups=1 chained=1 separate=1 destructor_unsupported=1\n");
    pthread_key_t old=shared;
    if (pthread_key_delete(old)||pthread_getspecific(old)||pthread_setspecific(old,&parent_value)!=EINVAL||pthread_key_delete(old)!=EINVAL) return 9;
    if (pthread_key_create(&shared,NULL)||shared==old||pthread_getspecific(shared)||pthread_getspecific(old)) return 10;
    pthread_key_t extra[31];
    for (unsigned i=0;i<31;++i) if(pthread_key_create(&extra[i],NULL)) return 11;
    if (pthread_key_create(&denied,NULL)!=EAGAIN||WiiUTssSnapshot().keys!=32) return 12;
    for (unsigned i=0;i<31;++i) if(pthread_key_delete(extra[i])) return 13;
    if (pthread_setspecific(shared,&parent_value)||pthread_setspecific(shared,NULL)||pthread_getspecific(shared)||pthread_key_delete(shared)) return 14;
    if (!WiiUTssCleanupCurrent()||OSGetThreadSpecific(OS_THREAD_SPECIFIC_13)) return 15;
    stats=WiiUTssSnapshot();
    if (stats.keys||stats.records||stats.cleanups!=2||!WiiUTssShutdown()) return 16;
    pthread_key_t retired=shared,restarted=0;
    if (!WiiUTssInit()||pthread_key_create(&restarted,NULL)||restarted==retired||pthread_setspecific(retired,&parent_value)!=EINVAL||pthread_key_delete(restarted)||!WiiUTssShutdown()) return 17;
    OSReport("KODI_PY_TSS_PASS generation=1 capacity=32 collision=1 keys=0 records=0 cleanups=2\n");
    return 0;
}
int main(void){WHBProcInit();int rc=Run();OSReport("KODI_PY_TSS_EXIT rc=%d\n",rc);WHBProcShutdown();return rc;}
