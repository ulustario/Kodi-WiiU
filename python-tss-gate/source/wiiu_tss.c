/* SPDX-License-Identifier: GPL-2.0-or-later */
/* Provider limitato ai key pthread con destructor NULL (CPython 3.11.7).
 * Lo slot applicativo 13 è riservato esclusivamente da questo RPX.
 * Nessuna sostituzione di pthread, allocator, errno o API di sistema. */
#include "wiiu_tss.h"
#include <coreinit/thread.h>
#include <coreinit/mutex.h>
#include <coreinit/memdefaultheap.h>
#include <errno.h>
#include <stddef.h>
#include <string.h>
#include <pthread.h>
_Static_assert(sizeof(pthread_key_t)==sizeof(uint32_t),"ABI key libsysbase PPC32");
#define COUNT 32
#define INDEX_MASK 31u
#define GEN_MAX (INT32_MAX >> 5) /* compatibile con PyThread_create_key storico */
#define SLOT OS_THREAD_SPECIFIC_13
struct Key { uint32_t generation; bool live; };
struct Value { uint32_t generation; const void *value; };
struct ThreadRecord {
    OSThread *owner;
    OSThreadCleanupCallbackFn previous;
    struct ThreadRecord *next;
    struct Value slots[COUNT];
};
static OSMutex lock;
static bool ready;
static struct Key keys[COUNT];
static struct ThreadRecord *records;
static unsigned key_count, record_count, cleanups;
static void OnExit(OSThread *thread, void *stack);

/* Lo slot è una prova di identità, non viene mai dereferenziato prima del
 * riconoscimento nella lista di allocazioni possedute. */
