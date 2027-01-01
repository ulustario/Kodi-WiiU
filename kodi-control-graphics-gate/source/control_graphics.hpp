#pragma once
#include "control_boundary.hpp"
#include "windowing/GraphicContext.h"
#include <array>
namespace kodi_control_graphics {
using ViewportSource=std::array<int,4>(*)();
using ResolutionSource=const RESOLUTION_INFO&(*)(const CGraphicContext&);
class Scope {
public:Scope(const CGraphicContext&,ViewportSource,ResolutionSource);~Scope();
 Scope(const Scope&)=delete;Scope& operator=(const Scope&)=delete;
private:const CGraphicContext* previousContext;ViewportSource previousViewport;ResolutionSource previousResolution;
};
std::array<int,4> Viewport();
const RESOLUTION_INFO& Resolution(const CGraphicContext&);
void Project(float&,float&,float&);
class Adapter final:public kodi_control::GraphicsContext {
public:explicit Adapter(CGraphicContext& context):m_context(context){}
 TransformMatrix AddTransform(const TransformMatrix&) override;
 void SetTransform(const TransformMatrix&) override;
 void RemoveTransform() override;
 void SetCameraPosition(const CPoint&) override;
 void RestoreCameraPosition() override;
 RENDER_STEREO_MODE GetStereoMode() override;
 void SetStereoFactor(float) override;
 void RestoreStereoFactor() override;
 UTILS::COLOR::Color MergeAlpha(UTILS::COLOR::Color) override;
 CRect GenerateAABB(const CRect&) override;
private:CGraphicContext& m_context;
};
}
