// SPDX-License-Identifier: GPL-2.0-or-later
#include "input/actions/Action.h"
#include "input/actions/ActionIDs.h"
#include "input/actions/ActionTranslator.h"
#include "input/keyboard/Key.h"
#include "input/keyboard/KeyIDs.h"
#include "GUIMessage.h"
#include "ServiceBroker.h"
#include "kodi_clog_original.h"
#include <iostream>
#include <cmath>
#include <algorithm>
#if defined(__WIIU__)
#include <coreinit/debug.h>
#include <whb/proc.h>
static_assert(sizeof(void*)==4 && __BYTE_ORDER__==__ORDER_BIG_ENDIAN__,"PPC32 big-endian");
#endif
unsigned checks=0,fails=0;
void emit(const std::string& line){
#if defined(__WIIU__)
 OSReport("%s\n",line.c_str());
#else
 std::cout<<line<<"\n";
#endif
}
void ck(const char* n,bool ok){++checks;fails+=!ok;emit(std::string("KODI_INPUT_ACTION_CHECK ")+n+(ok?" PASS":" FAIL"));}
bool near(float a,float b){return std::fabs(a-b)<.00001f;}
int main(){
#if defined(__WIIU__)
 WHBProcInit();
#endif
 emit("KODI_INPUT_ACTION_START provider=actual_original_events");
 using KODI::ACTION::CActionTranslator;
 CServiceBroker::CreateLogging();
 unsigned id=999;ck("translate_tap",CActionTranslator::TranslateString("TaP",id)&&id==ACTION_TOUCH_TAP);
 ck("translate_longpress",CActionTranslator::TranslateString("LONGPRESS",id)&&id==ACTION_TOUCH_LONGPRESS);
 ck("translate_pan",CActionTranslator::TranslateString("PanGesture",id)&&id==ACTION_GESTURE_PAN);
 ck("translate_zoom",CActionTranslator::TranslateString("zoomgesture",id)&&id==ACTION_GESTURE_ZOOM);
 ck("translate_swipe_left",CActionTranslator::TranslateString("swipeleft",id)&&id==ACTION_GESTURE_SWIPE_LEFT);
 ck("translate_swipe_right",CActionTranslator::TranslateString("swiperight",id)&&id==ACTION_GESTURE_SWIPE_RIGHT);
 ck("translate_swipe_up",CActionTranslator::TranslateString("swipeup",id)&&id==ACTION_GESTURE_SWIPE_UP);
 ck("translate_swipe_down",CActionTranslator::TranslateString("swipedown",id)&&id==ACTION_GESTURE_SWIPE_DOWN);
 ck("empty_rejected",!CActionTranslator::TranslateString("",id)&&id==ACTION_NONE);
 ck("unknown_rejected",!CActionTranslator::TranslateString("fixture-unknown",id)&&id==ACTION_NONE);
 std::vector<std::string> names;CActionTranslator::GetActions(names);ck("real_map",std::is_sorted(names.begin(),names.end())&&std::count(names.begin(),names.end(),"tap")==1&&std::count(names.begin(),names.end(),"pangesture")==1&&names.size()==215);
 CAction pan(ACTION_GESTURE_PAN,2u,121.f,234.f,-5.f,9.f,.25f,-.5f,"pangesture");
 ck("pan_payload",pan.IsGesture()&&!pan.IsMouse()&&!pan.IsAnalog()&&pan.GetHoldTime()==2&&near(pan.GetAmount(0),121)&&near(pan.GetAmount(1),234)&&near(pan.GetAmount(2),-5)&&near(pan.GetAmount(3),9)&&near(pan.GetAmount(4),.25f)&&near(pan.GetAmount(5),-.5f)&&pan.GetAmount(6)==0);
 pan.SetText("gesture-fixture");CAction copy(pan);CAction assigned;assigned=pan;pan.ClearAmount();ck("action_copy",copy.GetName()=="pangesture"&&copy.GetText()=="gesture-fixture"&&near(copy.GetAmount(2),-5)&&near(assigned.GetAmount(5),-.5f)&&pan.GetAmount(0)==0&&pan.GetAmount(5)==0);
 CAction tap(ACTION_TOUCH_TAP,1u,11.f,22.f,0.f,0.f);ck("tap_payload",tap.GetID()==ACTION_TOUCH_TAP&&!tap.IsGesture()&&!tap.IsMouse()&&tap.GetHoldTime()==1&&tap.GetAmount(0)==11&&tap.GetAmount(1)==22);
 CAction mouse(ACTION_MOUSE_LEFT_CLICK,1.f,0.f);ck("mouse_click",mouse.IsMouse()&&!mouse.IsGesture());
 CKey left(KEY_BUTTON_LEFT_THUMB_STICK,0,0,-.75f,.5f,0,0,.125f);CAction stick(ACTION_ANALOG_MOVE,"analogmove",left);
 ck("left_stick",stick.IsAnalog()&&left.IsAnalogButton()&&near(stick.GetAmount(0),-.75f)&&near(stick.GetAmount(1),.5f)&&near(stick.GetRepeat(),.125f)&&stick.GetButtonCode()==KEY_BUTTON_LEFT_THUMB_STICK);
 CKey right(KEY_BUTTON_RIGHT_THUMB_STICK,0,0,0,0,.125f,-.75f,.5f);CAction rstick(ACTION_ANALOG_MOVE,"analog",right);ck("right_stick",near(rstick.GetAmount(0),.125f)&&near(rstick.GetAmount(1),-.75f)&&near(rstick.GetRepeat(),.5f));
 CKey dir(KEY_BUTTON_LEFT_THUMB_STICK_LEFT,0,0,-.75f,0,0,0,0);CAction directional(ACTION_ANALOG_MOVE_X_LEFT,"analog",dir);ck("direction_positive",directional.IsAnalog()&&near(directional.GetAmount(),.75f));
 CKey lt(KEY_BUTTON_LEFT_ANALOG_TRIGGER,128,0);CAction trigger(ACTION_ANALOG_FORWARD,"analog",lt);ck("trigger_scale",near(trigger.GetAmount(),128.f/255.f));
 CKey rt(KEY_BUTTON_RIGHT_ANALOG_TRIGGER,0,255);CAction rtrigger(ACTION_ANALOG_FORWARD,"analog",rt);ck("trigger_full",near(rtrigger.GetAmount(),1));
 CKey keyboard(15,9,L'Z','Z',CKey::MODIFIER_SHIFT,0,17);CAction key(ACTION_SELECT_ITEM,"key",keyboard);ck("keyboard_payload",keyboard.FromKeyboard()&&keyboard.GetUnicode()==L'Z'&&keyboard.GetAscii()=='Z'&&key.GetUnicode()==L'Z'&&key.GetHoldTime()==17&&key.GetButtonCode()==(9u|KEY_VKEY|CKey::MODIFIER_SHIFT));
 CKey keycopy=keyboard;keyboard.Reset();ck("key_copy_reset",keyboard.GetButtonCode()==KEY_INVALID&&!keyboard.FromKeyboard()&&keycopy.GetUnicode()==L'Z');
 CAction unicode(ACTION_SELECT_ITEM,wchar_t(0x20ac));ck("unicode_action",unicode.GetUnicode()==0x20ac);
 CGUIMessage msg(GUI_MSG_SET_FILENAME,11,22,INT64_C(0x1234567887654321),-INT64_C(0x112233445566778));
 ck("message_identity",msg.GetMessage()==GUI_MSG_SET_FILENAME&&msg.GetSenderId()==11&&msg.GetControlId()==22);
 ck("message_i64",msg.GetParam1AsI64()==INT64_C(0x1234567887654321)&&msg.GetParam2AsI64()==-INT64_C(0x112233445566778));
 msg.SetPointer(&copy);msg.SetLabel(std::string("fixture"));msg.SetStringParams({"one","two","three"});CGUIMessage mc=msg;
 ck("message_payload",mc.GetPointer()==&copy&&mc.GetLabel()=="fixture"&&mc.GetNumStringParams()==3&&mc.GetStringParam(1)=="two"&&mc.GetStringParam(100).empty()&&!mc.GetItem());
 msg.SetParam1(-5);msg.SetParam2(9);msg.SetLabel(std::string("changed"));msg.SetStringParam("alone");ck("message_copy",mc.GetParam1AsI64()==INT64_C(0x1234567887654321)&&mc.GetLabel()=="fixture"&&mc.GetNumStringParams()==3&&msg.GetParam1()==-5&&msg.GetParam2()==9&&msg.GetStringParam()=="alone");
 msg.SetStringParam("");ck("message_empty",msg.GetNumStringParams()==0&&msg.GetStringParam().empty());
 CServiceBroker::DestroyLogging();spdlog::shutdown();
 emit("KODI_INPUT_ACTION_RESULT checks="+std::to_string(checks)+" failure="+std::to_string(fails)+" map="+std::to_string(names.size()));
 const bool ok=checks==28&&!fails;
 emit(ok?"KODI_INPUT_ACTION_PASS":"KODI_INPUT_ACTION_FAIL");
#if defined(__WIIU__)
 WHBProcShutdown();
#endif
 return ok?0:1;
}
