// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include "utils/Geometry.h"
namespace kodi_dirty_policy {
// Configurazione esplicita fornita dall'applicazione; nessun servizio fittizio.
struct Policy {int algorithm; bool visualize; CRect viewport;};
const Policy& Current();
class Scope {
public:
 explicit Scope(const Policy& p);~Scope();
 Scope(const Scope&)=delete;Scope& operator=(const Scope&)=delete;
private:const Policy* previous;
};
}
