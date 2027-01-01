// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <memory>
#include <string>
#include <cstdint>
namespace kodi_gui_image_local {
enum class Request {None,PlayLocal,Back};
using Output=void(*)(const std::string&);
struct PollStatus {int count=0,error=0;bool touched=false,calibrationCalled=false,valid=false;uint16_t x=0,y=0;};
class Screen {
public:
 Screen();~Screen();Screen(const Screen&)=delete;Screen& operator=(const Screen&)=delete;
 bool Init(unsigned framebuffer,int width,int height,const std::string& fixturePath);
 bool Process(unsigned time);bool Render();
 bool DispatchAction(int action);
 bool InjectSyntheticTouch(bool touched,uint16_t calibratedX,uint16_t calibratedY,int64_t timeNs);
 bool Poll(); // WUT VPAD reale; un esito senza tocco non attesta l'hardware.
 PollStatus LastPoll() const;
 Request Consume();
 int Focused() const;
 bool Shutdown();
private:friend bool Run(unsigned,const std::string&,Output);struct Impl;std::unique_ptr<Impl> m;
};
bool Run(unsigned framebuffer,const std::string& path,Output out);
}
