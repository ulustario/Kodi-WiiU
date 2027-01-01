// SPDX-License-Identifier: GPL-2.0-or-later
#include "GUIAction.h"
#include "gui_action_dispatch.hpp"
#include <iostream>
#include <stdexcept>
#include <vector>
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
void ck(const char* n,bool ok){++checks;fails+=!ok;emit(std::string("KODI_GUI_ACTION_CHECK ")+n+(ok?" PASS":" FAIL"));}
struct Context {
 std::vector<std::string> evaluated;std::vector<CGUIMessage> messages;std::vector<bool> threaded;bool enabled=false;bool contextValid=true;CGUIAction* reset=nullptr;
 static bool evaluate(const std::string& c,int ctx,const std::shared_ptr<CGUIListItem>& item,void* p){auto& a=*static_cast<Context*>(p);a.evaluated.push_back(c);a.contextValid=a.contextValid&&ctx==0&&!item;return c=="enabled"&&a.enabled;}
 static void send(const CGUIMessage& m,bool thread,void* p){auto& a=*static_cast<Context*>(p);a.messages.push_back(m);a.threaded.push_back(thread);if(a.reset){a.reset->Reset();a.reset=nullptr;}}
 bool payload(size_t i,int sender,int target,const char* text,bool threadedExpected){return i<messages.size()&&i<threaded.size()&&messages[i].GetMessage()==GUI_MSG_EXECUTE&&messages[i].GetSenderId()==sender&&messages[i].GetControlId()==target&&messages[i].GetStringParam()==text&&messages[i].GetNumStringParams()==1&&!messages[i].GetItem()&&threaded[i]==threadedExpected;}
 void Clear(){messages.clear();threaded.clear();evaluated.clear();}
};
int main(){
#if defined(__WIIU__)
 WHBProcInit();
#endif
 emit("KODI_GUI_ACTION_START provider=actual_original_navigation");
 Context c;kodi_gui_action::Scope scope(&Context::evaluate,&Context::send,&c);
 CGUIAction empty;ck("empty",!empty.HasAnyActions()&&!empty.HasConditionalActions()&&!empty.HasActionsMeetingCondition()&&!empty.ExecuteActions()&&empty.GetNavigation()==0&&c.messages.empty()&&c.evaluated.empty());
 CGUIAction a(15);ck("navigation_initial",a.GetNavigation()==15&&a.GetActionCount()==1&&a.HasAnyActions()&&a.HasActionsMeetingCondition()&&!a.HasConditionalActions());
 a.SetNavigation(0);ck("zero_noop",a.GetNavigation()==15&&a.GetActionCount()==1);
 a.SetNavigation(21);ck("navigation_replace",a.GetNavigation()==21&&a.GetActionCount()==1);
 a.Append(CGUIAction::CExecutableAction("fixture.first"));a.Append(CGUIAction::CExecutableAction("enabled","fixture.conditional"));a.Append(CGUIAction::CExecutableAction("disabled","fixture.rejected"));
 ck("conditional_metadata",a.HasConditionalActions()&&a.GetActionCount()==4);
 ck("execute_filters",a.ExecuteActions(12,34)&&c.messages.size()==1&&c.payload(0,12,34,"fixture.first",false)&&c.evaluated==std::vector<std::string>({"enabled","disabled"}));
 c.Clear();c.enabled=true;ck("enabled_exec",a.ExecuteActions(12,34)&&c.messages.size()==2&&c.payload(0,12,34,"fixture.first",false)&&c.payload(1,12,34,"fixture.conditional",false));
 c.Clear();a.EnableSendThreadMessageMode();ck("threaded_messages",a.ExecuteActions()&&c.messages.size()==2&&c.payload(0,0,0,"fixture.first",true)&&c.payload(1,0,0,"fixture.conditional",true));
 CGUIAction nav;nav.Append(CGUIAction::CExecutableAction("disabled","10"));nav.Append(CGUIAction::CExecutableAction("enabled","20"));nav.Append(CGUIAction::CExecutableAction("30"));c.Clear();ck("first_conditional_nav",nav.GetNavigation()==20&&c.evaluated==std::vector<std::string>({"disabled","enabled"}));
 c.enabled=false;c.Clear();ck("fallback_nav",nav.GetNavigation()==30&&c.evaluated==std::vector<std::string>({"disabled","enabled"}));
 nav.SetNavigation(40);ck("preserve_conditional_nav",nav.GetActionCount()==3&&nav.GetNavigation()==40);
 c.enabled=true;ck("conditional_priority",nav.GetNavigation()==20);
 CGUIAction conditionOnly;conditionOnly.Append(CGUIAction::CExecutableAction("enabled","fixture.cond"));ck("condition_true",conditionOnly.HasActionsMeetingCondition());c.enabled=false;ck("condition_false",!conditionOnly.HasActionsMeetingCondition());
 CGUIAction numeric;numeric.Append(CGUIAction::CExecutableAction(" -30 "));c.Clear();ck("signed_integer_navigation",numeric.GetNavigation()==-30&&!numeric.ExecuteActions()&&c.messages.empty());
 CGUIAction reentrant;reentrant.Append(CGUIAction::CExecutableAction("fixture.a"));reentrant.Append(CGUIAction::CExecutableAction("fixture.b"));c.Clear();c.reset=&reentrant;ck("snapshot_during_dispatch",reentrant.ExecuteActions(1,2)&&c.messages.size()==2&&c.payload(0,1,2,"fixture.a",false)&&c.payload(1,1,2,"fixture.b",false)&&!reentrant.HasAnyActions());
 CGUIAction::CExecutableAction exec("condition","first");exec.SetAction("second");ck("metadata_set",exec.GetCondition()=="condition"&&exec.GetAction()=="second"&&exec.HasCondition());
 CGUIAction copied=a;a.Reset();c.Clear();ck("copy_independence",copied.HasAnyActions()&&!a.HasAnyActions()&&copied.ExecuteActions(3,4)&&c.payload(0,3,4,"fixture.first",true));
 ck("condition_context",c.contextValid);
 emit("KODI_GUI_ACTION_RESULT checks="+std::to_string(checks)+" failure="+std::to_string(fails));
 const bool ok=checks==19&&!fails;
 emit(ok?"KODI_GUI_ACTION_PASS":"KODI_GUI_ACTION_FAIL");
#if defined(__WIIU__)
 WHBProcShutdown();
#endif
 return ok?0:1;
}
