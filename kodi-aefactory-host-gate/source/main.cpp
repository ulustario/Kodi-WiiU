// SPDX-License-Identifier: GPL-2.0-or-later
// Sink diagnostico host finito: memorizza PCM, non emula AX o riproduzione.
#include "cores/AudioEngine/AESinkFactory.h"
#include "cores/AudioEngine/Interfaces/AESink.h"
#include "ServiceBroker.h"
#include "kodi_clog_original.h"
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <thread>
#include <vector>
namespace {
using namespace AE;
constexpr unsigned Frames=15360,Period=144,Rate=48000;
constexpr char Driver[]="HOST-FINITE",Device[]="diagnostic";
std::vector<std::int16_t> completed;
unsigned closes{},drains{},cleanups{};
class FiniteSink final:public IAESink {
 std::vector<std::int16_t> pcm;
 bool live{},drained{};
public:
 const char* GetName() override{return Driver;}
 bool Initialize(AEAudioFormat& fmt,std::string& dev) override {
   if(live||dev!=Device||fmt.m_dataFormat!=AE_FMT_S16NE||fmt.m_sampleRate!=Rate||fmt.m_channelLayout!=CAEChannelInfo(AE_CH_LAYOUT_2_0)||fmt.m_streamInfo.m_type!=CAEStreamInfo::STREAM_TYPE_NULL)return false;
   fmt.m_frames=Period;fmt.m_frameSize=4;pcm.reserve(2*Frames);live=true;return true;
 }
 void Deinitialize() override {if(live){pcm.clear();live=false;++closes;}}
 double GetCacheTotal() override{return double(Frames)/Rate;}
 unsigned AddPackets(uint8_t**data,unsigned frames,unsigned offset) override {
   std::this_thread::sleep_for(std::chrono::microseconds(100));
   if(!live||drained||!data||!data[0]||!frames||offset>Frames+7||frames>Frames+7-offset)return 0;
   const unsigned count=std::min({frames,Period,Frames-unsigned(pcm.size()/2)});
   const auto before=pcm.size();pcm.resize(before+count*2);
   if(count)std::memcpy(pcm.data()+before,data[0]+std::size_t(offset)*4,std::size_t(count)*4);
   return count;
 }
 void GetDelay(AEDelayStatus& status) override {
   status.SetDelay(live&&!drained?double(pcm.size()/2)/Rate:0.0);status.maxcorrection=0;
 }
 void Drain() override {
   if(live&&!drained){completed=pcm;drained=true;++drains;}
 }
};
std::unique_ptr<IAESink> create(std::string& d,AEAudioFormat& f){auto sink=std::make_unique<FiniteSink>();if(sink->Initialize(f,d))return sink;return {};}
void enumerate(AEDeviceInfoList& values,bool){
 CAEDeviceInfo d{};d.m_deviceName=Device;d.m_displayName="Host finite PCM diagnostic";d.m_deviceType=AE_DEVTYPE_PCM;d.m_channels=AE_CH_LAYOUT_2_0;
 d.m_sampleRates={Rate};d.m_dataFormats={AE_FMT_S16NE};d.m_wantsIECPassthrough=false;d.m_onlyPCM=true;values.push_back(d);
}
AEAudioFormat format(){AEAudioFormat f;f.m_dataFormat=AE_FMT_S16NE;f.m_sampleRate=Rate;f.m_channelLayout=AE_CH_LAYOUT_2_0;f.m_streamInfo.m_sampleRate=0;f.m_streamInfo.m_channels=0;return f;}
bool run(){
 if(CServiceBroker::GetActiveAE()||CAESinkFactory::HasSinks())return false;
 CAESinkFactory::RegisterSink({Driver,create,enumerate,[]{++cleanups;}});
 if(!CAESinkFactory::HasSinks()||CServiceBroker::GetActiveAE())return false;
 std::vector<AESinkInfo> list;CAESinkFactory::EnumerateEx(list,true,Driver);
 if(list.size()!=1||list[0].m_sinkName!=Driver||list[0].m_deviceInfoList.size()!=1)return false;
 auto& d=list[0].m_deviceInfoList[0];
 if(d.m_deviceName!=Device||d.m_dataFormats!=AEDataFormatList{AE_FMT_S16NE}||d.m_sampleRates!=AESampleRateList{Rate}||d.m_channels!=CAEChannelInfo(AE_CH_LAYOUT_2_0)||!d.m_onlyPCM||d.m_wantsIECPassthrough||!d.m_streamTypes.empty())return false;
 auto parsed=CAESinkFactory::ParseDevice(d.ToDeviceString(Driver));
 if(parsed.driver!=Driver||parsed.name!=Device||parsed.friendlyName!=d.m_displayName)return false;
 auto unknown=CAESinkFactory::ParseDevice("unknown:foo|bar");if(!unknown.driver.empty())return false;
 auto f=format();auto bad=f;bad.m_dataFormat=AE_FMT_RAW;if(CAESinkFactory::Create(d.ToDeviceString(Driver),bad))return false;
 bad=f;bad.m_sampleRate=44100;if(CAESinkFactory::Create(d.ToDeviceString(Driver),bad))return false;
 bad=f;bad.m_channelLayout=AE_CH_LAYOUT_1_0;if(CAESinkFactory::Create(d.ToDeviceString(Driver),bad))return false;
 bad=f;if(CAESinkFactory::Create("HOST-FINITE:missing",bad)||CAESinkFactory::Create("UNKNOWN:diagnostic",bad))return false;
 auto sink=CAESinkFactory::Create(d.ToDeviceString(Driver),f);
 if(!sink||f.m_frames!=Period||f.m_frameSize!=4||f.m_sampleRate!=Rate||std::string(sink->GetName())!=Driver||sink->GetCacheTotal()!=0.32)return false;
 std::vector<std::int16_t> expected(2*Frames);expected[2*4800]=1234;expected[2*12000+1]=-2345;
 // Input include prefisso estraneo; la prima scrittura parte a offset 7.
 std::vector<std::int16_t> input(2*(Frames+7),-3210);std::copy(expected.begin(),expected.end(),input.begin()+14);
 // Passare blocchi reali a puntatore di base e offset crescente, come ActiveAESink.
 unsigned sent=0,partial=0;
 while(sent<Frames){uint8_t* ptr=reinterpret_cast<uint8_t*>(input.data());const unsigned ask=std::min(400u,Frames-sent);
  unsigned n=sink->AddPackets(&ptr,ask,sent+7);if(!n||n>ask)return false;partial+=n<ask;sent+=n;}
 // Prefisso e offset 7 garantiscono che non si sia copiato il puntatore di base.
 if(!partial||sent!=Frames)return false;
 std::fill(input.begin(),input.end(),0);std::vector<std::int16_t>().swap(input);
 AEDelayStatus status;sink->GetDelay(status);if(!status.tick||std::abs(status.GetDelay()-0.32)>1e-12||status.maxcorrection!=0)return false;
 sink->Drain();sink->GetDelay(status);if(status.GetDelay()!=0||completed!=expected||drains!=1)return false;
 if(sink->AddPackets(nullptr,1,0)!=0)return false;
 sink->Deinitialize();sink.reset();CAESinkFactory::Cleanup();CAESinkFactory::ClearSinks();
 return closes==1&&cleanups==1&&!CAESinkFactory::HasSinks()&&!CServiceBroker::GetActiveAE();
}
}
int main(){const bool ok=run();std::puts(ok?"KODI_AE_FACTORY_HOST_PASS (finite PCM memory sink, no AX or ActiveAE proof)":"KODI_AE_FACTORY_HOST_FAIL");return ok?0:1;}
