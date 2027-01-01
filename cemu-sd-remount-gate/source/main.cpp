// SPDX-License-Identifier: GPL-2.0-or-later
#include <coreinit/filesystem.h>
#include <coreinit/debug.h>
#include <whb/proc.h>
#include <cstdint>
#include <cstring>

namespace {
alignas(64) FSClient client{};
alignas(64) FSCmdBlock cmd{};
alignas(64) FSMountSource source{};
alignas(64) std::uint8_t read_buffer[4096]{};
char mounted_path[128]{};
constexpr char target[]="/vol/external01";
constexpr char sample[]="/vol/external01/sample.mp4";
constexpr std::uint32_t expected=0xd764e49b;
bool mounted=false;
bool mount()
{
  std::memset(mounted_path,0,sizeof(mounted_path));
  if(FSGetMountSource(&client,&cmd,FS_MOUNT_SOURCE_SD,&source,FS_ERROR_FLAG_ALL)!=FS_STATUS_OK)return false;
  const auto status=FSMount(&client,&cmd,&source,mounted_path,sizeof(mounted_path),FS_ERROR_FLAG_ALL);
  if(status!=FS_STATUS_OK)return false;
  mounted=std::strcmp(mounted_path,target)==0;
  if(!mounted)OSReport("CEMU_SD_REMOUNT_UNEXPECTED_TARGET\n");
  return mounted;
}
std::uint32_t crc_update(std::uint32_t crc,const std::uint8_t* bytes,unsigned count)
{
  for(unsigned i=0;i<count;++i){crc^=bytes[i];for(unsigned b=0;b<8;++b)crc=(crc>>1)^((crc&1)?0xedb88320u:0);}
  return crc;
}
bool read_sample()
{
  FSFileHandle file{};
  if(FSOpenFile(&client,&cmd,sample,"r",&file,FS_ERROR_FLAG_ALL)!=FS_STATUS_OK)return false;
  std::uint32_t crc=0xffffffffu;
  unsigned bytes=0;
  bool ended=false;
  for(unsigned i=0;i<5;++i){
    const auto rc=FSReadFile(&client,&cmd,read_buffer,1,sizeof(read_buffer),file,0,FS_ERROR_FLAG_ALL);
    if(rc==0||rc==FS_STATUS_END){ended=true;break;}
    if(rc<0||rc>static_cast<int>(sizeof(read_buffer))){OSReport("CEMU_SD_REMOUNT_READ_FAIL rc=%d\n",static_cast<int>(rc));break;}
    crc=crc_update(crc,read_buffer,static_cast<unsigned>(rc));bytes+=static_cast<unsigned>(rc);
  }
  const auto close=FSCloseFile(&client,&cmd,file,FS_ERROR_FLAG_ALL);
  if(!ended||close!=FS_STATUS_OK||bytes!=10061||(crc^0xffffffffu)!=expected){
    OSReport("CEMU_SD_REMOUNT_CONTENT_FAIL bytes=%u crc=%08x close=%d eof=%u\n",bytes,crc^0xffffffffu,static_cast<int>(close),static_cast<unsigned>(ended));return false;
  }
  return true;
}
bool unmount()
{
  if(FSUnmount(&client,&cmd,target,FS_ERROR_FLAG_ALL)!=FS_STATUS_OK)return false;
  mounted=false;return true;
}
bool absent()
{
  FSFileHandle file{};
  const auto rc=FSOpenFile(&client,&cmd,sample,"r",&file,FS_ERROR_FLAG_ALL);
  if(rc==FS_STATUS_OK){(void)FSCloseFile(&client,&cmd,file,FS_ERROR_FLAG_ALL);return false;}
  return rc==FS_STATUS_NOT_FOUND;
}
bool gate()
{
  if(!mount()||!read_sample())return false;
  OSReport("CEMU_SD_REMOUNT_FIRST bytes=10061 crc=d764e49b\n");
  const auto wrong=FSUnmount(&client,&cmd,"/vol/external99",FS_ERROR_FLAG_ALL);
  if(wrong>=FS_STATUS_OK||!read_sample())return false;
  OSReport("CEMU_SD_REMOUNT_WRONG_TARGET rejected=1 mount_intact=1\n");
  if(!unmount()||!absent())return false;
  OSReport("CEMU_SD_REMOUNT_ABSENT actual_open_not_found=1\n");
  if(FSUnmount(&client,&cmd,target,FS_ERROR_FLAG_ALL)!=FS_STATUS_NOT_FOUND||!absent())return false;
  OSReport("CEMU_SD_REMOUNT_REPEAT actual_not_found=1\n");
  if(!mount()||!read_sample())return false;
  OSReport("CEMU_SD_REMOUNT_SECOND bytes=10061 crc=d764e49b\n");
  if(!unmount()||!absent())return false;
  OSReport("CEMU_SD_REMOUNT_FINAL actual_open_not_found=1\n");
  return true;
}
}
int main()
{
  WHBProcInit();FSInit();FSInitCmdBlock(&cmd);
  bool ok=false;
  if(FSAddClient(&client,FS_ERROR_FLAG_ALL)==FS_STATUS_OK){
    ok=gate();
    if(mounted){(void)unmount();ok=false;}
    if(FSDelClient(&client,FS_ERROR_FLAG_ALL)!=FS_STATUS_OK)ok=false;
  }
  OSReport("CEMU_SD_REMOUNT_%s rc=%d\n",ok?"PASS":"FAIL",ok?0:1);
  WHBProcStopRunning();(void)WHBProcIsRunning();WHBProcShutdown();
  return ok?0:1;
}
