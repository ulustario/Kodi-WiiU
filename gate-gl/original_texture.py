#!/usr/bin/env python3
"""Stage texture Kodi reali: CTexture (memoria), CGLTexture full TU, DrawQuad body."""
import hashlib
from pathlib import Path
import subprocess
import sys
from texture_edge_source import fix_clamp
PIN="a3a448d26b8d560a65655dab2cd122994dc4e146"
BLOBS={
 "xbmc/guilib/Texture.cpp":"cfc506d48c2ec003e7f8936e48870de71664fbc0",
 "xbmc/guilib/Texture.h":"5e32e60f8f8bbaaa9e6590369b5b07d081ca2000",
 "xbmc/guilib/TextureGL.cpp":"a2cf428b23a7d77243b8f27bd7ceaa7d82ab1d29",
 "xbmc/guilib/TextureGL.h":"58d219b6227c5c8da09d53f0517f7230c6de60a3",
 "xbmc/guilib/TextureFormats.h":"2aab71a947d12cebc6808b73bc9871519bec3512",
 "xbmc/platform/linux/MemUtils.cpp":"09dd22fa62ee2708475c85f00551bea40e2b7377",
 "xbmc/utils/MemUtils.h":"026690864fe3777880ae9aa0d7302178b143cb8a",
 "xbmc/guilib/GUITextureGL.cpp":"6e46aa700a4c958111e8ae98a2f15ebfd5835f95",
 "xbmc/utils/GLUtils.cpp":"6bd1ea4384fe34c1591ab96871db587d382e4c03",
 "xbmc/utils/GLUtils.h":"5c360300dde6ff5549718471b2a51ef44adc1034"
}
def edit(data,old,new,count=1):
    old,new=old.encode(),new.encode()
    if data.count(old)!=count:raise ValueError("Ancora inattesa: "+old.decode()[:100])
    return data.replace(old,new)
def excerpt(raw,path,includes,ranges):
    lines=raw.splitlines(keepends=True)
    data=b"".join(lines[:7])+b"\n"+includes.encode()+b"\n"
    for a,b in ranges:data+=('#line '+str(a)+' "'+path+'"\n').encode()+b"".join(lines[a-1:b])+b"\n"
    return data
