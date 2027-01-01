// SPDX-License-Identifier: GPL-2.0-or-later
#include "dirty_policy.hpp"
#include <cstdlib>
namespace kodi_dirty_policy {
namespace {const Policy* policy=nullptr;}
const Policy& Current(){if(!policy)std::abort();return *policy;}
Scope::Scope(const Policy& p):previous(policy){policy=&p;}
Scope::~Scope(){policy=previous;}
}
