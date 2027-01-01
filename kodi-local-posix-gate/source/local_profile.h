/* SPDX-License-Identifier: GPL-2.0-or-later */
#pragma once
#ifndef KODI_WIIU_LOCAL_VFS_TEST
#error "Only bounded local diagnostic profile"
#endif
#include "URL.h"
#include <cstdint>
#include <string_view>
// Only the standalone diagnostic fixture domain; no production URL handling.
namespace KodiLocalVfsProfile {
inline bool FitsFsa(int64_t base,int64_t delta) {
  constexpr int64_t max=0xffffffffLL;
  return base>=0 && base<=max && delta>=-base && delta<=max-base;
}
inline bool Allowed(const CURL& url) {
  if (!url.GetProtocol().empty() && !url.IsProtocol("file")) return false;
  if (!url.GetHostName().empty() || !url.GetDomain().empty() || !url.GetUserName().empty() ||
      !url.GetPassWord().empty() || !url.GetOptions().empty() || !url.GetProtocolOptions().empty() || url.HasPort()) return false;
  std::string_view path=url.GetFileName();
#ifdef __WIIU__
  constexpr std::string_view prefix="fs:/vol/external01/kodi-posix-gate.dir/";
#else
  constexpr std::string_view prefix="/tmp/kodi-posix-host-";
#endif
  if(path.substr(0,prefix.size())!=prefix || path.size()<=prefix.size()) return false;
  auto rest=path.substr(prefix.size());
  if(rest.find_first_of("\\:?%|@")!=std::string_view::npos || rest.find('\0')!=std::string_view::npos) return false;
  while (!rest.empty()) {
    auto slash=rest.find('/');
    auto part=rest.substr(0,slash);
    if(part.empty()||part=="."||part=="..")return false;
    if(slash==std::string_view::npos)break;
    rest.remove_prefix(slash+1);
  }
  return true;
}
}
