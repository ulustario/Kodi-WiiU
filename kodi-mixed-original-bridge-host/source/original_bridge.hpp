// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include "mixed_decode.hpp"
#include <cstdint>
#include <memory>
extern "C" {
#include <libavcodec/avcodec.h>
#include <libavformat/avformat.h>
}
namespace kodiwiiu::mixed {
struct BridgeStats {
 unsigned packets{},video_packets{},audio_packets{},side_packets{},skip_samples{},padding{},pictures{},reused{};
 bool held{},released{};
};
class OriginalBridge {
 struct Impl;std::unique_ptr<Impl> p;
public:
 OriginalBridge();~OriginalBridge();
 bool packet(AVPacket&,AVRational,bool);
 bool picture(AVCodecContext*,const AVCodecParameters*,AVFrame*,unsigned);
 bool complete();
 BridgeStats stats()const;
};
bool decode_with_original_bridge(const std::uint8_t*,std::size_t,Result&,OriginalBridge&);
}
