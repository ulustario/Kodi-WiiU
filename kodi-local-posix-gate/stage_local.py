#!/usr/bin/env python3
from pathlib import Path
import argparse,hashlib,subprocess,shutil
parser=argparse.ArgumentParser()
parser.add_argument('source',type=Path);parser.add_argument('stage',type=Path)
args=parser.parse_args();SRC=args.source.resolve();OUT=args.stage.resolve()
PIN='a3a448d26b8d560a65655dab2cd122994dc4e146'
assert subprocess.check_output(['git','-c','safe.directory='+str(SRC),'-C',SRC,'rev-parse','HEAD'],text=True).strip()==PIN
OUT.mkdir(parents=True,exist_ok=True)
paths={}
def load(name):
 p='xbmc/'+name;data=(SRC/p).read_bytes();blob=hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
 assert subprocess.check_output(['git','-c','safe.directory='+str(SRC),'-C',SRC,'ls-tree','HEAD','--',p],text=True).split()[2]==blob
 paths[p]=blob;return data.decode()
def replace(s,a,b):
 assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
def exact(s,start,end):
 i=s.index(start);return s[i:s.index(end,i)]
notice='/*\n * Copyright (C) Team Kodi\n * SPDX-License-Identifier: GPL-2.0-or-later\n * Selected original source bodies from the pinned Kodi commit.\n */\n'
platform=load('platform/posix/PlatformDefs.h')
platform=replace(platform,'#else\n#include <sys/sysinfo.h>','#elif !defined(TARGET_WIIU)\n#include <sys/sysinfo.h>')
platform=replace(platform,'#if defined(TARGET_DARWIN) || defined(TARGET_FREEBSD)','#if defined(TARGET_WIIU)\n  #define stat64 stat\n  #define __stat64 stat\n  #define fstat64 fstat\n  static_assert(sizeof(off_t)==8 && sizeof(((struct stat*)nullptr)->st_size)==8, "Wii U native ABI");\n#elif defined(TARGET_DARWIN) || defined(TARGET_FREEBSD)')
(OUT/'PlatformDefs.h').write_text(platform)
pos=load('platform/posix/filesystem/PosixFile.cpp')
pos=replace(pos,'#include "filesystem/File.h"','#if !defined(KODI_WIIU_LOCAL_VFS_TEST)\n#include "filesystem/File.h"\n#endif')
pos=replace(pos,'#include "utils/log.h"','#include "kodi_clog_original.h"\n#include "local_profile.h"')
pos=replace(pos,'  std::string filename(url.GetFileName());','  if (!KodiLocalVfsProfile::Allowed(url))\n    return {};\n  std::string filename(url.GetFileName());')
# Read/seek/write retain genuine original POSIX methods. Guard FSA32 before any call.
pos=replace(pos,'  const off_t filePosOffT = (off_t) iFilePosition;','''#if defined(KODI_WIIU_LOCAL_VFS_TEST)
  if (iWhence != SEEK_SET && iWhence != SEEK_CUR && iWhence != SEEK_END)
  { errno = EINVAL; return -1; }
  int64_t base = 0;
  if (iWhence == SEEK_CUR)
    base = lseek(m_fd, 0, SEEK_CUR);
  else if (iWhence == SEEK_END)
  {
    struct stat st{};
    if (fstat(m_fd, &st) != 0) return -1;
    base = st.st_size;
  }
  if (!KodiLocalVfsProfile::FitsFsa(base, iFilePosition))
  { errno = EINVAL; return -1; }
#endif
  const off_t filePosOffT = (off_t) iFilePosition;''')
pos=replace(pos,'  const off_t sizeOffT = (off_t) size;','''#if defined(KODI_WIIU_LOCAL_VFS_TEST)
  // WUT ftruncate cursor-cache semantics are separately unresolved.
  (void)size;
  errno = ENOTSUP;
  return -1;
#else
  const off_t sizeOffT = (off_t) size;''')
pos=replace(pos,'  return ftruncate(m_fd, sizeOffT);\n}', '  return ftruncate(m_fd, sizeOffT);\n#endif\n}')
pos=replace(pos,'  const ssize_t res = write(m_fd, lpBuf, uiBufSize);','''#if defined(KODI_WIIU_LOCAL_VFS_TEST)
  const auto current = lseek(m_fd, 0, SEEK_CUR);
  if (!KodiLocalVfsProfile::FitsFsa(current, static_cast<int64_t>(uiBufSize)))
  { errno = EINVAL; return -1; }
#endif
  const ssize_t res = write(m_fd, lpBuf, uiBufSize);''')
