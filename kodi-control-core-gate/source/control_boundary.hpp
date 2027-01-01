#pragma once
#include "utils/Geometry.h"
#include "utils/TransformMatrix.h"
#include "utils/ColorUtils.h"
#include "rendering/RenderSystemTypes.h"
#include "interfaces/info/InfoBool.h"
#include <optional>
#include <string>
class CGUIControl;class CGUIMessage;
namespace kodi_control {
// Confini del backend: non sono implementazioni fittizie di WinSystem, GUI o InputManager.
class GraphicsContext {
public:
 virtual ~GraphicsContext()=default;
 virtual TransformMatrix AddTransform(const TransformMatrix&)=0;
 virtual void SetTransform(const TransformMatrix&)=0;
 virtual void RemoveTransform()=0;
 virtual void SetCameraPosition(const CPoint&)=0;
 virtual void RestoreCameraPosition()=0;
 virtual RENDER_STEREO_MODE GetStereoMode()=0;
 virtual void SetStereoFactor(float)=0;
 virtual void RestoreStereoFactor()=0;
 virtual UTILS::COLOR::Color MergeAlpha(UTILS::COLOR::Color)=0;
 virtual CRect GenerateAABB(const CRect&)=0;
};
struct Services {
 GraphicsContext* graphics=nullptr;
 std::optional<bool>(*parentWindow)(int,CGUIMessage&)=nullptr;
 bool(*windowManager)(CGUIMessage&)=nullptr;
 int(*mouseGet)()=nullptr;void(*mouseSet)(int)=nullptr;
 INFO::InfoPtr(*registerCondition)(const std::string&,int)=nullptr;
 std::string(*label)(int,int)=nullptr;
 std::string(*itemLabel)(const CGUIListItem*,int,int)=nullptr;
 UTILS::COLOR::Color(*color)(const std::string&)=nullptr;
 void(*drawQuad)(const CRect&,UTILS::COLOR::Color)=nullptr;
 void(*profile)(CGUIControl*,bool)=nullptr; // profiler opzionale, disattivato nel gate
};
class Scope {public:explicit Scope(const Services&);~Scope();Scope(const Scope&)=delete;Scope& operator=(const Scope&)=delete;private:const Services* prior;};
GraphicsContext& Graphics();
std::optional<bool> SendToParentWindow(int,CGUIMessage&);
bool SendToWindowManager(CGUIMessage&);
int GetMouseState();void SetMouseState(int);
INFO::InfoPtr Register(const std::string&,int);
std::string Label(int,int);std::string ItemLabel(const CGUIListItem*,int,int);
UTILS::COLOR::Color Color(const std::string&);
void DrawQuad(const CRect&,UTILS::COLOR::Color);void Profile(CGUIControl*,bool);
}