static struct ThreadRecord *FindRecord(OSThread *owner, void *slot)
{
    for (struct ThreadRecord *r=records;r;r=r->next)
        if (r==slot && r->owner==owner) return r;
    return NULL;
}
static bool ValidKey(uint32_t key)
{
    unsigned i=key&INDEX_MASK;
    return keys[i].live && keys[i].generation==(key>>5);
}
static struct ThreadRecord *CreateRecord(OSThread *owner)
{
    struct ThreadRecord *r=MEMAllocFromDefaultHeap(sizeof(*r));
    if (!r) return NULL;
    memset(r,0,sizeof(*r));r->owner=owner;
    r->previous=OSSetThreadCleanupCallback(owner,OnExit);
    if (r->previous==OnExit) {
        /* Slot/callback già in uso da un contesto sconosciuto. */
        OSSetThreadCleanupCallback(owner,r->previous);
        MEMFreeToDefaultHeap(r);return NULL;
    }
    r->next=records;records=r;++record_count;
    OSSetThreadSpecific(SLOT,r);
    return r;
}
static bool Cleanup(OSThread *owner, OSThreadCleanupCallbackFn *previous)
{
    *previous=NULL;
    if (!ready || !owner || owner!=OSGetCurrentThread()) return false;
    OSLockMutex(&lock);
    void *slot=OSGetThreadSpecific(SLOT);
    if (!slot) { OSUnlockMutex(&lock);return true; }
    struct ThreadRecord *r=FindRecord(owner,slot);
    if (!r) { OSUnlockMutex(&lock);return false; }
    struct ThreadRecord **p=&records;
    while (*p && *p!=r) p=&(*p)->next;
    if (*p!=r) { OSUnlockMutex(&lock);return false; }
    /* Nessun destructor utente è accettato. Pulizia reale del record;
     * ripristino callback prima di concatenarlo, fuori dal nostro mutex. */
    *p=r->next;--record_count;++cleanups;*previous=r->previous;
    OSSetThreadSpecific(SLOT,NULL);
    OSSetThreadCleanupCallback(owner,r->previous);
    OSUnlockMutex(&lock);
    MEMFreeToDefaultHeap(r);
    return true;
}
static void OnExit(OSThread *thread, void *stack)
{
    OSThreadCleanupCallbackFn previous=NULL;
    if (Cleanup(thread,&previous) && previous) previous(thread,stack);
}
bool WiiUTssInit(void)
{
    if (ready || !OSGetCurrentThread() || OSGetThreadSpecific(SLOT)) return false;
    OSInitMutex(&lock);records=NULL;
    /* Le generazioni non vengono azzerate, nemmeno dopo uno shutdown. */
    key_count=record_count=cleanups=0;ready=true;return true;
}
bool WiiUTssCleanupCurrent(void)
{
    OSThreadCleanupCallbackFn previous=NULL;
    return Cleanup(OSGetCurrentThread(),&previous); /* non termina il thread */
}
struct WiiUTssStats WiiUTssSnapshot(void)
{
    struct WiiUTssStats s={0};
    if (!ready) return s;
    OSLockMutex(&lock);s=(struct WiiUTssStats){key_count,record_count,cleanups};OSUnlockMutex(&lock);return s;
}
bool WiiUTssShutdown(void)
{
    if (!ready || !WiiUTssCleanupCurrent()) return false;
    OSLockMutex(&lock);bool ok=!records && !record_count && !key_count;
    if (ok) ready=false;
    OSUnlockMutex(&lock);return ok;
}
/* ABI dei quattro provider deboli effettivamente richiesti da libsysbase. */
int __syscall_tls_create(uint32_t *key, void (*destructor)(void *))
{
    if (!ready || !key) return EINVAL;
    if (destructor) return ENOTSUP;
    OSLockMutex(&lock);
    for (unsigned i=0;i<COUNT;++i) {
        if (!keys[i].live && keys[i].generation<GEN_MAX) {
            ++keys[i].generation;keys[i].live=true;++key_count;
            *key=(keys[i].generation<<5)|i;OSUnlockMutex(&lock);return 0;
        }
    }
    OSUnlockMutex(&lock);return EAGAIN;
}
int __syscall_tls_set(uint32_t key, const void *value)
{
    if (!ready) return EINVAL;
    OSThread *owner=OSGetCurrentThread();if (!owner) return EINVAL;
    OSLockMutex(&lock);
    if (!ValidKey(key)) { OSUnlockMutex(&lock);return EINVAL; }
    void *slot=OSGetThreadSpecific(SLOT);
    struct ThreadRecord *r=FindRecord(owner,slot);
    if (slot && !r) { OSUnlockMutex(&lock);return EBUSY; }
    if (!r && value) {
        r=CreateRecord(owner);
        if (!r) { OSUnlockMutex(&lock);return ENOMEM; }
    }
    if (r) r->slots[key&INDEX_MASK]=(struct Value){key>>5,value};
    OSUnlockMutex(&lock);return 0;
}
void *__syscall_tls_get(uint32_t key)
{
    if (!ready) return NULL;
    OSThread *owner=OSGetCurrentThread();if (!owner) return NULL;
    const void *value=NULL;
    OSLockMutex(&lock);
    if (ValidKey(key)) {
        struct ThreadRecord *r=FindRecord(owner,OSGetThreadSpecific(SLOT));
        if (r && r->slots[key&INDEX_MASK].generation==(key>>5)) value=r->slots[key&INDEX_MASK].value;
    }
    OSUnlockMutex(&lock);return (void *)value;
}
int __syscall_tls_delete(uint32_t key)
{
    if (!ready) return EINVAL;
    OSLockMutex(&lock);
    if (!ValidKey(key)) { OSUnlockMutex(&lock);return EINVAL; }
    unsigned i=key&INDEX_MASK;keys[i].live=false;--key_count;
    /* Rimuove tutti i valori di questa generazione, senza destructor. */
    for (struct ThreadRecord *r=records;r;r=r->next)
        r->slots[i]=(struct Value){0,NULL};
    OSUnlockMutex(&lock);return 0;
}
