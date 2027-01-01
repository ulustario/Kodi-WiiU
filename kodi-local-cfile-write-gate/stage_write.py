#!/usr/bin/env python3
"""Original CFile local mutator bodies, bounded fixture-only diagnostic."""
from pathlib import Path
import argparse,hashlib,subprocess
p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('stage',type=Path);a=p.parse_args()
src=a.source.resolve();out=a.stage.resolve()
pin='a3a448d26b8d560a65655dab2cd122994dc4e146';rel='xbmc/filesystem/File.cpp'
assert subprocess.check_output(['git','-c','safe.directory='+str(src),'-C',src,'rev-parse','HEAD'],text=True).strip()==pin
raw=(src/rel).read_bytes();blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
assert subprocess.check_output(['git','-c','safe.directory='+str(src),'-C',src,'ls-tree','HEAD','--',rel],text=True).split()[2]==blob
f=raw.decode()
assert (out/'CFile-local.cpp').is_file()
def exact(s,start,end):
    i=s.index(start);return s[i:s.index(end,i)]
def replace(s,x,y):
    assert s.count(x)==1,(x,s.count(x));return s.replace(x,y)
def logged(s):return s.replace('file.GetRedacted()','file.GetFileName()')
service=exact(f,'    CURL url = URIUtils::SubstitutePath(file);','    m_pFile.reset(CFileFactory::CreateLoader(url));')
header='''/* Copyright (C) Team Kodi; SPDX-License-Identifier: GPL-2.0-or-later */
#ifndef KODI_WIIU_LOCAL_CFILE_WRITE_TEST
#error "Only bounded diagnostic CFile write"
#endif
#include "filesystem/File.h"
#include "filesystem/FileFactory.h"
#include "filesystem/IFile.h"
#include "commons/Exception.h"
#include "kodi_clog_original.h"
#include "local_profile.h"
#include <cerrno>
using namespace XFILE;
namespace {
constexpr int64_t MaxFixtureSize=1024*1024;
}
'''
open_body=exact(f,'bool CFile::OpenForWrite(const CURL& file','int CFile::DetermineChunkSize')
open_body=replace(open_body,'{\n  try','''{
  if (!KodiLocalVfsProfile::Allowed(file))
  { errno = ENOTSUP; return false; }
  if (m_pFile) { errno = EBUSY; return false; }
  m_flags = READ_NO_CACHE | READ_NO_BUFFER;
  try''')
open_body=replace(open_body,service,'    CURL url(file);\n    CURL authUrl = url;\n\n')
open_body=replace(open_body,'    if (m_pFile && m_pFile->OpenForWrite(authUrl, bOverWrite))','''    if (!m_pFile)
      return false;
    // Refuse existing oversize or non-regular file even in overwrite mode,
    // before native open can truncate it. Fixture directory is owned by test.
    struct __stat64 st{};
    if (m_pFile->Stat(authUrl, &st) == 0)
    {
      if (!S_ISREG(st.st_mode) || st.st_size < 0 || st.st_size > MaxFixtureSize)
      { m_pFile.reset(); errno = EFBIG; return false; }
    }
    else if (errno != ENOENT)
    { m_pFile.reset(); return false; }
    if (m_pFile && m_pFile->OpenForWrite(authUrl, bOverWrite))''')
open_body=replace(open_body,"      // add this file to our directory cache (if it's stored)\n      g_directoryCache.AddFile(url.Get());\n",'')
open_body=replace(open_body,'    return false;\n  }\n  XBMCCOMMONS_HANDLE_UNCHECKED','    m_pFile.reset();\n    return false;\n  }\n  XBMCCOMMONS_HANDLE_UNCHECKED')
open_body=replace(open_body,'  CLog::Log(LOGERROR, "{} - Error opening {}"','  m_pFile.reset();\n  CLog::Log(LOGERROR, "{} - Error opening {}"')
exists=exact(f,'bool CFile::Exists(const CURL& file','int CFile::Stat(struct __stat64')
exists=replace(exists,exact(exists,'{\n  CURL url','    std::unique_ptr<IFile> pFile(CFileFactory::CreateLoader(url));'),'''{
  if (!KodiLocalVfsProfile::Allowed(file))
  { errno = ENOTSUP; return false; }
  // No cache service in this explicit local-only profile. The API's default
  // cache request is resolved by a genuine direct filesystem lookup.
  (void)bUseCache;
  CURL url(file);
  CURL authUrl = url;
  try
  {
''')
exists=replace(exists,exact(exists,'  catch (CRedirectException *pRedirectEx)','  catch (...)'),'''  catch (CRedirectException *pRedirectEx)
  {
    if (pRedirectEx)
    {
      std::unique_ptr<IFile> pImp(pRedirectEx->m_pNewFileImp);
      std::unique_ptr<CURL> pNewUrl(pRedirectEx->m_pNewUrl);
      delete pRedirectEx;
    }
    errno = ENOTSUP;
    return false;
  }
''')
write=exact(f,'ssize_t CFile::Write(const void* lpBuf','bool CFile::Delete(const std::string')
write=replace(write,'  try\n  {','''  const auto pos = m_pFile->GetPosition();
  // Check before adding to avoid overflow and before any real write.
  if (pos < 0 || pos > MaxFixtureSize || uiBufSize > static_cast<size_t>(MaxFixtureSize-pos))
  { errno = EFBIG; return -1; }
  try
  {''')
