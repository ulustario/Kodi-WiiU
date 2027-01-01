// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include "local_playback.h"
#include <cstdint>
namespace kodi_local_file_playback {
using kodi_local_playback::DecodedFrameView;
using kodi_local_playback::Presenter;
using kodi_local_playback::PresentDecision;
enum class FileStatus { Complete, Stopped, InvalidPath, NotMounted, FileOpenError, FileBounds, Unsupported, DecodeError, PresenterError };
struct FilePlaybackResult {
 FileStatus status=FileStatus::DecodeError;
 unsigned decoded=0,presented=0,reused=0,read_calls=0,seek_calls=0,size_queries=0;
 uint64_t file_bytes=0,bytes_read=0;
 bool file_opened=false,file_closed=false,held_after_decoder_close=false,pool_released=false;
 int ffmpeg_rc=0;
};
// Chiamante possiede WHBMountSdCard/WHBUnmountSdCard. Percorso relativo, ASCII,
// MP4 silent SDR H264 software, max 16 MiB, 720p30, 10s/300 frame.
// Nessuna rete/protocolli, audio, DRM, HW o gestione generale file.
#if defined(__WIIU__)
FilePlaybackResult PlayMountedSdFile(const char* relative,Presenter callback,void* context);
#else
// Solo gate host, directory di fixture reale fornita dal test: stessa AVIO/stdio/decoder, non simula mount Wii U.
FilePlaybackResult PlayHostDirectoryFile(const char* fixture_dir,const char* relative,Presenter callback,void* context);
#endif
}
