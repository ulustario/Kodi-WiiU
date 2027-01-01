// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <algorithm>
#include <cstdint>
#include <limits>
namespace kodiwiiu::axplan {
// Solo modello host: nessun accesso DMA, callback o clock sintetizzato.
// Il worker futuro legge ogni coppia offset/loop stabile da AX; la guardia
// scelta qui è un'ipotesi da validare sull'hardware, non un limite documentato.
constexpr unsigned AlignmentFrames=32; // 64B PCM16 per plane
struct Cursor {std::uint32_t loops{},offset{};};
struct Observation {Cursor left,right;};
struct Reservation {std::uint64_t begin{};unsigned frames{},first{},second{};};
enum class State { Priming,Running,Fault,Stopped };
class Ledger {
public:
  Ledger(unsigned capacity,unsigned quantum,unsigned guard):capacity_(capacity),quantum_(quantum),guard_(guard){
    if(!capacity||!quantum||!guard||capacity%AlignmentFrames||capacity%quantum||guard%AlignmentFrames||guard<quantum||std::uint64_t(guard)*4>=capacity)state_=State::Fault;
  }
  State state()const{return state_;}
  std::uint64_t consumed()const{return std::min(left_,right_);}
  std::uint64_t ahead()const{return std::max(left_,right_);}
  std::uint64_t written()const{return write_;}
  std::uint64_t queued()const{return write_>=consumed()?write_-consumed():0;}
  bool start(){if(state_!=State::Priming||pending_||write_<capacity_/2)return fail();state_=State::Running;return true;}
  bool observe(const Observation& o){
    if(state_!=State::Running)return fail();
    if(o.left.offset>=capacity_||o.right.offset>=capacity_)return fail();
    const std::uint64_t l=std::uint64_t(o.left.loops)*capacity_+o.left.offset,r=std::uint64_t(o.right.loops)*capacity_+o.right.offset;
    if(l<left_||r<right_||std::max(l,r)-std::min(l,r)>2ull*quantum_)return fail();
    // Se entrambe le letture saltano un giro, il producer non può aver
    // mantenuto proprietà e margine: mai dedurre wrap multipli dal wall time.
    if(l-left_>=capacity_||r-right_>=capacity_)return fail();
    left_=l;right_=r;
    if(observation_epoch_==std::numeric_limits<std::uint64_t>::max())return fail();
    ++observation_epoch_;
    if(ahead()>write_||write_-ahead()<guard_||write_-consumed()>capacity_-guard_)return fail();
    return true;
  }
  Reservation reserve(unsigned requested){
    if((state_!=State::Priming&&state_!=State::Running)||pending_)return {};
    const auto used=write_-consumed();
    // Il produttore H/W non può essere raggiunto dal lato write né prima
    // né dopo wrap: mantenere guardia anche sulla parte non ancora libera.
    if(used>capacity_-guard_){fail();return {};}
    auto count=std::min<std::uint64_t>(requested,capacity_-guard_-used);
    count-=count%AlignmentFrames;
    if(!count)return {};
    if(write_>std::numeric_limits<std::uint64_t>::max()-count){fail();return {};}
    pending_=true;reserved_=static_cast<unsigned>(count);reservation_epoch_=observation_epoch_;
    const auto pos=static_cast<unsigned>(write_%capacity_);
    const auto first=std::min(reserved_,capacity_-pos);
    return {write_,reserved_,first,reserved_-first};
  }
  // Il chiamante (worker unico) copia e flush-a le plane fuori dal ledger;
  // poi, se running, deve leggere un secondo snapshot AX stabile e chiamare
  // observe() prima di commit. Non si può revocare una copia DMA già vista:
  // se il margine è perso, fermare le voci e fallire esplicitamente.
  bool commit(const Reservation& r){
    if((state_!=State::Priming&&state_!=State::Running)||!pending_||r.begin!=write_||r.frames!=reserved_)return fail();
    const auto pos=static_cast<unsigned>(write_%capacity_),first=std::min(reserved_,capacity_-pos);
    if(r.first!=first||r.second!=reserved_-first)return fail();
    if(state_==State::Running&&observation_epoch_==reservation_epoch_)return fail();
    if(write_-consumed()+r.frames>capacity_-guard_)return fail();
    write_+=r.frames;pending_=false;reserved_=0;return true;
  }
  bool stop(){if(state_==State::Fault)return false;state_=State::Stopped;pending_=false;reserved_=0;return true;}
private:
  bool fail(){state_=State::Fault;pending_=false;reserved_=0;return false;}
  unsigned capacity_{},quantum_{},guard_{},reserved_{};
  std::uint64_t left_{},right_{},write_{},observation_epoch_{},reservation_epoch_{};
  bool pending_{};State state_{State::Priming};
};
}
