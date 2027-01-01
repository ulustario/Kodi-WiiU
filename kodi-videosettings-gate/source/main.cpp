/* Full original CVideoSettings and locked setters, no settings service. */
#include "cores/VideoSettings.h"
#include "threads/CriticalSection.h"
#include <atomic>
#include <cstdio>
#include <mutex>
#include <thread>
#include <type_traits>
#include <utility>
static_assert(FMT_VERSION==90100,"fmt 9.1.0 required");
namespace {
bool defaults(const CVideoSettings& a){
 return a.m_InterlaceMethod==VS_INTERLACEMETHOD_AUTO&&a.m_ScalingMethod==VS_SCALINGMETHOD_LINEAR&&a.m_ViewMode==ViewModeNormal&&a.m_CustomZoomAmount==1&&a.m_CustomPixelRatio==1&&a.m_CustomVerticalShift==0&&!a.m_CustomNonLinStretch&&a.m_AudioStream==-1&&a.m_SubtitleStream==-1&&a.m_SubtitleDelay==0&&a.m_subtitleVerticalPosition==0&&!a.m_subtitleVerticalPositionSave&&a.m_SubtitleOn&&a.m_Brightness==50&&a.m_Contrast==50&&a.m_Gamma==20&&a.m_Sharpness==0&&a.m_NoiseReduction==0&&!a.m_PostProcess&&a.m_VolumeAmplification==0&&a.m_AudioDelay==0&&a.m_ResumeTime==0&&a.m_StereoMode==0&&!a.m_StereoInvert&&a.m_VideoStream==-1&&a.m_ToneMapMethod==VS_TONEMAPMETHOD_REINHARD&&a.m_ToneMapParam==1&&a.m_Orientation==0&&a.m_CenterMixLevel==0;
}
template<class E,size_t N> bool check_map(const std::pair<E,const char*> (&values)[N],E sentinel){
 for(auto const& v:values)if(fmt::format("{}",v.first)!=v.second)return false;
 try{(void)fmt::format("{}",sentinel);}catch(const std::range_error&){return true;}catch(...){return false;}
 return false;
}
bool gate(){
 CVideoSettings a,b;if(!defaults(a)||!defaults(b)||(a!=b))return false;
 std::puts("KODI_WIIU_VIDEOSETTINGS_DEFAULT full_original_class=1 fields=29 default_equality=1");
 unsigned differentiated=0;
 #define DIFF(field,v) do{b=a;b.field=v;if(!(a!=b)||!(b!=a))return false;++differentiated;}while(false)
 DIFF(m_InterlaceMethod,VS_INTERLACEMETHOD_NONE);DIFF(m_ScalingMethod,VS_SCALINGMETHOD_NEAREST);DIFF(m_ViewMode,ViewModeZoom);DIFF(m_CustomZoomAmount,2);DIFF(m_CustomPixelRatio,2);DIFF(m_CustomVerticalShift,1);DIFF(m_CustomNonLinStretch,true);DIFF(m_AudioStream,1);DIFF(m_SubtitleStream,1);DIFF(m_SubtitleDelay,1);DIFF(m_subtitleVerticalPosition,1);DIFF(m_subtitleVerticalPositionSave,true);DIFF(m_SubtitleOn,false);DIFF(m_Brightness,51);DIFF(m_Contrast,51);DIFF(m_Gamma,21);DIFF(m_Sharpness,1);DIFF(m_NoiseReduction,1);DIFF(m_PostProcess,true);DIFF(m_VolumeAmplification,1);DIFF(m_AudioDelay,1);DIFF(m_ResumeTime,1);DIFF(m_StereoMode,1);DIFF(m_StereoInvert,true);DIFF(m_VideoStream,1);DIFF(m_ToneMapMethod,VS_TONEMAPMETHOD_OFF);DIFF(m_ToneMapParam,2);DIFF(m_Orientation,90);DIFF(m_CenterMixLevel,1);
 #undef DIFF
 b=a;if(differentiated!=29||(b!=a))return false;
 std::puts("KODI_WIIU_VIDEOSETTINGS_COMPARE individual_field_differences=29 symmetric=1 copy_equal=1");
 const std::pair<EINTERLACEMETHOD,const char*> interlace[]={
 {VS_INTERLACEMETHOD_NONE,"none"},{VS_INTERLACEMETHOD_AUTO,"auto"},{VS_INTERLACEMETHOD_RENDER_BLEND,"render blend"},{VS_INTERLACEMETHOD_RENDER_WEAVE,"render weave"},{VS_INTERLACEMETHOD_RENDER_BOB,"render bob"},{VS_INTERLACEMETHOD_DEINTERLACE,"deinterlace"},{VS_INTERLACEMETHOD_VDPAU_BOB,"vdpau bob"},{VS_INTERLACEMETHOD_VDPAU_INVERSE_TELECINE,"vdpau inverse telecine"},{VS_INTERLACEMETHOD_VDPAU_TEMPORAL,"vdpau temporal"},{VS_INTERLACEMETHOD_VDPAU_TEMPORAL_HALF,"vdpau temporal half"},{VS_INTERLACEMETHOD_VDPAU_TEMPORAL_SPATIAL,"vdpau temporal spatial"},{VS_INTERLACEMETHOD_VDPAU_TEMPORAL_SPATIAL_HALF,"vdpau temporal spatial half"},{VS_INTERLACEMETHOD_DEINTERLACE_HALF,"deinterlace half"},{VS_INTERLACEMETHOD_VAAPI_BOB,"vaapi bob"},{VS_INTERLACEMETHOD_VAAPI_MADI,"vaapi madi"},{VS_INTERLACEMETHOD_VAAPI_MACI,"vaapi maci"},{VS_INTERLACEMETHOD_DXVA_AUTO,"dxva auto"}};
 const std::pair<ESCALINGMETHOD,const char*> scaling[]={
 {VS_SCALINGMETHOD_NEAREST,"nearest neighbour"},{VS_SCALINGMETHOD_LINEAR,"linear"},{VS_SCALINGMETHOD_CUBIC_B_SPLINE,"cubic b spline"},{VS_SCALINGMETHOD_CUBIC_MITCHELL,"cubic mitchell"},{VS_SCALINGMETHOD_CUBIC_CATMULL,"cubic catmull"},{VS_SCALINGMETHOD_CUBIC_0_075,"cubic 0/075"},{VS_SCALINGMETHOD_CUBIC_0_1,"cubic 0/1"},{VS_SCALINGMETHOD_LANCZOS2,"lanczos2"},{VS_SCALINGMETHOD_LANCZOS3_FAST,"lanczos3 fast"},{VS_SCALINGMETHOD_LANCZOS3,"lanczos3"},{VS_SCALINGMETHOD_SINC8,"sinc8"},{VS_SCALINGMETHOD_BICUBIC_SOFTWARE,"bicubic software"},{VS_SCALINGMETHOD_LANCZOS_SOFTWARE,"lanczos software"},{VS_SCALINGMETHOD_SINC_SOFTWARE,"sinc software"},{VS_SCALINGMETHOD_VDPAU_HARDWARE,"vdpau"},{VS_SCALINGMETHOD_DXVA_HARDWARE,"dxva"},{VS_SCALINGMETHOD_AUTO,"auto"},{VS_SCALINGMETHOD_SPLINE36_FAST,"spline32 fast"},{VS_SCALINGMETHOD_SPLINE36,"spline32"}};
 const std::pair<ETONEMAPMETHOD,const char*> tone[]={{VS_TONEMAPMETHOD_OFF,"off"},{VS_TONEMAPMETHOD_REINHARD,"reinhard"},{VS_TONEMAPMETHOD_ACES,"aces"},{VS_TONEMAPMETHOD_HABLE,"hable"}};
 if(!check_map(interlace,VS_INTERLACEMETHOD_MAX)||!check_map(scaling,VS_SCALINGMETHOD_MAX)||!check_map(tone,VS_TONEMAPMETHOD_MAX))return false;
 std::puts("KODI_WIIU_VIDEOSETTINGS_FORMAT real_fmt91=1 interlace=17 scaling=19 tone=4 original_spline32=1 invalid_sentinels_throw=3");
 CCriticalSection cs;CVideoSettingsLocked locked(a,cs);static_assert(!std::is_copy_constructible<CVideoSettingsLocked>::value,"original ownership");static_assert(!std::is_copy_assignable<CVideoSettingsLocked>::value,"original ownership");
 locked.SetSubtitleStream(7);locked.SetSubtitleVisible(false);locked.SetAudioStream(3);locked.SetVideoStream(1);locked.SetAudioDelay(0.25f);locked.SetSubtitleDelay(-0.5f);locked.SetSubtitleVerticalPosition(32,true);locked.SetViewMode(ViewModeCustom,1.5f,1.25f,-0.25f,true);locked.SetVolumeAmplification(2);
 if(a.m_SubtitleStream!=7||a.m_SubtitleOn||a.m_AudioStream!=3||a.m_VideoStream!=1||a.m_AudioDelay!=0.25f||a.m_SubtitleDelay!=-0.5f||a.m_subtitleVerticalPosition!=32||!a.m_subtitleVerticalPositionSave||a.m_ViewMode!=ViewModeCustom||a.m_CustomZoomAmount!=1.5f||a.m_CustomPixelRatio!=1.25f||a.m_CustomVerticalShift!=-0.25f||!a.m_CustomNonLinStretch||a.m_VolumeAmplification!=2)return false;
 std::puts("KODI_WIIU_VIDEOSETTINGS_SETTERS all_nine=1 underlying_reference=1 noncopyable=1");
 // Lettore reale usa lo stesso lock; non affermiamo sicurezza delle letture naked.
 std::atomic<bool> start{false},done{false},good{true};std::atomic<unsigned> samples{0};
 std::thread reader([&]{start.store(true);do{std::unique_lock<CCriticalSection> guard(cs);
 bool x=a.m_ViewMode==ViewModeCustom&&a.m_CustomZoomAmount==1.5f&&a.m_CustomPixelRatio==1.25f&&a.m_CustomVerticalShift==-0.25f&&a.m_CustomNonLinStretch;
 bool y=a.m_ViewMode==ViewModeNormal&&a.m_CustomZoomAmount==1&&a.m_CustomPixelRatio==1&&a.m_CustomVerticalShift==0&&!a.m_CustomNonLinStretch;
 if(!x&&!y)good.store(false);
 ++samples;}while(!done.load());});
 while(!start.load())std::this_thread::yield();
 for(unsigned i=0;i<512;++i)if(i&1)locked.SetViewMode(ViewModeCustom,1.5f,1.25f,-0.25f,true);else locked.SetViewMode(ViewModeNormal,1,1,0,false);
 done.store(true);reader.join();
 if(!good.load()||!samples.load()||a.m_ViewMode!=ViewModeCustom||a.m_CustomZoomAmount!=1.5f)return false;
 std::puts("KODI_WIIU_VIDEOSETTINGS_LOCKS actual_recursive_mutex=1 concurrent_view_tuple=1 final_coherent=1");
 return true;
}
}
int main(){bool ok=gate();std::printf("KODI_WIIU_VIDEOSETTINGS_%s rc=%d (full original class)\n",ok?"PASS":"FAIL",ok?0:1);return ok?0:1;}
