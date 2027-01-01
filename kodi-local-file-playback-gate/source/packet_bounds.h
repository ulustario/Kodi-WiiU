// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <cstdint>
namespace kodi_local_file_playback::packet_bounds {
constexpr unsigned MaxPacketCount=600;
constexpr int MaxPacketBytes=1024*1024;
// Conversione modulo 2^64 definita dal C++; confronto per parole a 32 bit.
// Non dipende dall'ordine dei byte in memoria né da overflow signed.
constexpr std::uint32_t MissingTimestamp(std::int64_t value){
 const std::uint64_t bits=static_cast<std::uint64_t>(value);
 const std::uint32_t hi=static_cast<std::uint32_t>(bits>>32),lo=static_cast<std::uint32_t>(bits);
 return static_cast<std::uint32_t>(((hi^UINT32_C(0x80000000))|lo)==0);
}
constexpr std::uint32_t NonPositiveDuration(std::int64_t value){
 const std::uint64_t bits=static_cast<std::uint64_t>(value);
 const std::uint32_t hi=static_cast<std::uint32_t>(bits>>32),lo=static_cast<std::uint32_t>(bits);
 return (hi>>31)|static_cast<std::uint32_t>((hi|lo)==0);
}
// Stesso dominio di rifiuto del controllo originale; un bit per condizione.
// Tutti i campi appartengono al packet reale letto con successo, nessuna dereference di data.
constexpr std::uint32_t InputMask(unsigned packets,int stream,int size,bool data,
                                  std::int64_t pts,std::int64_t dts,std::int64_t duration){
 return static_cast<std::uint32_t>(packets>MaxPacketCount)
      | (static_cast<std::uint32_t>(stream!=0)<<1)
      | (static_cast<std::uint32_t>(size<=0)<<2)
      | (static_cast<std::uint32_t>(size>MaxPacketBytes)<<3)
      | (static_cast<std::uint32_t>(!data)<<4)
      | (MissingTimestamp(pts)<<5)
      | (MissingTimestamp(dts)<<6)
      | (NonPositiveDuration(duration)<<7);
}
}
