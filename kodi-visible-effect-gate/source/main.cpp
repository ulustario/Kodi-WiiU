// SPDX-License-Identifier: GPL-2.0-or-later
#include "VisibleEffect.h"
#include "Tween.h"
#include <iostream>
#include <cmath>
#include <cstdlib>
#if defined(__WIIU__)
#include <coreinit/debug.h>
#include <whb/proc.h>
static_assert(sizeof(void*)==4 && __BYTE_ORDER__==__ORDER_BIG_ENDIAN__,"PPC32 big-endian");
#endif
// Non è disponibile il contesto grafico per un effetto di rotazione XML in questo gate.
float kodi_programmatic_pixel_ratio(){std::abort();}
unsigned checks=0,fails=0;
void emit(const std::string& line){
#if defined(__WIIU__)
 OSReport("%s\n",line.c_str());
#else
 std::cout<<line<<"\n";
#endif
}
void ck(const char* n,bool ok){++checks;fails+=!ok;emit(std::string("KODI_VISIBLE_CHECK ")+n+(ok?" PASS":" FAIL"));}
bool near(float a,float b){return std::fabs(a-b)<0.0001f;}
float render(CAnimation& a){TransformMatrix m;a.RenderAnimation(m);return m.alpha;}
int main(){
#if defined(__WIIU__)
 WHBProcInit();
#endif
 emit("KODI_VISIBLE_START provider=actual_programmatic_original");
 CFadeEffect f(10.f,90.f,20,100);f.Calculate(0,CPoint());ck("fade_start",near(f.GetTransform().alpha,.1f));
 f.Calculate(70,CPoint());ck("fade_half",near(f.GetTransform().alpha,.5f));
 f.Calculate(120,CPoint());ck("fade_end",near(f.GetTransform().alpha,.9f));
 CFadeEffect d(0x00000000u,0xff804020u,0,100);d.Calculate(50,CPoint());ck("diffuse_mid",near(d.GetTransform().alpha,.5f)&&near(d.GetTransform().red,64.f/255)&&near(d.GetTransform().green,32.f/255)&&near(d.GetTransform().blue,16.f/255));
 d.ApplyState(ANIM_STATE_APPLIED,CPoint());ck("diffuse_final",d.GetTransform().TransformColor(0xffffffffu)==0xff804020u);
 CAnimation a=CAnimation::CreateFader(0,100,20,100,ANIM_TYPE_VISIBLE);ck("animation_type",a.GetType()==ANIM_TYPE_VISIBLE&&a.IsReversible());
 a.QueueAnimation(ANIM_PROCESS_NORMAL);ck("animation_queued",a.GetQueuedProcess()==ANIM_PROCESS_NORMAL);
 a.Animate(100,true);ck("animation_delay",a.GetState()==ANIM_STATE_DELAYED&&near(render(a),0));
 a.Animate(119,true);ck("animation_delay_last",a.GetState()==ANIM_STATE_DELAYED&&near(render(a),0));
 a.Animate(120,true);ck("animation_active",a.GetState()==ANIM_STATE_IN_PROCESS&&near(render(a),0));
 a.Animate(170,true);ck("animation_half",near(render(a),.5f));
 CAnimation copied=a;CAnimation assigned;assigned=a;ck("animation_copy",near(render(copied),.5f)&&near(render(assigned),.5f));
 a.QueueAnimation(ANIM_PROCESS_REVERSE);a.Animate(170,true);ck("animation_reverse_same",a.GetProcess()==ANIM_PROCESS_REVERSE&&near(render(a),.5f));
 a.Animate(195,true);ck("animation_reverse_quarter",near(render(a),.25f));
 a.Animate(220,true);ck("animation_reverse_done",a.GetState()==ANIM_STATE_APPLIED&&near(render(a),0)&&a.GetProcess()==ANIM_PROCESS_NONE);
 copied.Animate(220,true);ck("animation_copy_independent",near(render(copied),1)&&copied.GetProcess()==ANIM_PROCESS_NONE);
 a.ResetAnimation();ck("animation_reset",a.GetState()==ANIM_STATE_NONE&&near(render(a),1));
 a.ApplyAnimation();ck("animation_apply",a.GetState()==ANIM_STATE_APPLIED&&near(render(a),1));
 CAnimation zero=CAnimation::CreateFader(10,80,0,0);zero.QueueAnimation(ANIM_PROCESS_NORMAL);zero.Animate(100,true);ck("animation_zero",near(render(zero),.8f));
 CScroller s(100);s.SetValue(10);s.ScrollTo(110);ck("scroll_direction",s.IsScrollingDown()&&s.GetDuration()==100);
 s.Update(1000);ck("scroll_start",near(s.GetValue(),10));
 s.Update(1050);ck("scroll_middle",near(s.GetValue(),60));
 CScroller copy=s;
 s.Update(1100);ck("scroll_done",near(s.GetValue(),110)&&!s.IsScrolling());
 copy.ScrollTo(0);copy.Update(2000);copy.Update(2050);ck("scroll_reverse",copy.IsScrollingUp()&&near(copy.GetValue(),30)&&near(s.GetValue(),110));copy.Stop();ck("scroll_stop",!copy.Update(2100)&&near(copy.GetValue(),30));
 CScroller tiny(0);tiny.ScrollTo(1);tiny.Update(1000);tiny.Update(1001);ck("scroll_zero_duration",tiny.GetDuration()==1&&near(tiny.GetValue(),1));
 auto q=std::make_shared<CubicTweener>();q->SetEasing(EASE_INOUT);CScroller smooth(100,q);smooth.ScrollTo(100);smooth.Update(1000);smooth.Update(1050);ck("smooth_half",near(smooth.GetValue(),50));
 smooth.ScrollTo(150);smooth.Update(1050);ck("smooth_resume_continuous",near(smooth.GetValue(),50));
 smooth.Update(1100);ck("smooth_resume_middle",near(smooth.GetValue(),137.5f));smooth.Update(1150);ck("smooth_resume_done",near(smooth.GetValue(),150)&&!smooth.IsScrolling());
 CScroller wrap(10);wrap.ScrollTo(10);wrap.Update(0xfffffffb);wrap.Update(0);ck("scroll_wrap",near(wrap.GetValue(),5));wrap.Update(5);ck("scroll_wrap_done",near(wrap.GetValue(),10)&&!wrap.IsScrolling());
 // Documentiamo il difetto upstream senza cambiarlo o venderlo come funzionalità.
 auto quad=std::make_shared<QuadTweener>();quad->SetEasing(EASE_INOUT);
 const bool quadDefect=near(quad->Tween(.499f,0,1,1),.996004f)&&near(quad->Tween(.5f,0,1,1),0)&&near(quad->Tween(.501f,0,1,1),.003996f);
 emit(quadDefect?"KODI_VISIBLE_KNOWN_DEFECT quad_midpoint_discontinuity ORIGINAL_REPRODUCED":"KODI_VISIBLE_KNOWN_DEFECT quad_midpoint_discontinuity ORIGINAL_MISMATCH");
 CScroller qscroll(100,quad);qscroll.ScrollTo(100);qscroll.Update(1000);qscroll.Update(1049);const float pre=qscroll.GetValue();qscroll.Update(1050);const float mid=qscroll.GetValue();qscroll.Update(1075);const float retarget=qscroll.GetValue();qscroll.ScrollTo(150);qscroll.Update(1075);
 const bool jumpDefect=near(pre,96.04f)&&near(mid,0)&&near(retarget,75)&&near(qscroll.GetValue(),0);
 emit(jumpDefect?"KODI_VISIBLE_KNOWN_DEFECT quad_scroll_retarget_jump ORIGINAL_REPRODUCED":"KODI_VISIBLE_KNOWN_DEFECT quad_scroll_retarget_jump ORIGINAL_MISMATCH");
 unsigned defects=unsigned(quadDefect)+unsigned(jumpDefect);
 emit("KODI_VISIBLE_RESULT checks="+std::to_string(checks)+" failure="+std::to_string(fails)+" known_defects="+std::to_string(defects));
 const bool ok=checks==32&&!fails&&defects==2;
 emit(ok?"KODI_VISIBLE_PASS":"KODI_VISIBLE_FAIL");
#if defined(__WIIU__)
 WHBProcShutdown();
#endif
 return ok?0:1;
}
