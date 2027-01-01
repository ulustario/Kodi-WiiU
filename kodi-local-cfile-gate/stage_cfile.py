#!/usr/bin/env python3
"""Stage exact Kodi CFile bodies with explicitly bounded local-only diagnostic Open."""
from pathlib import Path
import argparse,hashlib,subprocess
p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('stage',type=Path);a=p.parse_args()
src=a.source.resolve();out=a.stage.resolve()
pin='a3a448d26b8d560a65655dab2cd122994dc4e146'
assert subprocess.check_output(['git','-c','safe.directory='+str(src),'-C',src,'rev-parse','HEAD'],text=True).strip()==pin
assert out.is_dir()
paths={}
def load(name):
    rel='xbmc/'+name;b=(src/rel).read_bytes();blob=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
    assert subprocess.check_output(['git','-c','safe.directory='+str(src),'-C',src,'ls-tree','HEAD','--',rel],text=True).split()[2]==blob
    paths[rel]=blob;return b.decode()
def exact(s,start,end):
    i=s.index(start);return s[i:s.index(end,i)]
def replace(s,x,y):
    assert s.count(x)==1,(x,s.count(x));return s.replace(x,y)
notice='/* Copyright (C) Team Kodi; SPDX-License-Identifier: GPL-2.0-or-later */\n'
f=load('filesystem/File.cpp')
open_body=exact(f,'bool CFile::Open(const CURL& file, const unsigned int flags)','bool CFile::ShouldUseStreamBuffer')
open_body=replace(open_body,'{\n  if (m_pFile)','''{
  // Diagnostic profile requires a structured, local-only, bounded fixture.
  // Cache, stream buffer, redirect, remote credentials and URI substitution
  // are intentionally unavailable, not supplied by fake service objects.
  constexpr unsigned supported = READ_TRUNCATED | READ_NO_CACHE | READ_NO_BUFFER;
  if (!KodiLocalVfsProfile::Allowed(file) || (flags & ~supported))
  { errno = ENOTSUP; return false; }
  if (m_pFile)''')
open_body=replace(open_body,exact(open_body,'    if ((flags & READ_REOPEN) == 0)','  m_flags = flags;'),'''    CLog::Log(LOGERROR, "File::Open - already open: {}", file.GetFileName());
    return false;
  }

''')
open_body=replace(open_body,'  m_flags = flags;','  m_flags = flags | READ_NO_CACHE | READ_NO_BUFFER;')
open_body=replace(open_body,exact(open_body,'    bool bPathInCache;','    m_pFile.reset(CFileFactory::CreateLoader(url));'),'''    CURL url(file);

''')
open_body=replace(open_body,exact(open_body,'    CURL authUrl(url);','    try\n    {'),'''    CURL authUrl(url);

''')
open_body=replace(open_body,'      if (!m_pFile->Open(authUrl))\n        return false;','''      if (!m_pFile->Open(authUrl))
      {
        m_pFile.reset();
        return false;
      }
      // Uncached read of an owned fixture, not a general media file.
      const auto length = m_pFile->GetLength();
      if (length < 0 || length > 1024 * 1024)
      {
        Close();
        errno = EFBIG;
        return false;
      }''',)
open_body=replace(open_body,exact(open_body,'    catch (CRedirectException *pRedirectEx)','    catch (...)'),'''    catch (CRedirectException *pRedirectEx)
    {
      // No redirect in the local diagnostic domain. Release ownership.
      if (pRedirectEx)
      {
        std::unique_ptr<CURL> newUrl(pRedirectEx->m_pNewUrl);
        std::unique_ptr<IFile> newFile(pRedirectEx->m_pNewFileImp);
        delete pRedirectEx;
      }
      m_pFile.reset();
      errno = ENOTSUP;
      return false;
    }
''')
open_body=replace(open_body,'      CLog::Log(LOGERROR, "File::Open - unknown exception when opening {}", file.GetRedacted());','      m_pFile.reset();\n      CLog::Log(LOGERROR, "File::Open - unknown exception when opening {}", file.GetFileName());')
open_body=replace(open_body,exact(open_body,'    if (ShouldUseStreamBuffer(url))','    return true;'),'')
open_body=replace(open_body,'file.GetRedacted()','file.GetFileName()')
open_body=replace(open_body,'  CLog::Log(LOGERROR, "{} - Error opening {}", __FUNCTION__, file.GetFileName());','  m_pFile.reset();\n  CLog::Log(LOGERROR, "{} - Error opening {}", __FUNCTION__, file.GetFileName());')
c=notice+'''#ifndef KODI_WIIU_LOCAL_CFILE_TEST
#error "Only bounded diagnostic CFile"
#endif
#include "filesystem/File.h"
#include "filesystem/FileFactory.h"
#include "filesystem/IFile.h"
#include "commons/Exception.h"
#include "utils/BitstreamStats.h"
#include "kodi_clog_original.h"
#include "local_profile.h"
#include <cstring>
#include <cerrno>
using namespace XFILE;
'''
c+=exact(f,'CFile::CFile() = default;','//*********************************************************************************************\n\nbool CFile::Copy(')
c+=open_body
c+=exact(f,'int CFile::DetermineChunkSize','bool CFile::Exists(const std::string')
c+=exact(f,'int CFile::Stat(struct __stat64 *buffer)','int CFile::Stat(const std::string')
c+=exact(f,'ssize_t CFile::Read(void *lpBuf','ssize_t CFile::Write(')
c+=exact(f,'int CFile::IoControl','ssize_t CFile::LoadFile(const std::string')
load_body=exact(f,'ssize_t CFile::LoadFile(const CURL& file','double CFile::GetDownloadSpeed()')
load_body=replace(load_body,'static const size_t max_file_size = 0x7FFFFFFF;','static const size_t max_file_size = 2 * 1024 * 1024; // bounded diagnostic allocations')
c+=load_body
c+=exact(f,'double CFile::GetDownloadSpeed()','CFileStream::CFileStream(')
(out/'CFile-local.cpp').write_text(c)
(out/'BitstreamStats.cpp').write_text(load('utils/BitstreamStats.cpp'))
clock=load('utils/TimeUtils.cpp')
(out/'TimeUtils-host-clock.cpp').write_text(notice+'#include "utils/TimeUtils.h"\n'+exact(clock,'int64_t CurrentHostCounter(void)','unsigned int CTimeUtils::frameTime'))
(out/'Exception.cpp').write_text(replace(replace(load('commons/Exception.cpp'),'#include "utils/log.h"','#include "kodi_clog_original.h"'),'#include "Exception.h"','#include "commons/Exception.h"'))
files=('CFile-local.cpp','BitstreamStats.cpp','TimeUtils-host-clock.cpp','Exception.cpp')
(out/'cfile-source-proof.txt').write_text('source='+pin+'\n'+'\n'.join(f'{v} {k}' for k,v in paths.items())+'\n'+'\n'.join(f'{hashlib.sha256((out/k).read_bytes()).hexdigest()} staged/{k}' for k in files)+'\n')
print('KODI_LOCAL_CFILE_SOURCE_STAGE_PASS')
