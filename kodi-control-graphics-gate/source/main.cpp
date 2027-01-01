#include "GUIAction.h"
#include "GUIControl.h"
#include "control_graphics.hpp"
#include "rendering/MatrixGL.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <vector>
namespace {
std::array<int,4> vp{0,0,32,32};
std::array<int,4> viewport(){return vp;}
RESOLUTION_INFO resolution(32,32,1.f,"fixture framebuffer");
const RESOLUTION_INFO& getResolution(const CGraphicContext&){return resolution;}
struct Control final:CGUIControl {
 explicit Control(CGraphicContext& gfx):CGUIControl(100,50,3,5,10,7),context(&gfx){}
 Control* Clone()const override{return new Control(*this);}
 void Process(unsigned int t,CDirtyRegionList& r)override{++processed;CGUIControl::Process(t,r);}
 void Render()override{++rendered;renderX=context->GetGUIMatrix().TransformXCoord(0,0,0);renderY=context->GetGUIMatrix().TransformYCoord(0,0,0);renderAlpha=context->MergeAlpha(0xffffffff);}
 unsigned processed=0,rendered=0;
 float renderX=0,renderY=0;
 UTILS::COLOR::Color renderAlpha=0;
 CGraphicContext* context;
};
unsigned checks=0,failure=0;
void check(const char* label,bool pass){++checks;failure+=!pass;std::printf("KODI_CONTROL_GRAPHICS_CHECK %s %s\n",label,pass?"PASS":"FAIL");}
bool rect(const CRect& r,float a,float b,float c,float d){return std::fabs(r.x1-a)<0.001f&&std::fabs(r.y1-b)<0.001f&&std::fabs(r.x2-c)<0.001f&&std::fabs(r.y2-d)<0.001f;}
}
float kodi_programmatic_pixel_ratio(){return resolution.fPixelRatio;} // Aspect del target sintetico esplicito.
int main(int argc,char** argv){
 CGraphicContext ctx;kodi_control_graphics::Adapter adapter(ctx);
 kodi_control_graphics::Scope projection(ctx,viewport,getResolution);
 kodi_control::Services services;services.graphics=&adapter;kodi_control::Scope controls(services);
 if(argc==2&&std::string(argv[1])=="--camera"){adapter.SetCameraPosition(CPoint(0,0));return 3;}
 if(argc==2&&std::string(argv[1])=="--stereo"){adapter.SetStereoFactor(1.f);return 3;}
 std::puts("KODI_CONTROL_GRAPHICS_START provider=actual_context_projection");
 glMatrixModview.Clear();glMatrixProject.Clear();glMatrixModview->LoadIdentity();glMatrixProject->LoadIdentity();glMatrixProject->Ortho2D(0,32,0,32);
 check("projection_rect",rect(ctx.GenerateAABB(CRect(3,5,13,12)),3,20,13,27));
 ctx.AddTransform(TransformMatrix::CreateTranslation(7,3));check("translated_rect",rect(ctx.GenerateAABB(CRect(3,5,13,12)),10,17,20,24));ctx.RemoveTransform();
 check("transform_restore",rect(ctx.GenerateAABB(CRect(3,5,13,12)),3,20,13,27));
 vp={10,20,64,32};check("viewport_mapping_original",rect(ctx.GenerateAABB(CRect(3,5,13,12)),16,20,36,27));vp={0,0,32,32};
 check("fps_default",ctx.GetFPS()==60.f&&ctx.GetStereoMode()==RENDER_STEREO_MODE_OFF);
 Control control(ctx);control.AllocResources();CDirtyRegionList dirty;
 ctx.AddTransform(TransformMatrix::CreateTranslation(7,3));
 control.DoProcess(100,dirty);
 check("process_real_region",control.HasProcessed()&&control.processed==1&&rect(control.GetRenderRegion(),10,17,20,24)&&dirty.size()==1&&rect(dirty[0],10,17,20,24));
 ctx.RemoveTransform();control.DoRender();
 check("render_cached_transform",control.rendered==1&&control.renderX==7&&control.renderY==3&&control.renderAlpha==0xffffffff);
 check("render_context_restored",rect(ctx.GenerateAABB(CRect(3,5,13,12)),3,20,13,27));
 dirty.clear();control.DoProcess(101,dirty);
 check("position_dirty_union",control.processed==2&&dirty.size()==1&&rect(dirty[0],3,17,20,27)&&rect(control.GetRenderRegion(),3,20,13,27));
 dirty.clear();control.DoProcess(102,dirty);check("stationary_no_dirty",control.processed==3&&dirty.empty());
 control.SetPosition(6,7);control.SetWidth(12);dirty.clear();control.DoProcess(103,dirty);
 check("move_resize_dirty",dirty.size()==1&&rect(dirty[0],3,18,18,27)&&rect(control.GetRenderRegion(),6,18,18,25));
 control.SetVisible(false);dirty.clear();control.DoProcess(104,dirty);control.DoRender();
 check("hidden_no_process_render",control.processed==4&&control.rendered==1&&dirty.size()==1&&rect(dirty[0],6,18,18,25));
 dirty.clear();control.DoProcess(105,dirty);control.DoRender();
 check("hidden_stationary",dirty.empty()&&control.processed==4&&control.rendered==1);
 control.SetVisible(true,true);dirty.clear();control.DoProcess(106,dirty);control.DoRender();
 check("visible_process_render",control.processed==5&&control.rendered==2&&dirty.size()==1);
 control.FreeResources();
 std::printf("KODI_CONTROL_GRAPHICS_RESULT checks=%u failure=%u\n",checks,failure);
 std::puts(failure?"KODI_CONTROL_GRAPHICS_FAIL":"KODI_CONTROL_GRAPHICS_PASS");return failure?1:0;
}
