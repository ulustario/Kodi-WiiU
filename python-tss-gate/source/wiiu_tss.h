/* SPDX-License-Identifier: GPL-2.0-or-later */
#pragma once
#include <stdbool.h>
#include <stdint.h>
/* Chiamare prima di qualsiasi API pthread TSS; tutti i thread devono essere
 * terminati prima dello shutdown. Profilo autonomo con slot applicativo 13. */
bool WiiUTssInit(void);
bool WiiUTssShutdown(void);
/* Pulizia esplicita sul thread principale dopo Py_FinalizeEx. */
bool WiiUTssCleanupCurrent(void);
struct WiiUTssStats { unsigned keys, records, cleanups; };
struct WiiUTssStats WiiUTssSnapshot(void);
