#include <coreinit/debug.h>
#include <stdint.h>

_Static_assert(sizeof(void *) == 4, "ABI PPC32 richiesta");
#if !defined(__BYTE_ORDER__) || __BYTE_ORDER__ != __ORDER_BIG_ENDIAN__
#error "ABI PowerPC big-endian richiesta"
#endif

// Registri e word fissati per riprodurre le istruzioni reali del libstdc++.
// Input veri in r10/r9; il compilatore non può cancellare lo asm volatile.
// Non è una sostituzione del codice Kodi né una disattivazione delle trap.
#if defined(PROBE_tw) || defined(PROBE_tw_taken)
__attribute__((noinline)) static void execute_tw(uint32_t lhs, uint32_t rhs)
{
    register uint32_t r10 __asm__("r10") = lhs;
    register uint32_t r9 __asm__("r9") = rhs;
    __asm__ volatile(".long 0x7c8a4808" : : "r"(r10), "r"(r9) : "memory");
}
#elif defined(PROBE_twi) || defined(PROBE_twi_taken)
__attribute__((noinline)) static void execute_twi(uint32_t value)
{
    register uint32_t r9 __asm__("r9") = value;
    __asm__ volatile(".long 0x0c890000" : : "r"(r9) : "memory");
}
#endif

int main(void)
{
#if defined(PROBE_control)
    OSReport("KODI_TRAP_PROBE BEGIN case=control\n");
    volatile uint32_t value = 1;
    OSReport("KODI_TRAP_PROBE BEFORE case=control lhs=%u rhs=2147483647\n", (unsigned)value);
    if (value != 1) return 3;
    OSReport("KODI_TRAP_PROBE AFTER case=control\n");
    OSReport("KODI_TRAP_PROBE PASS case=control rc=0\n");
#elif defined(PROBE_tw)
    OSReport("KODI_TRAP_PROBE BEGIN case=tw\n");
    OSReport("KODI_TRAP_PROBE BEFORE case=tw lhs=1 rhs=2147483647\n");
    execute_tw(1, UINT32_C(2147483647));
    OSReport("KODI_TRAP_PROBE AFTER case=tw\n");
    OSReport("KODI_TRAP_PROBE PASS case=tw rc=0\n");
#elif defined(PROBE_twi)
    OSReport("KODI_TRAP_PROBE BEGIN case=twi\n");
    OSReport("KODI_TRAP_PROBE BEFORE case=twi lhs=1 rhs=0\n");
    execute_twi(1);
    OSReport("KODI_TRAP_PROBE AFTER case=twi\n");
    OSReport("KODI_TRAP_PROBE PASS case=twi rc=0\n");
#elif defined(PROBE_tw_taken)
    OSReport("KODI_TRAP_PROBE BEGIN case=tw_taken\n");
    OSReport("KODI_TRAP_PROBE BEFORE case=tw_taken lhs=1 rhs=1\n");
    execute_tw(1,1);
    OSReport("KODI_TRAP_PROBE ERROR_TAKEN_CONTINUED case=tw_taken\n");
    return 4;
#elif defined(PROBE_twi_taken)
    OSReport("KODI_TRAP_PROBE BEGIN case=twi_taken\n");
    OSReport("KODI_TRAP_PROBE BEFORE case=twi_taken lhs=0 rhs=0\n");
    execute_twi(0);
    OSReport("KODI_TRAP_PROBE ERROR_TAKEN_CONTINUED case=twi_taken\n");
    return 4;
#else
#error "Specificare un solo caso"
#endif
    return 0;
}
