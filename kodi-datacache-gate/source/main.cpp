/* Gate full CDataCacheCore original: no service singleton. */
#include "cores/DataCacheCore.h"
#include <atomic>
#include <cstdio>
#include <thread>
#if defined(__WIIU__)
#include <coreinit/debug.h>
#include <whb/proc.h>
#define SAY(s) OSReport("%s\n",s)
#define SAY_STATUS(...) OSReport(__VA_ARGS__)
#else
#define SAY(s) std::puts(s)
#define SAY_STATUS(...) std::printf(__VA_ARGS__)
#endif
namespace {
bool defaults(CDataCacheCore& c){
 time_t s=-1;int64_t t=-1,mi=-1,ma=-1;c.GetPlayTimes(s,t,mi,ma);
 return c.GetVideoDecoderName().empty()&&!c.IsVideoHwDecoder()&&c.GetVideoDeintMethod().empty()&&c.GetVideoPixelFormat().empty()&&c.GetVideoStereoMode().empty()&&c.GetVideoWidth()==0&&c.GetVideoHeight()==0&&c.GetVideoFps()==0&&c.GetVideoDAR()==0&&!c.IsVideoInterlaced()&&c.GetAudioDecoderName().empty()&&c.GetAudioChannels().empty()&&c.GetAudioSampleRate()==0&&c.GetAudioBitsPerSample()==0&&c.GetEditList().empty()&&c.GetCuts().empty()&&c.GetSceneMarkers().empty()&&c.GetChapters().empty()&&!c.IsRenderClockSync()&&!c.IsSeeking()&&!c.GetGuiRender()&&!c.GetVideoRender()&&c.GetSpeed()==1&&c.GetTempo()==1&&!c.IsFrameAdvance()&&!c.HasPerformedSeek(60)&&c.GetSeekOffSet()==0&&!c.IsPlayerStateChanged()&&!c.HasAVInfoChanges()&&s==0&&t==0&&mi==0&&ma==0&&c.GetStartTime()==0&&c.GetPlayTime()==0&&c.GetMinTime()==0&&c.GetMaxTime()==0&&c.GetPlayPercentage()==0;
}
bool gate(){
 CDataCacheCore c;if(!defaults(c))return false;
 SAY("KODI_WIIU_DATACACHE_DEFAULT original_constructor=1 all_cache_groups=1 default_speed_tempo=1");
 c.SetVideoDecoderName("ff-h264",false);c.SetVideoDeintMethod("yadif");c.SetVideoPixelFormat("yuv420p");c.SetVideoStereoMode("left_right");c.SetVideoDimensions(96,48);c.SetVideoFps(25);c.SetVideoDAR(2);c.SetVideoInterlaced(true);
 if(c.GetVideoDecoderName()!="ff-h264"||c.IsVideoHwDecoder()||c.GetVideoDeintMethod()!="yadif"||c.GetVideoPixelFormat()!="yuv420p"||c.GetVideoStereoMode()!="left_right"||c.GetVideoWidth()!=96||c.GetVideoHeight()!=48||c.GetVideoFps()!=25||c.GetVideoDAR()!=2||!c.IsVideoInterlaced())return false;
 // Toggle cached hardware metadata, not hardware decoding.
 c.SetVideoDecoderName("metadata-only",true);if(!c.IsVideoHwDecoder()||c.GetVideoDecoderName()!="metadata-only")return false;
 c.SetAudioDecoderName("pcm");c.SetAudioChannels("FL FR");c.SetAudioSampleRate(48000);c.SetAudioBitsPerSample(16);
 if(c.GetAudioDecoderName()!="pcm"||c.GetAudioChannels()!="FL FR"||c.GetAudioSampleRate()!=48000||c.GetAudioBitsPerSample()!=16)return false;
 SAY("KODI_WIIU_DATACACHE_AV all_video_fields=1 audio_fields=1 cached_hardware_flag=1");
 c.SignalVideoInfoChange();if(!c.HasAVInfoChanges()||c.HasAVInfoChanges())return false;
 c.SignalAudioInfoChange();if(!c.HasAVInfoChanges()||c.HasAVInfoChanges())return false;
 c.SignalSubtitleInfoChange();if(!c.HasAVInfoChanges()||c.HasAVInfoChanges())return false;
 std::vector<EDL::Edit> edits{{10,20,EDL::Action::CUT},{30,50,EDL::Action::MUTE}};
 std::vector<int64_t> cuts{10,20},scenes{30,40};
 std::vector<std::pair<std::string,int64_t>> chapters{{"one",0},{"two",1000}};
 c.SetEditList(edits);c.SetCuts(cuts);c.SetSceneMarkers(scenes);c.SetChapters(chapters);
 edits[0].start=99;cuts[0]=99;scenes[0]=99;chapters[0].first="changed";
 auto const& stored=c.GetEditList();
 if(stored.size()!=2||stored[0].start!=10||stored[0].end!=20||stored[0].action!=EDL::Action::CUT||stored[1].start!=30||stored[1].end!=50||stored[1].action!=EDL::Action::MUTE||c.GetCuts()!=std::vector<int64_t>{10,20}||c.GetSceneMarkers()!=std::vector<int64_t>{30,40}||c.GetChapters()!=std::vector<std::pair<std::string,int64_t>>{{"one",0},{"two",1000}})return false;
 SAY("KODI_WIIU_DATACACHE_CONTENT original_edl=1 cuts=1 scenes=1 chapters=1 independent_copy=1 av_change_consume=1");
 c.SetRenderClockSync(true);c.SetStateSeeking(true);if(!c.IsSeeking()||!c.IsPlayerStateChanged()||c.IsPlayerStateChanged())return false;
 c.SetGuiRender(true);if(!c.GetGuiRender()||!c.IsPlayerStateChanged()||c.IsPlayerStateChanged())return false;
 c.SetVideoRender(true);if(!c.GetVideoRender()||!c.IsPlayerStateChanged()||c.IsPlayerStateChanged())return false;
 c.SetSpeed(1.25f,2);c.SetFrameAdvance(true);c.SeekFinished(-125);
 if(!c.IsRenderClockSync()||c.GetSpeed()!=2||c.GetTempo()!=1.25f||!c.IsFrameAdvance()||!c.HasPerformedSeek(60)||c.HasPerformedSeek(0)||c.GetSeekOffSet()!=-125)return false;
 SAY("KODI_WIIU_DATACACHE_STATE render=1 seek_offset=1 recent_seek=1 speed_tempo=1 frame_advance=1 state_change_consume=1");
 c.SetPlayTimes(123,500,-500,1500);time_t s;int64_t t,mi,ma;c.GetPlayTimes(s,t,mi,ma);
 if(s!=123||t!=500||mi!=-500||ma!=1500||c.GetStartTime()!=123||c.GetPlayTime()!=500||c.GetMinTime()!=-500||c.GetMaxTime()!=1500||c.GetPlayPercentage()!=25)return false;
 c.SetPlayTimes(123,500,40,40);if(c.GetPlayPercentage()!=0)return false;
 c.SetPlayTimes(123,500,40,20);if(c.GetPlayPercentage()!=0)return false;
 SAY("KODI_WIIU_DATACACHE_TIME tuple=1 original_current_over_duration=25 invalid_ranges_zero=1");
 c.SetPlayTimes(1,100,0,1000);std::atomic<bool> start{false},done{false},good{true};std::atomic<unsigned> samples{0};
 std::thread reader([&]{start.store(true);do{time_t a;int64_t b,d,e;c.GetPlayTimes(a,b,d,e);if(!((a==1&&b==100&&d==0&&e==1000)||(a==2&&b==200&&d==10&&e==2000)))good.store(false);++samples;}while(!done.load());});
 while(!start.load())std::this_thread::yield();
 for(unsigned i=0;i<512;++i)if(i&1)c.SetPlayTimes(1,100,0,1000);else c.SetPlayTimes(2,200,10,2000);
 done.store(true);reader.join();if(!good.load()||!samples.load())return false;
 SAY("KODI_WIIU_DATACACHE_LOCKS original_lock=1 concurrent_time_tuple=1");
 c.SignalAudioInfoChange();c.SetGuiRender(false);c.Reset();if(!defaults(c))return false;c.Reset();if(!defaults(c))return false;
 SAY("KODI_WIIU_DATACACHE_RESET all_fields=1 change_flags=1 repeated=1 sequential_only=1");
 return true;
}
}
int main(){
#if defined(__WIIU__)
 WHBProcInit();
#endif
 bool ok=gate();
 SAY_STATUS("KODI_WIIU_DATACACHE_%s rc=%d (full original class, no singleton)\n",ok?"PASS":"FAIL",ok?0:1);
#if defined(__WIIU__)
 WHBProcStopRunning();(void)WHBProcIsRunning();WHBProcShutdown();
#endif
 return ok?0:1;
}
