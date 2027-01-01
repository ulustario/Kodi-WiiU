// SPDX-License-Identifier: GPL-2.0-or-later
#include "vpad_source.hpp"
#if defined(__WIIU__)
#include <chrono>
namespace kodi_vpad_touch {
VPADTouchData Calibrate(const VPADTouchData& raw){
 VPADTouchData calibrated{};
 VPADGetTPCalibratedPointEx(VPAD_CHAN_0,VPAD_TP_854X480,&calibrated,&raw);
 return calibrated;
}
PollResult Poll(Bridge& bridge){
 VPADStatus pad{};VPADReadError error=VPAD_READ_NO_SAMPLES;
 const int count=VPADRead(VPAD_CHAN_0,&pad,1,&error);
 const auto time=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now().time_since_epoch()).count();
 PollResult r{count,error,false,false,false,0,0};
 if(count>0&&error==VPAD_READ_SUCCESS){
  r.touched=pad.tpNormal.touched!=0;
  if(r.touched&&pad.tpNormal.validity==VPAD_VALID){
   r.calibrationCalled=true;
   const auto calibrated=Calibrate(pad.tpNormal);
   r.calibratedValid=calibrated.validity==VPAD_VALID&&calibrated.touched&&calibrated.x<DRC_WIDTH&&calibrated.y<DRC_HEIGHT;
   r.x=calibrated.x;r.y=calibrated.y;
  }
  bridge.Sample(true,r.touched,r.calibratedValid,r.x,r.y,time);
 }else if(error==VPAD_READ_INVALID_CONTROLLER||error==VPAD_READ_UNINITIALIZED)
  bridge.Disconnect(time);
 else
  bridge.Sample(false,false,false,0,0,time);
 return r;
}
}
#endif
