// SPDX-License-Identifier: GPL-2.0-or-later
#include "ring_ledger.hpp"
#include <cassert>
#include <cstdio>
using namespace kodiwiiu::axplan;
constexpr unsigned N=9216,Q=144,G=320;
Cursor cur(std::uint64_t n){return {static_cast<std::uint32_t>(n/N),static_cast<std::uint32_t>(n%N)};}
Observation obs(std::uint64_t l,std::uint64_t r){return {cur(l),cur(r)};}
void prep(Ledger& x){auto w=x.reserve(N/2);assert(w.frames==N/2&&w.first==N/2&&!w.second);assert(x.commit(w)&&x.start());}
int main(){
  Ledger x(N,Q,G);prep(x);
  unsigned split=0;std::uint64_t absolute=0;
  for(unsigned i=0;i<200;++i){
    // Seguono osservazioni numeriche inventate, solo per test aritmetico.
    absolute+=Q;
    assert(x.observe(obs(absolute,absolute+(i%2?Q:0))));
    auto w=x.reserve(400);assert(w.frames%32==0&&w.frames<=400);
    if(w.frames){assert(w.begin==x.written()&&w.first+w.second==w.frames);split+=w.second!=0;assert(x.observe(obs(absolute,absolute+(i%2?Q:0))));assert(x.commit(w));}
    assert(x.queued()<=N-G&&x.written()-x.ahead()>=G);
  }
  assert(x.consumed()>=3ull*N&&split>0&&x.stop());
  Ledger wrap(N,Q,G);prep(wrap);
  for(unsigned n=Q;n<N;n+=Q){assert(wrap.observe(obs(n,n)));auto w=wrap.reserve(160);if(w.frames){assert(wrap.observe(obs(n,n)));assert(wrap.commit(w));}}
  assert(wrap.observe(obs(N-Q,N))); // una voce ha già attraversato wrap
  assert(wrap.consumed()==N-Q&&wrap.ahead()==N);
  Ledger under(N,Q,G);prep(under);assert(!under.observe(obs(N/2-G+1,N/2-G+1))&&under.state()==State::Fault);
  Ledger skew(N,Q,G);prep(skew);assert(!skew.observe(obs(0,2*Q+1)));
  Ledger backwards(N,Q,G);prep(backwards);assert(backwards.observe(obs(Q,Q)));assert(!backwards.observe(obs(Q-1,Q)));
  Ledger stale(N,Q,G);prep(stale);assert(!stale.observe(obs(N,N)));
  Ledger bad(N,Q,G);prep(bad);assert(!bad.observe({{0,N},{0,0}}));
  Ledger tamper(N,Q,G);prep(tamper);auto res=tamper.reserve(224);assert(res.frames==224);res.first--;assert(!tamper.commit(res));
  Ledger over(N,Q,G);auto full=over.reserve(N*2);assert(full.frames==N-G);assert(over.commit(full));assert(!over.reserve(32).frames);assert(over.start());
  Ledger shortfill(N,Q,G);auto w=shortfill.reserve(32);assert(shortfill.commit(w));assert(!shortfill.start());
  Ledger nofresh(N,Q,G);prep(nofresh);auto unconfirmed=nofresh.reserve(224);assert(!nofresh.commit(unconfirmed));
  Ledger race(N,Q,G);prep(race);auto r=race.reserve(224);assert(r.frames);assert(!race.observe(obs(N/2-G+1,N/2-G+1)));assert(!race.commit(r));
  Ledger shape(N-1,Q,G);assert(shape.state()==State::Fault);
  std::puts("KODI_AX_RING_LEDGER_HOST_PASS (solo aritmetica; DMA e wrap reali non verificati)");
}