def adapt(path,raw):
    if hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()!=BLOBS[path]:
        raise ValueError("Blob originale inatteso "+path)
    if path=="xbmc/guilib/Texture.cpp":
        data=excerpt(raw,path,'#pragma pack(push)\n#include "guilib/Texture.h"\n#pragma pack(pop)\n#include "utils/MemUtils.h"\n#include "texture_platform.hpp"\n#include <algorithm>\n#include <cstring>',((40,191),(357,495)))
        data=edit(data,"CServiceBroker::GetRenderSystem()->GetMinDXTPitch()","kodi_texture_platform::GetMinDXTPitch()")
        data=edit(data,"CServiceBroker::GetRenderSystem()->SupportsNPOT","kodi_texture_platform::SupportsNPOT")
        data=edit(data,"CServiceBroker::GetRenderSystem()->GetMaxTextureSize()","kodi_texture_platform::GetMaxTextureSize()",2)
        data=edit(data,'CLog::Log(LOGERROR, "{} - Could not allocate {} bytes. Out of memory.", __FUNCTION__, size);','kodi_texture_platform::ReportAllocationError(size);')
        # Il bordo di ciascuna riga deve provenire dalla stessa riga.
        return fix_clamp(data)
    if path=="xbmc/platform/linux/MemUtils.cpp":
        return excerpt(raw,path,'#include "utils/MemUtils.h"\n#include <cstdlib>\n#include <cerrno>\n#include <stdexcept>',((14,40),))+b"}\n}\n"
    if path=="xbmc/guilib/TextureGL.cpp":
        data=edit(raw,'#include "TextureGL.h"\n','#pragma pack(push)\n#include "TextureGL.h"\n#pragma pack(pop)\n')
        data=edit(data,'#include "ServiceBroker.h"\n#include "guilib/TextureManager.h"\n#include "rendering/RenderSystem.h"\n#include "settings/AdvancedSettings.h"\n#include "utils/GLUtils.h"\n#include "utils/MemUtils.h"\n#include "utils/log.h"\n',
          '#include "texture_platform.hpp"\n#include "utils/MemUtils.h"\n#include "shader_platform.hpp"\n')
        for name in ("GetRenderVersion","GetMaxTextureSize"):
            data=edit(data,"CServiceBroker::GetRenderSystem()->"+name,"kodi_texture_platform::"+name)
        data=edit(data,"CServiceBroker::GetGUI()->GetTextureManager().ReleaseHwTexture","kodi_texture_platform::ReleaseHwTexture")
        for axis in ("height","width"):
            data=edit(data,'CLog::Log(LOGERROR,\n              "GL: Image '+axis+' {} too big to fit into single texture unit, truncating to {}",\n              m_texture'+axis.title()+', maxSize);',
                'kodi_texture_platform::ReportTruncation("'+axis+'",m_texture'+axis.title()+',maxSize);')
        # Compatibilita' stretta GL_BGRA/UBYTE gia' dimostrata sul backend GX2GL.
        data=edit(data,"glTexImage2D(GL_TEXTURE_2D, 0, numcomponents,","glTexImage2D(GL_TEXTURE_2D, 0, numcomponents == GL_RGBA && format == GL_BGRA ? GL_RGBA8 : numcomponents,")
        # GX2GL espone GL core 3.3, non GL_GENERATE_MIPMAP legacy.
        # Se il ramo pre-3.0 venisse raggiunto, fallisce esplicitamente.
        data=edit(data,"glTexParameteri(GL_TEXTURE_2D, GL_GENERATE_MIPMAP, GL_TRUE);","kodi_texture_platform::RejectLegacyMipmap();")
        return edit(data,"VerifyGLState();","kodi_shader_platform::VerifyGLState();")
    if path=="xbmc/guilib/GUITextureGL.cpp":
        # Solo corpo DrawQuad originale, non la classe CGUITextureGL completa.
        data=excerpt(raw,path,'#include "texture_platform.hpp"\n#include "guilib/Texture.h"\n#include "shader_platform.hpp"\n#include "utils/GLUtils.h"\n#undef VerifyGLState\n#include <cstddef>',((255,361),))
        data=edit(data,"void CGUITextureGL::DrawQuad","void kodi_texture_platform::DrawQuadOriginalBody")
        data=edit(data,"  CRenderSystemGL *renderSystem = dynamic_cast<CRenderSystemGL*>(CServiceBroker::GetRenderSystem());\n","")
        for name in ("EnableShader","ShaderGetPos","ShaderGetCoord0","ShaderGetUniCol","DisableShader"):
            data=edit(data,"renderSystem->"+name,"kodi_texture_platform::"+name,2 if name=="EnableShader" else 1)
        data=edit(data,"ShaderMethodGL::SM_TEXTURE","kodi_texture_platform::ShaderMode::TEXTURE")
        data=edit(data,"ShaderMethodGL::SM_DEFAULT","kodi_texture_platform::ShaderMode::DEFAULT")
        return edit(data,"VerifyGLState();","kodi_shader_platform::VerifyGLState();")
    if path=="xbmc/utils/GLUtils.cpp":
        return excerpt(raw,path,'#include "utils/GLUtils.h"\n#include <stdexcept>',((295,311),))
    return raw
def stage(kodi,destination,original_manifest,staged_manifest):
    if subprocess.check_output(["git","-C",str(kodi),"rev-parse","HEAD"]).decode().strip()!=PIN:
        raise ValueError("Pin Kodi inatteso")
    original=[];staged=[]
    for path in BLOBS:
        raw=(kodi/path).read_bytes(); data=adapt(path,raw)
        original.append(hashlib.sha256(raw).hexdigest()+"  "+path+"\n")
        relative=path.removeprefix("xbmc/")
        target=destination/relative;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
        staged.append(hashlib.sha256(data).hexdigest()+"  "+relative+"\n")
    original_manifest.write_text("".join(original))
    staged_manifest.write_text("".join(staged))
    print("KODI_TEXTURE_ORIGINAL_STAGE_PASS (confini espliciti)")
if __name__=="__main__":
    if len(sys.argv)!=5:raise SystemExit("Uso: original_texture.py KODI OUT ORIGINAL_SHA STAGED_SHA")
    stage(*(Path(x) for x in sys.argv[1:]))
