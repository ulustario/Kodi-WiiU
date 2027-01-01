// SPDX-License-Identifier: GPL-2.0-or-later
#include "screen.hpp"
#include "GUIAction.h"
#include "GUIImage.h"
#include "GUIMessage.h"
#include "guilib/GUITextureGL.h"
#include "texture_platform.hpp"
#include "real_shader_platform.hpp"
#include "shader_platform.hpp"
#include "gui_local_control.hpp"
#include "control_graphics.hpp"
#include "gui_action_dispatch.hpp"
#include "mouse-state-original.h"
#include "input/actions/Action.h"
#include "input/actions/ActionIDs.h"
#include "input/mouse/MouseEvent.h"
#include "guilib/WindowIDs.h"
#include "route.hpp"
#include "bridge.hpp"
#include "touch_dispatch.hpp"
#include "vpad_source.hpp"
#include "input/touch/generic/GenericTouchActionHandler.h"
#include "rendering/MatrixGL.h"
#include <tinyxml2.h>
#include <array>
#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <utility>
#include <vector>
namespace kodi_gui_image_local {
namespace {
constexpr int Parent=100,Play=51,Back=52;
std::array<int,4> viewport(){std::array<int,4> result{};glGetIntegerv(GL_VIEWPORT,result.data());return result;}
const RESOLUTION_INFO& resolution(const CGraphicContext& context){return kodi_texture_platform::RenderResolution(context);}
struct Panel final:CGUIControl {
 explicit Panel(int id,float x,float y,float w,float h,const char* path):
 CGUIControl(Parent,id,x,y,w,h),image(Parent,id+100,x+2,y+2,w-4,h-4,CTextureInfo(path)){
  image.SetInfo(KODI::GUILIB::GUIINFO::CGUIInfoLabel(path));
 }
 ~Panel()override=default;
 Panel* Clone()const override{return new Panel(*this);}
 void AllocResources()override{CGUIControl::AllocResources();image.AllocResources();}
 void FreeResources(bool immediately=false)override{image.FreeResources(immediately);CGUIControl::FreeResources(immediately);}
 void Process(unsigned t,CDirtyRegionList& dirty)override{image.DoProcess(t,dirty);CGUIControl::Process(t,dirty);}
 void Render()override{if(HasFocus())CGUITexture::DrawQuad(CalcRenderRegion(),0xff00ff00);image.DoRender();CGUIControl::Render();}
 bool OnAction(const CAction& action)override{
  if(action.GetID()==ACTION_SELECT_ITEM&&HasFocus())return GetAction(ACTION_SELECT_ITEM).ExecuteActions(GetID(),GetParentID());
  return CGUIControl::OnAction(action);
 }
 EVENT_RESULT OnMouseEvent(const CPoint&,const KODI::MOUSE::CMouseEvent& event)override{
  if(event.m_id==ACTION_MOUSE_LEFT_CLICK)return OnAction(CAction(ACTION_SELECT_ITEM))?EVENT_RESULT_HANDLED:EVENT_RESULT_UNHANDLED;
  return EVENT_RESULT_UNHANDLED;
 }
 CGUIImage image;
};
}
struct Screen::Impl final:kodi_touch_route::Sink {
 Impl(unsigned f,int w,int h):
  framebuffer(f),width(w),height(h),inputs(context,h),solid("gl_shader_vert_default.glsl","gl_shader_frag_default.glsl",""),
  textured("gl_shader_frag_texture.glsl",""),noBlend("gl_shader_frag_texture_noblend.glsl",""),multi("gl_shader_frag_multi.glsl",""),
  textureScope(context,solid,textured,&noBlend,&multi),target(w,h,1.f,"diagnostic UI framebuffer"),resolutionScope(target),
  localScope(manager),graphics(context),projection(context,viewport,resolution),controlScope(configure()),actionScope(eval,execute,this),
  playbackScope(playback),recognizer(CGenericTouchInputHandler::GetInstance()),bridge(recognizer),
  touchScope(event,nullptr,this){if(active)std::abort();active=this;}
 ~Impl()override{if(active!=this)std::abort();active=nullptr;}
 const kodi_control::Services& configure(){
  services.graphics=&graphics;services.parentWindow=routeParent;services.windowManager=routeManager;
  services.mouseGet=getMouse;services.mouseSet=setMouse;services.drawQuad=draw;
  return services;
 }
 // Lo Scope deve riferirsi al membro stabile e non al temporaneo restituito.
 static std::optional<bool> routeParent(int parent,CGUIMessage& message){
  if(!active||parent!=Parent)return {};
  if(message.GetMessage()!=GUI_MSG_MOVE)return false;
  Panel* from=active->find(message.GetControlId());if(!from||!from->HasFocus())return false;
  int target=from->GetAction(message.GetParam1()).GetNavigation();return active->focus(target);
 }
 static bool routeManager(CGUIMessage&){std::abort();}
 static int getMouse(){if(!active)std::abort();return active->mouseState;}
 static void setMouse(int state){if(!active)std::abort();active->mouseState=state;}
 static void draw(const CRect& r,UTILS::COLOR::Color c){CGUITexture::DrawQuad(r,c);}
 static bool eval(const std::string&,int,const std::shared_ptr<CGUIListItem>&,void*){std::abort();}
 static void execute(const CGUIMessage& m,bool thread,void* context){
  auto& self=*static_cast<Impl*>(context);
  if(thread||m.GetMessage()!=GUI_MSG_EXECUTE||m.GetControlId()!=Parent||self.pending!=Request::None)std::abort();
  if(m.GetSenderId()==Play&&m.GetStringParam()=="fixture.play-local")self.pending=Request::PlayLocal;
  else if(m.GetSenderId()==Back&&m.GetStringParam()=="fixture.back")self.pending=Request::Back;
  else std::abort();
 }
 Panel* find(int id)const{if(play&&id==Play)return play.get();if(back&&id==Back)return back.get();return nullptr;}
 int focused()const{return play&&play->HasFocus()?Play:back&&back->HasFocus()?Back:0;}
 bool focus(int id){auto* next=find(id);if(!next)return false;auto* old=find(focused());
  if(old&&old!=next){CGUIMessage lose(GUI_MSG_LOSTFOCUS,Parent,old->GetID());if(!old->OnMessage(lose))return false;}
  CGUIMessage gain(GUI_MSG_SETFOCUS,Parent,id);return next->OnMessage(gain)&&next->HasFocus();
 }
 bool action(int id){Panel* p=find(focused());return p&&p->OnAction(CAction(id));}
 void bind(){glBindFramebuffer(GL_FRAMEBUFFER,framebuffer);glViewport(0,0,width,height);glBindVertexArray(vao);
  glMatrixProject.Clear();glMatrixModview.Clear();glMatrixProject->LoadIdentity();glMatrixProject->Ortho2D(0,float(width),float(height),0);glMatrixModview->LoadIdentity();glMatrixProject.Load();glMatrixModview.Load();}
 bool init(const std::string& path){
  CGUITextureGL::Register();bool ok=true;for(auto* s:shaders())ok=s->CompileAndLink()&&s->OK()&&ok;
  glGenVertexArrays(1,&vao);if(!vao||!ok)return false;bind();
  if(!manager.OpenLocalBundle(path+"/gui-manager.xbt"))return false;
  const auto preload=[this](const char* name){const auto& a=manager.Load(name,true);if(!a.size())return false;for(auto& t:a.m_textures)t->SetScalingMethod(TEXTURE_SCALING::NEAREST);return true;};
  if(!preload("textures/edge.png"))return false;
  if(!preload("textures/pulse.gif")){manager.ReleaseTexture("textures/edge.png",true);return false;}
  const float sx=float(width)/32,sy=float(height)/32;
  // Margini proporzionali al target; la prima prova FBO e' 32x32.
  play=std::make_unique<Panel>(Play,sx,4*sy,14*sx,24*sy,"textures/edge.png");
  back=std::make_unique<Panel>(Back,17*sx,4*sy,14*sx,24*sy,"textures/pulse.gif");
  play->SetAction(ACTION_MOVE_RIGHT,CGUIAction(Back));back->SetAction(ACTION_MOVE_LEFT,CGUIAction(Play));
  CGUIAction p,b;p.Append(CGUIAction::CExecutableAction("fixture.play-local"));b.Append(CGUIAction::CExecutableAction("fixture.back"));
  play->SetAction(ACTION_SELECT_ITEM,p);back->SetAction(ACTION_SELECT_ITEM,b);
  play->AllocResources();back->AllocResources();
  manager.ReleaseTexture("textures/edge.png");manager.ReleaseTexture("textures/pulse.gif");
  tinyxml2::XMLDocument xml;
  if(xml.Parse("<touch><tap>leftclick</tap><swipe direction='left'>left</swipe><swipe direction='right'>right</swipe></touch>")!=tinyxml2::XML_SUCCESS)return false;
  translator.MapActions(WINDOW_HOME,xml.RootElement());
  recognizer.RegisterHandler(&CGenericTouchActionHandler::GetInstance());registered=true;recognizer.SetScreenDPI(160);
  return focus(Play);
 }
 std::array<CGLShader*,4> shaders(){return {&solid,&textured,&noBlend,&multi};}
 bool process(unsigned t){bind();CDirtyRegionList dirty;play->DoProcess(t,dirty);back->DoProcess(t,dirty);return play->HasProcessed()&&back->HasProcessed();}
 bool render(){bind();glDisable(GL_SCISSOR_TEST);glDisable(GL_BLEND);glDisable(GL_DEPTH_TEST);glDisable(GL_CULL_FACE);glClearColor(.1f,.2f,.3f,.4f);glClear(GL_COLOR_BUFFER_BIT);play->DoRender();back->DoRender();glFinish();return kodi_texture_platform::ShaderOK();}
 void Immediate(const CAction& a)override{
  if(a.GetID()!=ACTION_MOUSE_MOVE){routeOk=false;return;}
  mouse=CPoint(a.GetAmount(0)*width/DRC_WIDTH,a.GetAmount(1)*height/DRC_HEIGHT);
  play->UnfocusFromPoint(mouse);back->UnfocusFromPoint(mouse);
  const KODI::MOUSE::CMouseEvent move(ACTION_MOUSE_MOVE);
  if(play->HitTest(mouse))play->SendMouseEvent(mouse,move);
  else if(back->HitTest(mouse))back->SendMouseEvent(mouse,move);
 }
 void Post(std::unique_ptr<CAction> a)override{queued.push_back(std::move(a));}
 static void event(const XBMC_Event& e,void* context){
  auto& self=*static_cast<Impl*>(context);
  if(e.type==XBMC_TOUCH&&!kodi_touch_route::RouteTouch(e,&self.translator,WINDOW_HOME,self))++self.unmapped; // Gesto non mappato: nessuna azione inventata.
 }
 bool drain(){
  for(auto& a:queued){int id=a->GetID();
   if(id==ACTION_MOUSE_LEFT_CLICK){auto* p=find(focused());if(p&&!p->SendMouseEvent(mouse,KODI::MOUSE::CMouseEvent(id)))routeOk=false;}
   else if(id==ACTION_MOVE_LEFT||id==ACTION_MOVE_RIGHT){if(!action(id))routeOk=false;}
   else if(id!=ACTION_GESTURE_BEGIN&&id!=ACTION_GESTURE_PAN&&id!=ACTION_GESTURE_END&&id!=ACTION_GESTURE_ABORT)routeOk=false;
  }
  queued.clear();return routeOk;
 }
 bool shutdown(){
  if(registered){bridge.Disconnect(0);recognizer.UnregisterHandler();registered=false;}
  translator.Clear();queued.clear();
  if(play)play->FreeResources(true);
  if(back)back->FreeResources(true);
  play.reset();back.reset();
  manager.Cleanup();manager.FreeUnusedTextures(0);kodi_texture_platform::FlushReleases();
  bool ok=manager.GetMemoryUsage()==0&&kodi_texture_platform::PendingReleases()==0;
  for(auto* s:shaders()){auto id=s->ProgramHandle();s->Free();ok=(!id||glIsProgram(id)==GL_FALSE)&&ok;}
  if(vao){glBindVertexArray(0);glDeleteVertexArrays(1,&vao);vao=0;}
  glDisable(GL_BLEND);return ok&&kodi_texture_platform::ShaderOK();
 }
 unsigned framebuffer;int width,height;GLuint vao=0;CGraphicContext context;
 kodi_real_shader_platform::Inputs inputs;CGLShader solid,textured,noBlend,multi;
 kodi_texture_platform::Scope textureScope;RESOLUTION_INFO target;kodi_texture_platform::ResolutionScope resolutionScope;
 CGUITextureManager manager;kodi_gui_local_control::Scope localScope;
 kodi_control_graphics::Adapter graphics;kodi_control_graphics::Scope projection;
 kodi_control::Services services;kodi_control::Scope controlScope;
 kodi_gui_action::Scope actionScope;kodi_touch_route::PlaybackContext playback;kodi_touch_route::PlaybackScope playbackScope;
 CGenericTouchInputHandler& recognizer;KODI::KEYMAP::CTouchTranslator translator;kodi_vpad_touch::Bridge bridge;kodi_touch_dispatch::Scope touchScope;
 std::unique_ptr<Panel> play,back;std::vector<std::unique_ptr<CAction>> queued;
 int mouseState=MOUSE_STATE_NORMAL;CPoint mouse{};Request pending=Request::None;
 PollStatus poll{};unsigned unmapped=0;bool registered=false,routeOk=true;static Impl* active;
};
Screen::Impl* Screen::Impl::active=nullptr;
Screen::Screen()=default;Screen::~Screen(){if(m)Shutdown();}
bool Screen::Init(unsigned f,int w,int h,const std::string& path){if(m||w<32||h<32)return false;m=std::make_unique<Impl>(f,w,h);if(m->init(path))return true;Shutdown();return false;}
bool Screen::Process(unsigned time){return m&&m->process(time);}
bool Screen::Render(){return m&&m->render();}
bool Screen::DispatchAction(int action){return m&&m->action(action);}
bool Screen::InjectSyntheticTouch(bool touched,uint16_t x,uint16_t y,int64_t ns){if(!m)return false;m->bridge.Sample(true,touched,touched,x,y,ns);return m->drain();}
bool Screen::Poll(){
#if defined(__WIIU__)
 if(!m)return false;
 const auto result=kodi_vpad_touch::Poll(m->bridge);
 m->poll={result.count,int(result.error),result.touched,result.calibrationCalled,result.calibratedValid,result.x,result.y};return m->drain();
#else
 return false;
#endif
}
PollStatus Screen::LastPoll()const{return m?m->poll:PollStatus{};}
Request Screen::Consume(){if(!m)return Request::None;auto p=m->pending;m->pending=Request::None;return p;}
int Screen::Focused()const{return m?m->focused():0;}
bool Screen::Shutdown(){if(!m)return true;bool ok=m->shutdown();m.reset();return ok;}
}
// La rotazione prende l'aspect pixel dal contesto grafico reale, non uno stub.
float kodi_programmatic_pixel_ratio(){return kodi_texture_platform::Context().GetScalingPixelRatio();}
namespace kodi_gui_image_local {
namespace {
using Color=std::array<unsigned char,4>;
constexpr std::array<Color,6> edge{{{{31,13,7,255}},{{96,160,224,255}},{{220,90,30,255}},{{200,20,90,255}},{{50,210,110,255}},{{30,180,210,255}}}};
constexpr Color background{26,51,77,102},green{0,255,0,255};
struct ImageProbe final:CGUIImage{
 using CGUIImage::CGUIImage;
 bool Allocated()const{return m_texture->IsAllocated();}
};
struct Test{Output out;unsigned checks=0,fails=0;
 void check(const char* label,bool pass){++checks;fails+=!pass;out(std::string("KODI_IMAGE_UI_CHECK ")+label+(pass?" PASS":" FAIL"));}
};
void clear(){glDisable(GL_SCISSOR_TEST);glDisable(GL_BLEND);glDisable(GL_DEPTH_TEST);glDisable(GL_CULL_FACE);glClearColor(.1f,.2f,.3f,.4f);glClear(GL_COLOR_BUFFER_BIT);}
bool near(const Color& a,const Color& b){for(unsigned c=0;c<4;c++)if(std::abs(int(a[c])-int(b[c]))>3)return false;return true;}
bool pixel(Test& t,const char* phase,int x,int y,const Color& want){
 Color got{};glReadPixels(x,y,1,1,GL_RGBA,GL_UNSIGNED_BYTE,got.data());char line[160];
 std::snprintf(line,sizeof(line),"KODI_IMAGE_UI_PIXEL phase=%s xy=%d,%d got=%u,%u,%u,%u",phase,x,y,unsigned(got[0]),unsigned(got[1]),unsigned(got[2]),unsigned(got[3]));t.out(line);return near(got,want);
}
bool edgeFull(Test& t,const char* phase){
 bool good=true;
 for(unsigned row=0;row<2;row++)for(unsigned col=0;col<3;col++)
  good=pixel(t,phase,int(8+8*col),row?24:8,edge[(1-row)*3+col])&&good;
 good=pixel(t,phase,1,1,background)&&good;good=pixel(t,phase,30,30,background)&&good;return good;
}
bool focusPixels(Test& t,const char* phase,bool left){
 const bool a=pixel(t,phase,2,16,left?green:background);const bool b=pixel(t,phase,18,16,left?background:green);return a&&b;
}
}
bool Run(unsigned fbo,const std::string& path,Output out){
 Test t{out};out("KODI_IMAGE_UI_START provider=actual_image_screen");const unsigned previousErrors=kodi_shader_platform::ErrorCount();
 Screen screen;const bool initialized=screen.Init(fbo,32,32,path);t.check("screen_init",initialized);
 if(!initialized){out("KODI_IMAGE_UI_FAIL init");return false;}
 auto& impl=*screen.m;
 t.check("initial_focus",screen.Focused()==Play&&screen.Consume()==Request::None);
 t.check("screen_process",screen.Process(1000)&&impl.play->image.HasProcessed()&&impl.back->image.HasProcessed());
 t.check("screen_render",screen.Render());
 bool left=true;
 for(unsigned row=0;row<2;row++)for(unsigned col=0;col<3;col++)left=pixel(t,"screen-edge",int(5+3*col),row?23:9,edge[(1-row)*3+col])&&left;
 t.check("screen_actual_image_pixels",left);
 t.check("initial_focus_pixels",focusPixels(t,"focus-initial",true));
 {
  ImageProbe image(Parent,99,4,4,24,24,CTextureInfo("textures/missing.png"));
  image.SetInfo(KODI::GUILIB::GUIINFO::CGUIInfoLabel("textures/missing.png","textures/edge.png"));
  image.AllocResources();CDirtyRegionList dirty;image.DoProcess(1100,dirty);
  t.check("original_image_fallback",!image.CanFocus()&&image.GetFileName()=="textures/edge.png"&&image.GetTextureWidth()==3&&image.GetTextureHeight()==2&&image.Allocated());
  clear();image.DoRender();glFinish();t.check("fallback_pixels",edgeFull(t,"fallback"));
  image.DynamicResourceAlloc(true);image.SetVisible(false);image.UpdateVisibility(nullptr);
  clear();image.DoRender();glFinish();t.check("image_hidden_free",!image.Allocated()&&!image.HasProcessed()&&pixel(t,"hidden",16,16,background));
  image.SetVisible(true,true);image.UpdateVisibility(nullptr);dirty.clear();image.DoProcess(1200,dirty);
  clear();image.DoRender();glFinish();t.check("image_visible_reallocate",image.Allocated()&&image.HasProcessed()&&edgeFull(t,"resumed"));
  CGUIMessage set(GUI_MSG_SET_FILENAME,Parent,99);set.SetLabel("textures/pulse.gif");
  bool changed=image.OnMessage(set);dirty.clear();image.DoProcess(1300,dirty);
  CGUIMessage get(GUI_MSG_GET_FILENAME,Parent,99);
  t.check("image_filename_message",changed&&image.OnMessage(get)&&get.GetLabel()=="textures/pulse.gif"&&image.GetFileName()=="textures/pulse.gif"&&image.Allocated());
  std::unique_ptr<CGUIImage> copy(image.Clone());copy->SetWidth(12);
  t.check("image_clone_independent",image.GetWidth()==24&&copy->GetWidth()==12&&copy->GetFileName()==image.GetFileName()&&!copy->CanFocus());
  copy->FreeResources(true);image.FreeResources(true);
 }
 // Il percorso di azione e' quello originale: touch riconosciuto -> XML -> CAction
 // -> hit test / messaggio di movimento -> azione UI proprietaria.
 t.check("touch_right_tap",screen.InjectSyntheticTouch(true,640,240,1000000000)&&screen.InjectSyntheticTouch(false,0,0,1100000000)&&screen.Focused()==Back&&screen.Consume()==Request::Back&&screen.Consume()==Request::None);
 t.check("right_focus_render",screen.Process(1400)&&screen.Render()&&focusPixels(t,"focus-right",false));
 t.check("original_swipe_left",screen.InjectSyntheticTouch(true,700,240,2000000000)&&screen.InjectSyntheticTouch(true,550,240,2100000000)&&screen.InjectSyntheticTouch(false,0,0,2200000000)&&screen.Focused()==Play&&screen.Consume()==Request::None);
 t.check("left_focus_render",screen.Process(1500)&&screen.Render()&&focusPixels(t,"focus-left",true));
 t.check("original_right_navigation",screen.DispatchAction(ACTION_MOVE_RIGHT)&&screen.Focused()==Back&&screen.Consume()==Request::None);
 t.check("original_left_navigation",screen.DispatchAction(ACTION_MOVE_LEFT)&&screen.Focused()==Play);
 t.check("touch_play_handoff",screen.InjectSyntheticTouch(true,200,240,3000000000)&&screen.InjectSyntheticTouch(false,0,0,3100000000)&&screen.Focused()==Play&&screen.Consume()==Request::PlayLocal&&screen.Consume()==Request::None);
 t.check("final_screen_render",screen.Process(1600)&&screen.Render()&&focusPixels(t,"focus-final",true));
#if defined(__WIIU__)
 const bool poll=screen.Poll();const auto p=screen.LastPoll();char line[220];
 std::snprintf(line,sizeof(line),"KODI_IMAGE_UI_NATIVE_POLL count=%d error=%d touched=%u calibration_called=%u valid=%u xy=%u,%u physical=NOT_VERIFIED",p.count,p.error,unsigned(p.touched),unsigned(p.calibrationCalled),unsigned(p.valid),unsigned(p.x),unsigned(p.y));out(line);
 t.check("native_vpad_poll",poll);
#endif
 std::vector<GLuint> ids;
 for(const char* name:{"textures/edge.png","textures/pulse.gif"}){
  const auto& a=impl.manager.Load(name,true);
  for(auto& texture:a.m_textures){texture->LoadToGPU();texture->BindToUnit(0);GLint id=0;glGetIntegerv(GL_TEXTURE_BINDING_2D,&id);if(id>0&&glIsTexture(GLuint(id))==GL_TRUE)ids.push_back(GLuint(id));}
  impl.manager.ReleaseTexture(name);
 }
 const bool unique=ids.size()==3&&ids[0]!=ids[1]&&ids[0]!=ids[2]&&ids[1]!=ids[2];
 t.check("actual_texture_ids",unique);bool clean=screen.Shutdown();
 for(GLuint id:ids)clean=glIsTexture(id)==GL_FALSE&&clean;
 kodi_shader_platform::VerifyGLState();clean=clean&&kodi_shader_platform::ErrorCount()==previousErrors;
 t.check("screen_resource_cleanup",clean);char result[96];std::snprintf(result,sizeof(result),"KODI_IMAGE_UI_RESULT checks=%u failure=%u",t.checks,t.fails);out(result);
 const bool pass=t.fails==0&&t.checks==23;out(pass?"KODI_IMAGE_UI_PASS":"KODI_IMAGE_UI_FAIL");return pass;
}
}
