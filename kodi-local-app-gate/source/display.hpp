// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <memory>
namespace kodi_local_app {
// Unico target RGBA8 e mirror TV/GamePad, il contesto è del launcher.
class Display {
public:
 static constexpr int Width=854, Height=480;
#if defined(KODI_LOCAL_APP_PADDED_SELFTEST)
 static constexpr int StorageWidth=896;
#else
 static constexpr int StorageWidth=Width;
#endif
 Display();
 ~Display();
 Display(const Display&)=delete;
 Display& operator=(const Display&)=delete;
 bool Start();
 unsigned Framebuffer() const;
 bool Present();
 bool Stop();
private:
 struct Impl;
 std::unique_ptr<Impl> m_impl;
};
}
