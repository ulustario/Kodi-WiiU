#include "control_graphics.hpp"
#include <cstdlib>
namespace kodi_control_graphics {
namespace {
const CGraphicContext* active=nullptr;ViewportSource viewport=nullptr;ResolutionSource resolution=nullptr;
}
Scope::Scope(const CGraphicContext& c,ViewportSource v,ResolutionSource r):previousContext(active),previousViewport(viewport),previousResolution(resolution){
 if(!v||!r)std::abort();
 active=&c;viewport=v;resolution=r;
}
Scope::~Scope(){active=previousContext;viewport=previousViewport;resolution=previousResolution;}
std::array<int,4> Viewport(){
 if(!active||!viewport)std::abort();
 auto v=viewport();if(v[2]<=0||v[3]<=0)std::abort();return v;
}
const RESOLUTION_INFO& Resolution(const CGraphicContext& c){if(active!=&c||!resolution)std::abort();return resolution(c);}
TransformMatrix Adapter::AddTransform(const TransformMatrix& m){return m_context.AddTransform(m);}
void Adapter::SetTransform(const TransformMatrix& m){m_context.SetTransform(m);}
void Adapter::RemoveTransform(){m_context.RemoveTransform();}
RENDER_STEREO_MODE Adapter::GetStereoMode(){return m_context.GetStereoMode();}
UTILS::COLOR::Color Adapter::MergeAlpha(UTILS::COLOR::Color c){return m_context.MergeAlpha(c);}
CRect Adapter::GenerateAABB(const CRect& r){if(active!=&m_context)std::abort();return m_context.GenerateAABB(r);}
// I percorsi camera/stereo richiedono la loro integrazione reale, non uno stub.
void Adapter::SetCameraPosition(const CPoint&){std::abort();}
void Adapter::RestoreCameraPosition(){std::abort();}
void Adapter::SetStereoFactor(float){std::abort();}
void Adapter::RestoreStereoFactor(){std::abort();}
}
