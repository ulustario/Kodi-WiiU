// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include "guilib/XBTF.h"
#include <cstdint>
#include <limits>
#include <optional>
namespace kodi_local_bundle {
struct FrameLayout { uint64_t decoded, aligned; };
// Limite di memoria di questo gate diagnostico; non limite dell'hardware.
constexpr uint64_t FrameBudget=16ull*1024*1024;
inline std::optional<FrameLayout> Validate(const CXBTFFrame& frame,uint32_t maximum) {
    const uint64_t w=frame.GetWidth(),h=frame.GetHeight(),p=frame.GetPackedSize(),u=frame.GetUnpackedSize();
    const auto fmt=frame.GetFormat(true);
    if(fmt!=XB_FMT_A8R8G8B8&&fmt!=static_cast<XB_FMT>(XB_FMT_A8R8G8B8|XB_FMT_OPAQUE))return {};
    if(!w||!h||w>maximum||h>maximum||w>std::numeric_limits<int>::max()||h>std::numeric_limits<int>::max())return {};
    const uint64_t aw=(w+15)&~uint64_t(15);
    if(aw>maximum||h>FrameBudget/(4*aw))return {};
    const uint64_t decoded=w*h*4,aligned=aw*h*4;
    if(!p||p>FrameBudget||u!=decoded||frame.GetDuration()>std::numeric_limits<int>::max())return {};
    return FrameLayout{decoded,aligned};
}
}
