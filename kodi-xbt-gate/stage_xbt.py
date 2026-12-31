#!/usr/bin/env python3
"""Stage del lettore XBT v2 originale Kodi con confini file/offset sicuri su WUT."""
import hashlib
from pathlib import Path
import subprocess
import sys
PIN="a3a448d26b8d560a65655dab2cd122994dc4e146"
BLOBS={
  "xbmc/guilib/XBTF.h": "588ba6234decef242ff5f31dda023fbe5a9ee05d",
  "xbmc/guilib/XBTF.cpp": "fb89c97889be6606d9582c280663d8db70a734dd",
  "xbmc/guilib/XBTFReader.h": "cfe9976f53dce26713477e142112f0801c2f159f",
  "xbmc/guilib/XBTFReader.cpp": "6d74f46b0d870eb791ffabf17cfea3dc1595e4b6",
  "xbmc/guilib/TextureFormats.h": "2aab71a947d12cebc6808b73bc9871519bec3512",
  "xbmc/utils/EndianSwap.h": "0b02689e0189bf97b5720849acb71134f3d7b903"
}
def exact(data,old,new):
    o=old.encode();n=new.encode()
    if data.count(o)!=1:raise ValueError("Ancora inattesa: "+old[:100])
    return data.replace(o,n,1)
def adapt(path,raw):
    if hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()!=BLOBS[path]:
        raise ValueError("Blob Kodi inatteso: "+path)
    data=raw
    if path=="xbmc/guilib/XBTFReader.h":
        data=exact(data,"#include <memory>\n","#include <cstdio>\n#include <memory>\n")
        data=exact(data,"  FILE* m_file = nullptr;","  FILE* m_file = nullptr;\n  uint64_t m_fileSize = 0;\n  uint64_t m_headerSize = 0;")
    if path=="xbmc/guilib/XBTFReader.cpp":
        data=exact(data,"#include <sys/stat.h>\n","#include <sys/stat.h>\n#include <limits>\n")
        data=exact(data,"bool CXBTFReader::Open(const std::string& path)\n{\n","bool CXBTFReader::Open(const std::string& path)\n{\n  Close(); // Non lasciare il bundle precedente dopo un errore.\n")
        data=exact(data,"  if (m_file == nullptr)\n    return false;\n\n  // read the magic word", """  if (m_file == nullptr)
  {
    Close();
    return false;
  }

  // Ogni errore di parsing chiude il vero handle, senza cache parziale.
  struct OpenGuard
  {
    CXBTFReader& reader;
    bool committed = false;
    ~OpenGuard() { if (!committed) reader.Close(); }
  } guard{*this};
  // ftell/fseek espongono il range reale dello stdio, anche su WUT 32 bit.
  if (fseek(m_file, 0, SEEK_END) != 0)
    return false;
  const long length = ftell(m_file);
  if (length < 0 || fseek(m_file, 0, SEEK_SET) != 0)
    return false;
  m_fileSize = static_cast<uint64_t>(length);

  // read the magic word""")
        data=exact(data,"  if (!ReadUInt32(m_file, nofFiles))\n    return false;","  if (!ReadUInt32(m_file, nofFiles))\n    return false;\n  const uint64_t fixedHeader = XBTF_MAGIC.size() + XBTF_VERSION.size() + sizeof(uint32_t);\n  const uint64_t fixedFileHeader = CXBTFFile::MaximumPathLength + 2 * sizeof(uint32_t);\n  if (m_fileSize < fixedHeader || nofFiles > (m_fileSize - fixedHeader) / fixedFileHeader)\n    return false;")
        data=exact(data,"    xbtfFile.SetPath(path);","    xbtfFile.SetPath(path);\n    if (m_files.find(xbtfFile.GetPath()) != m_files.end())\n      return false;")
        data=exact(data,"    if (!ReadUInt32(m_file, nofFrames))\n      return false;","    if (!ReadUInt32(m_file, nofFrames))\n      return false;\n    const long frameStart = ftell(m_file);\n    const CXBTFFrame frameHeader;\n    if (frameStart < 0 || static_cast<uint64_t>(frameStart) > m_fileSize ||\n        nofFrames > (m_fileSize - static_cast<uint64_t>(frameStart)) / frameHeader.GetHeaderSize())\n      return false;")
        data=exact(data,"  uint64_t pos = static_cast<uint64_t>(ftell(m_file));\n  if (pos != GetHeaderSize())\n    return false;\n\n  return true;","""  const long pos = ftell(m_file);
  if (pos < 0 || static_cast<uint64_t>(pos) != GetHeaderSize())
    return false;
  m_headerSize = static_cast<uint64_t>(pos);
  if (m_headerSize > m_fileSize)
    return false;

  // Gli offset del formato sono uint64 little-endian. Rifiutare i
  // valori non rappresentabili e le estensioni oltre il file reale.
  for (const auto& entry : m_files)
  {
    for (const auto& frame : entry.second.GetFrames())
    {
      if (!frame.GetWidth() || !frame.GetHeight() || !frame.GetPackedSize() ||
          !frame.GetUnpackedSize() || frame.GetPackedSize() > std::numeric_limits<size_t>::max() ||
          frame.GetUnpackedSize() > std::numeric_limits<size_t>::max() ||
          frame.GetOffset() < m_headerSize || frame.GetOffset() > m_fileSize ||
          frame.GetPackedSize() > m_fileSize - frame.GetOffset())
        return false;
    }
  }

  guard.committed = true;
  return true;""")
        data=exact(data,"  m_path.clear();\n  m_files.clear();","  m_path.clear();\n  m_files.clear();\n  m_fileSize = m_headerSize = 0;")
        data=exact(data,"  if (m_file == nullptr)\n    return false;\n\n#if defined(TARGET_DARWIN) || defined(TARGET_FREEBSD)","""  if (m_file == nullptr || buffer == nullptr || !frame.GetPackedSize() ||
      frame.GetPackedSize() > std::numeric_limits<size_t>::max() ||
      frame.GetOffset() < m_headerSize || frame.GetOffset() > m_fileSize ||
      frame.GetPackedSize() > m_fileSize - frame.GetOffset())
    return false;

#if defined(__WIIU__)
  if (frame.GetOffset() > static_cast<uint64_t>(std::numeric_limits<long>::max()) ||
      fseek(m_file, static_cast<long>(frame.GetOffset()), SEEK_SET) != 0)
#elif defined(TARGET_DARWIN) || defined(TARGET_FREEBSD)""")
    return data
def manifest(data,path):return hashlib.sha256(data).hexdigest()+"  "+path+"\n"
def main(root,stage,output):
    if subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()!=PIN:
        raise ValueError("Pin Kodi inatteso")
    original=[];staged=[]
    for path in BLOBS:
        raw=(root/path).read_bytes();new=adapt(path,raw);rel=path.removeprefix("xbmc/")
        p=stage/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(new)
        original.append(manifest(raw,path));staged.append(manifest(new,rel))
    (output/"original-xbt.sha256").write_text("".join(original))
    (output/"staged-xbt.sha256").write_text("".join(staged))
    print("KODI_XBT_ORIGINAL_STAGE_PASS (originale + limiti stdio)")
if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))