pos=replace(pos,'  if (request == IOCTRL_NATIVE)\n  {','''  if (request == IOCTRL_NATIVE)
  {
#if defined(KODI_WIIU_LOCAL_VFS_TEST)
    (void)param;
    errno = ENOTSUP;
    return -1;
#else''')
pos=replace(pos,'    return ioctl(m_fd, ((SNativeIoControl*)param)->request, ((SNativeIoControl*)param)->param);','    return ioctl(m_fd, ((SNativeIoControl*)param)->request, ((SNativeIoControl*)param)->param);\n#endif')
# explicit cross-device unsupported; original successful rename unchanged.
pos=replace(pos,'  if (errno == EXDEV)\n  {','''  if (errno == EXDEV)
  {
#if defined(KODI_WIIU_LOCAL_VFS_TEST)
    return false;
#else''')
pos=replace(pos,'        XFILE::CFile::Delete(newName);\n    }','        XFILE::CFile::Delete(newName);\n    }\n#endif')
pos=pos.replace('#include "PosixFile.h"','#if !defined(KODI_WIIU_LOCAL_VFS_TEST)\n#error "Only bounded local diagnostic profile"\n#endif\n#include "PosixFile.h"',1)
(OUT/'PosixFile.cpp').write_text(pos)
fac=load('filesystem/FileFactory.cpp')
local=exact(fac,'  else if (url.IsProtocol("file") || url.GetProtocol().empty())\n  {','#elif defined(TARGET_WINDOWS)')
local=replace(local,'  else if','  if')
# exact original local branch, no other loader or broker linked.
(OUT/'FileFactory.cpp').write_text(notice+'#include "filesystem/FileFactory.h"\n#include "platform/posix/filesystem/PosixFile.h"\n#include "URL.h"\n#include "local_profile.h"\nusing namespace XFILE;\n'+exact(fac,'CFileFactory::CFileFactory() = default;','IFile* CFileFactory::CreateLoader(const std::string&')+'IFile* CFileFactory::CreateLoader(const CURL& url)\n{\n  if (!KodiLocalVfsProfile::Allowed(url)) return nullptr;\n'+local+'  return nullptr;\n}\n')
url=load('URL.cpp')
# force exact individual body boundaries to avoid pulling neighboring methods.
out=notice+'#include "URL.h"\n#include "utils/StringUtils.h"\n'+exact(url,'CURL::~CURL() = default;','void CURL::Reset()')+exact(url,'void CURL::SetFileName(','void CURL::SetOptions(')
for a in ('char CURL::GetDirectorySeparator() const','bool CURL::IsProtocolEqual('):
 i=url.index(a);j=url.index('\n}',i)+2;out+=url[i:j]+'\n'
out=out.replace('#include "URL.h"','#include "URL.h"\n#include <charconv>\n#include <iterator>\n#include <fmt/format.h>')+exact(url,'std::string CURL::Decode(','bool CURL::IsProtocolEqual(')
(OUT/'URL-local.cpp').write_text(out)
uo=load('utils/UrlOptions.cpp')
(OUT/'UrlOptions-lifetime.cpp').write_text(replace(uo,'#include "utils/log.h"','#include "kodi_clog_original.h"'))
s=load('utils/StringUtils.cpp')
strout=notice+'#include "utils/StringUtils.h"\n#include <algorithm>\n#include <cctype>\nnamespace {\n'+exact(s,'[[nodiscard]] constexpr char ToLowerAscii','/*!\n * Locale unaware version of toupper')+exact(s,'template<typename Str, typename Fn>','std::string StringUtils::ToUpper(')+'}\n'+exact(s,'void StringUtils::ToLower(std::string &str)','void StringUtils::ToLower(std::wstring &str)')+exact(s,'std::string& StringUtils::Trim(std::string &str)','std::string& StringUtils::Trim(std::string &str,')+exact(s,'// hack to check only first byte','std::string& StringUtils::TrimLeft(std::string &str,')+exact(s,'std::string& StringUtils::TrimRight(std::string &str)','std::string& StringUtils::TrimRight(std::string &str,')
strout+=exact(s,'std::vector<std::string> StringUtils::Split(const std::string& input, const std::string& delimiter','std::vector<std::string> StringUtils::Split(const std::string& input, const char delimiter')
(OUT/'StringUtils-local.cpp').write_text(strout)
for f in ('filesystem/IFile.cpp','utils/AliasShortcutUtils.cpp','utils/Variant.cpp'):
 v=load(f)
 if f=='utils/AliasShortcutUtils.cpp':v=replace(v,'#include "utils/log.h"','#include "kodi_clog_original.h"')
 (OUT/Path(f).name).write_text(v)
shutil.copyfile(Path(__file__).parent/'source/local_profile.h',OUT/'local_profile.h')
(OUT/'source-proof.txt').write_text('source='+PIN+'\n'+'\n'.join(f'{v} {k}' for k,v in paths.items())+'\n'+'\n'.join(f'{hashlib.sha256(f.read_bytes()).hexdigest()} staged/{f.name}' for f in sorted(OUT.iterdir()) if f.is_file() and f.name!='source-proof.txt')+'\n')
print('KODI_LOCAL_POSIX_SOURCE_STAGE_PASS')
