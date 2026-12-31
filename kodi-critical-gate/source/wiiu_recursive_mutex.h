// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <coreinit/mutex.h>
namespace XbmcThreads
{
// OSMutex è ricorsivo per specifica WUT, con owner e contatore nativi.
// Il CountingLockable originale usa solo il contratto lock/try_lock/unlock.
// API pthread native_handle e priorità ereditaria non verificate.
class CWiiURecursiveMutex
{
  OSMutex m_mutex{};
public:
  CWiiURecursiveMutex(){OSInitMutex(&m_mutex);}
  CWiiURecursiveMutex(const CWiiURecursiveMutex&)=delete;
  CWiiURecursiveMutex& operator=(const CWiiURecursiveMutex&)=delete;
  void lock(){OSLockMutex(&m_mutex);}
  bool try_lock(){return OSTryLockMutex(&m_mutex)!=0;}
  void unlock(){OSUnlockMutex(&m_mutex);}
};
}
