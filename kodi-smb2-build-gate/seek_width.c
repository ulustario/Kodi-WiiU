// SPDX-License-Identifier: GPL-2.0-or-later
// Solo modello numerico offline del limite WinSock/Windows VFS Omega.
// Nessuna funzione libsmb2 o connessione viene invocata.
#include <errno.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
int main(void)
{
    const int64_t good=INT64_C(0xFFFFFFEA);
    const int32_t narrowed=(int32_t)good;
    const int64_t good_large=INT64_C(0x100000020);
    /* Il vecchio SMBSession usa int ret per un risultato int64_t. */
    if(good<0||narrowed!=-EINVAL||good_large<0||(int32_t)good_large==good_large)
        return 1;
    printf("seek-width-check valid=%" PRId64 " narrowed=%" PRId32 " large=%" PRId64 " failures=0\n",
           good,narrowed,good_large);
    return 0;
}