delete=exact(f,'bool CFile::Delete(const CURL& file','bool CFile::Rename(const std::string')
delete=replace(delete,'{\n  try','''{
  if (!KodiLocalVfsProfile::Allowed(file))
  { errno = ENOTSUP; return false; }
  try''')
delete=replace(delete,exact(delete,'    CURL url(URIUtils::SubstitutePath(file));','    std::unique_ptr<IFile> pFile(CFileFactory::CreateLoader(url));'),'    CURL url(file);\n    CURL authUrl = url;\n\n')
delete=replace(delete,'      g_directoryCache.ClearFile(url.Get());\n','')
rename=exact(f,'bool CFile::Rename(const CURL& file','bool CFile::SetHidden(const std::string')
rename=replace(rename,'{\n  try','''{
  if (!KodiLocalVfsProfile::Allowed(file) || !KodiLocalVfsProfile::Allowed(newFile))
  { errno = ENOTSUP; return false; }
  try''')
rename=replace(rename,exact(rename,'    CURL url(URIUtils::SubstitutePath(file));','    std::unique_ptr<IFile> pFile(CFileFactory::CreateLoader(url));'),'    CURL url(file);\n    CURL authUrl = url;\n    CURL authUrlNew(newFile);\n\n')
rename=replace(rename,'      g_directoryCache.ClearFile(url.Get());\n      g_directoryCache.AddFile(urlnew.Get());\n','')
# The exact upstream string overloads delegate to their CURL overload.
# Here only a native literal local path is accepted by Allowed(); do not
# masquerade as original general CURL parsing or special protocol resolution.
adapters=''
for start,end in (
    ('bool CFile::Open(const std::string& strFileName','bool CFile::Open(const CURL&'),
    ('bool CFile::OpenForWrite(const std::string& strFileName','bool CFile::OpenForWrite(const CURL&'),
    ('bool CFile::Exists(const std::string& strFileName','bool CFile::Exists(const CURL&'),
    ('bool CFile::Delete(const std::string& strFileName','bool CFile::Delete(const CURL&'),
    ('bool CFile::Rename(const std::string& strFileName','bool CFile::Rename(const CURL&'),
    ('ssize_t CFile::LoadFile(const std::string& filename','ssize_t CFile::LoadFile(const CURL&')):
    a=exact(f,start,end)
    if 'const CURL pathToUrl(strFileName);' in a:
        a=replace(a,'const CURL pathToUrl(strFileName);','CURL pathToUrl; pathToUrl.SetFileName(strFileName);')
    if 'const CURL pathToUrlNew(strNewFileName);' in a:
        a=replace(a,'const CURL pathToUrlNew(strNewFileName);','CURL pathToUrlNew; pathToUrlNew.SetFileName(strNewFileName);')
    if 'const CURL pathToUrl(filename);' in a:
        a=replace(a,'const CURL pathToUrl(filename);','CURL pathToUrl; pathToUrl.SetFileName(filename);')
    adapters+=a
body=header+logged(open_body)+logged(exists)+write+logged(delete)+logged(rename)+adapters
dst=out/'CFile-write-local.cpp';dst.write_text(body)
(out/'cfile-write-source-proof.txt').write_text('source='+pin+'\n'+blob+' '+rel+'\n'+hashlib.sha256(dst.read_bytes()).hexdigest()+' staged/'+dst.name+'\n')
print('KODI_LOCAL_CFILE_WRITE_SOURCE_PASS')
