// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include "windowing/GraphicContext.h"
#include <cmath>
#include <mutex>
#include <pthread.h>

namespace kodi_clip_gate {
inline bool near(float a,float b) {return std::fabs(a-b)<0.0001f;}
inline bool rect(const CRect& r,float a,float b,float c,float d) {
  return near(r.x1,a)&&near(r.y1,b)&&near(r.x2,c)&&near(r.y2,d);
}
struct Worker { CGraphicContext* context; bool acquired=false; };
inline void* try_mutex(void* ptr) {
  auto& w=*static_cast<Worker*>(ptr);
  w.acquired=w.context->try_lock();
  if(w.acquired) w.context->unlock();
  return nullptr;
}
inline bool contended(CGraphicContext& context,bool expected) {
  Worker worker{&context};
  pthread_t thread{};
  if(pthread_create(&thread,nullptr,try_mutex,&worker)!=0)return false;
  if(pthread_join(thread,nullptr)!=0)return false;
  return worker.acquired==expected;
}
inline constexpr unsigned checks=14;
inline unsigned probe() {
  CGraphicContext g;
  unsigned failure=0;
  auto want=[&](bool ok){failure+=!ok;};
  {
    std::lock_guard<CGraphicContext> lock(g);
    // Rettangolo iniziale del contesto originale, nessun servizio finto.
    want(g.GetWidth()==720&&g.GetHeight()==576&&rect(g.GetClipRegion(),0,0,720,576)); // 1
    CRect v(0,0,20,20),uv(0,0,1,1);
    g.ClipRect(v,uv);
    want(rect(v,0,0,20,20)&&rect(uv,0,0,1,1)); // 2

    g.SetOrigin(10,20);
    const bool outer=g.SetClipRegion(0,0,20,20);
    want(outer&&rect(g.GetClipRegion(),0,0,20,20)); // 3
    g.SetOrigin(2,3);
    const bool inner=g.SetClipRegion(4,5,20,20);
    want(inner&&rect(g.GetClipRegion(),4,5,18,17)); // 4
    CRect secondary(10,20,30,60);
    g.ClipRect(v,uv,&secondary);
    want(rect(v,4,5,18,17)&&rect(uv,.2f,.25f,.9f,.85f)
       &&rect(secondary,14,30,28,54)); // 5
    want(!g.SetClipRegion(100,100,1,1)&&rect(g.GetClipRegion(),4,5,18,17)); // 6
    want(near(g.ScaleFinalXCoord(1,2),13)&&near(g.ScaleFinalYCoord(1,2),25)); // 7
    if(inner)g.RestoreClipRegion();
    want(rect(g.GetClipRegion(),-2,-3,18,17)); // 8
    g.RestoreOrigin();
    want(rect(g.GetClipRegion(),0,0,20,20)&&near(g.ScaleFinalXCoord(1,2),11)
       &&near(g.ScaleFinalYCoord(1,2),22)); // 9
    if(outer)g.RestoreClipRegion();
    g.RestoreOrigin();
    want(rect(g.GetClipRegion(),0,0,720,576)&&near(g.ScaleFinalXCoord(1,2),1)
       &&near(g.ScaleFinalYCoord(1,2),2)); // 10
    g.SetTransform(TransformMatrix::CreateScaler(2,3,4),2,3);
    float x=5,y=7,z=2;g.ScaleFinalCoords(x,y,z);
    want(near(x,10)&&near(y,21)&&near(z,8)&&near(g.GetGUIScaleX(),2)&&near(g.GetGUIScaleY(),3)); // 11
    g.InvertFinalCoords(x,y);g.RemoveTransform();
    want(near(x,5)&&near(y,7)&&near(g.GetGUIScaleX(),1)&&near(g.GetGUIScaleY(),1)); // 12
  }
  g.lock();
  const bool recursive=g.try_lock();
  const bool other_blocked=contended(g,false);
  const unsigned released=g.exit(1);
  g.restore(released);
  want(recursive&&released==1&&other_blocked&&g.IsLocked()); // 13
  if(recursive)g.unlock();
  g.unlock();
  want(!g.IsLocked()&&contended(g,true)); // 14
  return failure;
}

// Rettangolo e UV reali da inviare al renderer (singolo asse U variabile).
inline bool draw_geometry(CRect& vertex,CRect& uv) {
  CGraphicContext g;
  std::lock_guard<CGraphicContext> lock(g);
  if(!g.SetClipRegion(-.5f,-.5f,1.25f,1.f))return false;
  vertex=CRect(-1,-1,1,1);uv=CRect(0,.25f,1,.25f);
  g.ClipRect(vertex,uv);
  g.RestoreClipRegion();
  // Oracle analitico dei due intervalli, non usato per costruire la geometria.
  return rect(vertex,-.5f,-.5f,.75f,.5f)&&rect(uv,.25f,.25f,.875f,.25f);
}
} // namespace kodi_clip_gate
