#include "GUIAction.h"
#include "GUIControl.h"
#include "GUIMessage.h"
#include "control_boundary.hpp"
#include "gui_action_dispatch.hpp"
#include "mouse-state-original.h"
#include "input/actions/Action.h"
#include "input/actions/ActionIDs.h"
#include "input/mouse/MouseEvent.h"
#include "kodi_clog_original.h"
#include "ServiceBroker.h"
#include <cstdio>
#include <vector>
#include <utility>
#ifdef __WIIU__
#include <whb/proc.h>
#include <coreinit/debug.h>
#endif
namespace {
struct Control final:CGUIControl {
 using CGUIControl::CGUIControl;
 Control* Clone() const override{return new Control(*this);}
 unsigned focus=0,unfocus=0,clicks=0;
 void OnFocus() override{++focus;}
 void OnUnFocus() override{++unfocus;}
 EVENT_RESULT OnMouseEvent(const CPoint&,const KODI::MOUSE::CMouseEvent& event) override{
  if(event.m_id==ACTION_MOUSE_LEFT_CLICK){++clicks;return EVENT_RESULT_HANDLED;}return EVENT_RESULT_UNHANDLED;
 }
 bool Invalid() const{return m_bInvalidated;}
 bool Allocated() const{return m_bAllocated;}
 void ClearInvalid(){m_bInvalidated=false;}
};
std::vector<CGUIMessage> messages;
bool present=true,accepted=true;
unsigned direct=0,global=0,actionDispatch=0;
int mouse=MOUSE_STATE_NORMAL;
std::optional<bool> parentWindow(int parent,CGUIMessage& m){if(parent!=100)std::abort();++direct;if(!present)return {};messages.push_back(m);return accepted;}
bool windowManager(CGUIMessage& m){++global;messages.push_back(m);return true;}
int mouseGet(){return mouse;}
void mouseSet(int s){mouse=s;}
bool eval(const std::string& s,int,const std::shared_ptr<CGUIListItem>& item,void*){return !item&&s=="true";}
void send(const CGUIMessage& m,bool threaded,void*){if(threaded)std::abort();++actionDispatch;messages.push_back(m);}
void emit(const char* line){
#ifdef __WIIU__
 OSReport("%s\n",line);
#else
 std::puts(line);
#endif
}
unsigned checks=0,failure=0;
void check(const char* label,bool pass){++checks;failure+=!pass;char line[128];std::snprintf(line,sizeof(line),"KODI_CONTROL_CORE_CHECK %s %s",label,pass?"PASS":"FAIL");emit(line);}
bool same(const CGUIMessage& m,int id,int sender,int ctrl,int param){return m.GetMessage()==id&&m.GetSenderId()==sender&&m.GetControlId()==ctrl&&m.GetParam1()==param;}
}
float kodi_programmatic_pixel_ratio(){std::abort();}
int main(int argc,char** argv){
#ifndef __WIIU__
 if(argc==2){
  kodi_control::Services unavailable;
  kodi_control::Scope guard(unavailable);
  Control c(100,51,0,0,10,10);
  if(std::string(argv[1])=="--no-graphics"){CDirtyRegionList regions;c.DoProcess(1,regions);}
  else if(std::string(argv[1])=="--no-condition")c.SetEnableCondition("fixture-dynamic");
  else return 2;
  return 3; // Un collegamento assente non deve mai ritornare.
 }
#endif
#ifdef __WIIU__
 WHBProcInit();
#endif
 emit("KODI_CONTROL_CORE_START provider=actual_base_control");
 CServiceBroker::CreateLogging();
 kodi_control::Services services;services.parentWindow=parentWindow;services.windowManager=windowManager;services.mouseGet=mouseGet;services.mouseSet=mouseSet;
 kodi_control::Scope scope(services);kodi_gui_action::Scope actions(eval,send,nullptr);
 Control parent(100,50,0,0,300,200),child(100,51,10,20,30,40);
 child.SetParentControl(&parent);
 check("construction",child.GetID()==51&&child.GetParentID()==100&&child.GetParentControl()==&parent&&child.CanFocus()&&!child.HasFocus()&&child.GetControlType()==CGUIControl::GUICONTROL_UNKNOWN);
 check("geometry",child.CalcRenderRegion()==CRect(10,20,40,60)&&child.HitTest(CPoint(10,20))&&child.HitTest(CPoint(40,60))&&!child.HitTest(CPoint(41,61)));
 check("unfocused_navigation",!child.OnAction(CAction(ACTION_MOVE_LEFT))&&direct==0&&global==0);
 CGUIMessage focus(GUI_MSG_SETFOCUS,100,51);check("focus_message",child.OnMessage(focus)&&child.HasFocus()&&child.focus==1);
 check("focused_navigation",child.OnAction(CAction(ACTION_MOVE_LEFT))&&direct==1&&global==0&&messages.size()==1&&same(messages.back(),GUI_MSG_MOVE,100,51,ACTION_MOVE_LEFT));
 check("focused_up",child.OnAction(CAction(ACTION_MOVE_UP))&&same(messages.back(),GUI_MSG_MOVE,100,51,ACTION_MOVE_UP));
 check("focused_down",child.OnAction(CAction(ACTION_MOVE_DOWN))&&same(messages.back(),GUI_MSG_MOVE,100,51,ACTION_MOVE_DOWN));
 check("focused_right",child.OnAction(CAction(ACTION_MOVE_RIGHT))&&same(messages.back(),GUI_MSG_MOVE,100,51,ACTION_MOVE_RIGHT));
 check("next_previous",child.OnAction(CAction(ACTION_NEXT_CONTROL))&&same(messages.back(),GUI_MSG_MOVE,100,51,ACTION_NEXT_CONTROL)&&child.OnAction(CAction(ACTION_PREV_CONTROL))&&same(messages.back(),GUI_MSG_MOVE,100,51,ACTION_PREV_CONTROL));
 accepted=false;unsigned prev=global;check("handled_parent_false",!child.OnAction(CAction(ACTION_NAV_BACK))&&global==prev&&same(messages.back(),GUI_MSG_MOVE,100,51,ACTION_NAV_BACK));
 present=false;check("missing_parent_fallback",child.OnAction(CAction(ACTION_NAV_BACK))&&global==prev+1&&same(messages.back(),GUI_MSG_MOVE,100,51,ACTION_NAV_BACK));
 present=accepted=true;
 CGUIAction info;info.Append(CGUIAction::CExecutableAction("true","fixture-action"));child.SetAction(ACTION_SHOW_INFO,info);
 check("show_info_dispatch",child.OnAction(CAction(ACTION_SHOW_INFO))&&actionDispatch==1&&messages.back().GetMessage()==GUI_MSG_EXECUTE&&messages.back().GetSenderId()==51&&messages.back().GetControlId()==100&&messages.back().GetStringParam()=="fixture-action");
 CGUIAction other(77);child.SetAction(ACTION_SHOW_INFO,other,false);check("action_preserve",child.GetAction(ACTION_SHOW_INFO).GetActionCount()==1&&child.OnAction(CAction(ACTION_SHOW_INFO))&&actionDispatch==2);
 child.SetAction(ACTION_SHOW_INFO,other,true);check("action_replace",child.GetAction(ACTION_SHOW_INFO).GetNavigation()==77&&!child.OnAction(CAction(ACTION_SHOW_INFO)));
 CGUIMessage lose(GUI_MSG_LOSTFOCUS,100,51);check("lost_focus",child.OnMessage(lose)&&!child.HasFocus()&&child.unfocus==1);
 child.SetPosition(50,60);child.SetWidth(70);child.SetHeight(80);
 check("geometry_move_resize",child.CalcRenderRegion()==CRect(50,60,120,140)&&child.HitTest(CPoint(51,61))&&!child.HitTest(CPoint(10,20)));
 CGUIMessage wrong(GUI_MSG_SETFOCUS,100,52);check("wrong_control",!child.OnMessage(wrong)&&!child.HasFocus());
 child.ClearInvalid();CGUIMessage disabled(GUI_MSG_DISABLED,100,51);check("disable",child.OnMessage(disabled)&&child.IsDisabled()&&!child.CanFocus()&&child.Invalid()&&!child.OnMessage(focus));
 CGUIMessage enabled(GUI_MSG_ENABLED,100,51);check("enable",child.OnMessage(enabled)&&!child.IsDisabled()&&child.CanFocus());
 CGUIMessage hidden(GUI_MSG_HIDDEN,100,51);check("hidden",child.OnMessage(hidden)&&!child.IsVisible()&&!child.CanFocus());
 CGUIMessage visible(GUI_MSG_VISIBLE,100,51);check("visible",child.OnMessage(visible)&&child.IsVisible()&&child.CanFocus());
 child.SetVisibleCondition("false","true");check("hidden_focus_override",!child.IsVisible()&&child.CanFocus());
 child.SetVisibleCondition("true","false");check("constant_visibility",child.IsVisible()&&child.CanFocus());
 child.SetEnableCondition("false");check("constant_disable",child.IsDisabled()&&!child.CanFocus());
 child.SetEnableCondition("true");
 child.AllocResources();check("allocation_state",child.Allocated()&&!child.HasProcessed()&&child.Invalid());
 child.FreeResources();check("free_state",!child.Allocated()&&!child.HasProcessed());
 child.ClearInvalid();CGUIMessage resize(GUI_MSG_WINDOW_RESIZE,100,51);check("resize_invalidates",child.OnMessage(resize)&&child.Invalid());
 child.SetHitRect(CRect(60,70,100,100),0xffffffff);
 check("hit_rect_override",!child.HitTest(CPoint(51,61))&&child.HitTest(CPoint(65,75)));
 using KODI::MOUSE::CMouseEvent;
 check("mouse_outside",child.SendMouseEvent(CPoint(51,61),CMouseEvent(ACTION_MOUSE_MOVE))==EVENT_RESULT_UNHANDLED&&!child.HasFocus());
 check("mouse_focus",child.SendMouseEvent(CPoint(65,75),CMouseEvent(ACTION_MOUSE_MOVE))==EVENT_RESULT_HANDLED&&child.HasFocus()&&mouse==MOUSE_STATE_FOCUS);
 mouse=MOUSE_STATE_DRAG;check("mouse_drag_preserved",child.SendMouseEvent(CPoint(65,75),CMouseEvent(ACTION_MOUSE_MOVE))==EVENT_RESULT_HANDLED&&mouse==MOUSE_STATE_DRAG);
 check("mouse_click_owner",child.SendMouseEvent(CPoint(65,75),CMouseEvent(ACTION_MOUSE_LEFT_CLICK))==EVENT_RESULT_HANDLED&&child.clicks==1&&child.SendMouseEvent(CPoint(51,61),CMouseEvent(ACTION_MOUSE_LEFT_CLICK))==EVENT_RESULT_UNHANDLED&&child.clicks==1);
 child.UnfocusFromPoint(CPoint(0,0));check("mouse_unfocus",!child.HasFocus());
 GUICONTROLSTATS stats{};child.SetControlStats(&stats);child.UpdateControlStats();child.SetVisible(false);child.UpdateControlStats();check("visibility_statistics",stats.nCountTotal==2&&stats.nCountVisible==1);child.SetVisible(true,true);
 std::unique_ptr<Control> copy(child.Clone());copy->SetPosition(2,3);check("clone_geometry_independent",child.GetXPosition()==50&&copy->GetXPosition()==2&&copy->GetControl(51)==copy.get()&&copy->GetControl(52)==nullptr);
 CServiceBroker::DestroyLogging();spdlog::shutdown();
 char line[96];std::snprintf(line,sizeof(line),"KODI_CONTROL_CORE_RESULT checks=%u failure=%u",checks,failure);emit(line);
 emit(failure?"KODI_CONTROL_CORE_FAIL":"KODI_CONTROL_CORE_PASS");
#ifdef __WIIU__
 WHBProcShutdown();
#endif
 return failure?1:0;
}
