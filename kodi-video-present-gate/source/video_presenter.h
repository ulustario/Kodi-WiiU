// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include "local_playback.h"
namespace kodi_video_present {
// Contesto GL valido del chiamante. Il framebuffer non e' posseduto dal renderer.
// Output con origine GL: riga video zero in alto (y=outHeight-1).
// Nessun puntatore del frame rimane al ritorno da Present; chiamare Shutdown prima di distruggere il contesto.
class VideoPresenter {
public:
 VideoPresenter()=default;
 VideoPresenter(const VideoPresenter&)=delete;
 VideoPresenter& operator=(const VideoPresenter&)=delete;
 bool Init();
 bool Present(const kodi_local_playback::DecodedFrameView&, unsigned framebuffer,unsigned outWidth,unsigned outHeight);
 bool Shutdown();
private:
 unsigned program_=0,vao_=0,vbo_=0,planes_[3]{};
 int width_=0,height_=0;
};
}
