// SPDX-License-Identifier: GPL-2.0-or-later
#include "critical_probe.hpp"
#include "threads/CriticalSection.h"
#include <atomic>
#include <mutex>
#include <thread>
#include <cstdio>
namespace kodi_critical {
namespace {
struct Test{
 Output out;unsigned checks=0,failed=0;
 void check(const char* label,bool ok){++checks;if(!ok)++failed;out(std::string("KODI_CRITICAL_CHECK ")+label+" "+(ok?"PASS":"FAIL"));}
};
bool wait_at_least(const std::atomic<int>& state,int target){
 for(unsigned n=0;n<1000000;++n){
  if(state.load(std::memory_order_acquire)>=target)return true;
  std::this_thread::yield();
 }
 return false;
}
}
bool Run(Output out){
 Test t{out};
 CCriticalSection cs;
 t.check("initial",!cs.IsLocked());
 cs.lock();
 t.check("first_lock",cs.IsLocked());
 cs.lock();const bool recursive=cs.try_lock();
 t.check("recursive_try",recursive&&cs.IsLocked());
 const unsigned partial=cs.exit(1);
 t.check("exit_leave_one",partial==2&&cs.IsLocked());
 cs.restore(partial);
 const unsigned all=cs.exit();
 t.check("exit_all",all==3&&!cs.IsLocked());
 cs.restore(all);
 t.check("restore_all",cs.IsLocked());
 // Rilascia esattamente il numero restituito dal metodo originale.
 for(unsigned n=0;n<all;++n)cs.unlock();
 t.check("balanced",!cs.IsLocked());
 const unsigned unlocked=cs.exit();
 t.check("exit_unlocked",unlocked==0&&!cs.IsLocked());
 {
  std::lock_guard<CCriticalSection> guard(cs);
  t.check("guard_owned",cs.IsLocked());
 }
 t.check("guard_released",!cs.IsLocked());
 // Due thread reali: la prima e la seconda try_lock devono fallire
 // mentre il proprietario tiene rispettivamente due e una ricorsione.
 // Le variabili atomiche evitano data race anche in caso di regressione.
 cs.lock();cs.lock();
 std::atomic<int> state{0}, payload{0};
 std::atomic<bool> denied1{false},denied2{false}, acquired{false}, workerOwned{false},workerBalanced{false};
 std::thread worker([&]{
  bool got=cs.try_lock();denied1.store(!got);
  if(got)cs.unlock();
  state.store(1,std::memory_order_release);
  if(!wait_at_least(state,2)){state.store(5,std::memory_order_release);return;}
  got=cs.try_lock();denied2.store(!got);
  if(got)cs.unlock();
  state.store(3,std::memory_order_release);
  // Questo lock è il vero percorso bloccante del sistema.
  {
   std::lock_guard<CCriticalSection> guard(cs);
   acquired.store(true);
   workerOwned.store(cs.IsLocked());
   payload.store(73);
  }
  workerBalanced.store(!cs.IsLocked());
  state.store(4,std::memory_order_release);
 });
 const bool first=wait_at_least(state,1);
 t.check("denied_depth_two",first&&denied1.load()&&payload.load()==0);
 cs.unlock();
 state.store(2,std::memory_order_release);
 const bool second=wait_at_least(state,3);
 t.check("denied_depth_one",second&&denied2.load()&&!acquired.load()&&payload.load()==0&&cs.IsLocked());
 cs.unlock();
 worker.join();
 t.check("blocking_acquire",state.load()==4&&acquired.load()&&workerOwned.load()&&payload.load()==73);
 t.check("worker_released",workerBalanced.load()&&!cs.IsLocked());
 const bool reacquire=cs.try_lock();
 t.check("reacquire",reacquire&&cs.IsLocked());
 if(reacquire)cs.unlock();
 t.check("final_unlocked",!cs.IsLocked());
 char line[128];std::snprintf(line,sizeof(line),"KODI_CRITICAL_RESULT checks=%u failure=%u",t.checks,t.failed);out(line);
 return t.checks==16&&t.failed==0;
}
}
