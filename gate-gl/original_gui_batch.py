#!/usr/bin/env python3
"""Stage CGUITextureGL batch originale con CTextureArray/Map originali, senza loader finto."""
import hashlib
from pathlib import Path
import subprocess
import sys
PIN="a3a448d26b8d560a65655dab2cd122994dc4e146"
BLOBS={
 "xbmc/guilib/TextureManager.h":"ef3128e360f41fc2c82d25fbd2c7c72487ea1901",
 "xbmc/guilib/TextureManager.cpp":"ae002d0f3544106518fdcc60330745131bd7c35d",
 "xbmc/guilib/GUITexture.h":"c34dedc259de58126a4b80fc1cdc6483a85b9a35",
 "xbmc/guilib/GUITexture.cpp":"7f2f51dbbc694aff25a1d1648301a28411b558e2",
 "xbmc/guilib/GUITextureGL.h":"4acba1eb6dedfa8d25006fd9e441096c47258cef",
 "xbmc/guilib/GUITextureGL.cpp":"6e46aa700a4c958111e8ae98a2f15ebfd5835f95",
 "xbmc/guilib/guiinfo/GUIInfoColor.h":"a71104787d641ddc73dbd52b5dabafe9d0f8ae3f",
 "xbmc/utils/MathUtils.h":"2b1dbcc51fc6b0cf5df6c2294612a8007c3ec4b0",
 "xbmc/windowing/GraphicContext.cpp":"e3300e925c5390e317bca9151c30551a3530379b"
}
def edit(data,old,new,count=1):
    old,new=old.encode(),new.encode()
    if data.count(old)!=count:raise ValueError("Ancora inattesa "+old.decode()[:100])
    return data.replace(old,new)
def excerpt(raw,path,includes,ranges):
    lines=raw.splitlines(keepends=True)
    data=b"".join(lines[:7])+b"\n"+includes.encode()+b"\n"
    for a,b in ranges:data+=('#line '+str(a)+' "'+path+'"\n').encode()+b"".join(lines[a-1:b])+b"\n"
    return data
def adapt(path,raw):
    if hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()!=BLOBS[path]:
        raise ValueError("Blob originale inatteso "+path)
    if path=="xbmc/guilib/TextureManager.h":
        # Dichiarazioni originali CTextureArray e CTextureMap, non CGUITextureManager.
        return excerpt(raw,path,'#pragma once\n#include <memory>\n#include <vector>\n#include <string>\n#include <cstdint>\nclass CTexture;',((29,87),))
    if path=="xbmc/guilib/TextureManager.cpp":
        data=excerpt(raw,path,'#include "guilib/TextureManager.h"\n#include "texture_platform.hpp"\n#include <cassert>\n#include <mutex>\n#include <utility>',((51,165),(175,213)))
        data=edit(data,"  m_width = width;\n  m_height = height;\n  m_loops = loops;","  (void)texCoordsArePixels; // parametro originale inutilizzato\n  m_width = width;\n  m_height = height;\n  m_loops = loops;")
        return edit(data,"CServiceBroker::GetWinSystem()->GetGfxContext()","kodi_texture_platform::Context()")
    if path=="xbmc/guilib/GUITexture.cpp":
        data=excerpt(raw,path,'#include "guilib/GUITexture.h"\n#include "texture_platform.hpp"\n#include "utils/MathUtils.h"\n#include <stdexcept>',((19,129),(166,304),(379,472),(553,565),(576,677),(702,714)))
        return edit(data,"CServiceBroker::GetWinSystem()->GetGfxContext()","kodi_texture_platform::Context()",17)
    if path=="xbmc/utils/MathUtils.h":
        # devkitPPC/WUT definisce __WIIU__: selezionare il ramo C originale,
        # anche quando GCC non espone gli alias PowerPC attesi da Kodi.
        return edit(raw,"#if defined(__aarch64__) ||", "#if defined(__WIIU__) || defined(__aarch64__) ||")
    if path=="xbmc/windowing/GraphicContext.cpp":
        data=excerpt(raw,path,'#include "texture_platform.hpp"',((783,788),))
        return edit(data,"GetResInfo().fPixelRatio","kodi_texture_platform::RenderResolution(*this).fPixelRatio")
    if path=="xbmc/guilib/guiinfo/GUIInfoColor.h":
        return edit(raw,'#include "guilib/GUIListItem.h"\n','// Il tipo e\' gia\' forward-declared; non usato da questo gate.\n')
    if path=="xbmc/guilib/GUITextureGL.h":
        data=edit(raw,"class CRenderSystemGL;\n","")
        data=edit(data,"  CRenderSystemGL *m_renderSystem;\n","  // Selettore nativo esplicito, non CRenderSystemGL fittizio.\n")
        return edit(data,"private:\n","#ifdef KODI_GUI_BATCH_GATE\npublic:\n  size_t GateVertexCount() const { return m_packedVertices.size(); }\n  const std::vector<GLushort>& GateIndices() const { return m_idx; }\n#endif\nprivate:\n")
    if path=="xbmc/guilib/GUITextureGL.cpp":
        # Register/Create/Clone/Begin/Draw/End originali; DrawQuad continua
        # a invocare lo stesso corpo originale gia' verificato nel gate texture.
        data=excerpt(raw,path,'#include "guilib/GUITextureGL.h"\n#include "texture_platform.hpp"\n#include "utils/GLUtils.h"\n#include <cstddef>',((23,253),))
        data=edit(data,"  m_renderSystem = dynamic_cast<CRenderSystemGL*>(CServiceBroker::GetRenderSystem());\n","")
        for name,count in (("EnableShader",4),("ShaderGetPos",1),("ShaderGetCoord0",1),("ShaderGetCoord1",1),("ShaderGetUniCol",1),("DisableShader",1)):
            data=edit(data,"m_renderSystem->"+name,"kodi_texture_platform::"+name,count)
        for old,new in (("SM_MULTI_BLENDCOLOR","MULTI_BLENDCOLOR"),("SM_MULTI","MULTI"),("SM_TEXTURE_NOBLEND","TEXTURE_NOBLEND"),("SM_TEXTURE","TEXTURE")):
            data=edit(data,"ShaderMethodGL::"+old,"kodi_texture_platform::ShaderMode::"+new)
        data=edit(data,"sizeof(ushort)","sizeof(GLushort)")
        # I due campi diffuse non valorizzati nel percorso senza diffuse;
        # inizializzazione stretta per evitare valori indeterminati nel VBO.
        data=edit(data,"PackedVertex vertices[4];","PackedVertex vertices[4]{};")
        data+=b"\nvoid CGUITextureGL::DrawQuad(const CRect& rect,UTILS::COLOR::Color color,CTexture* texture,const CRect* uv)\n{\n  kodi_texture_platform::DrawQuadOriginalBody(rect,color,texture,uv);\n}\n"
        return data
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
    print("KODI_GUI_BATCH_ORIGINAL_STAGE_PASS (confini espliciti)")
if __name__=="__main__":
    if len(sys.argv)!=5:raise SystemExit("Uso: original_gui_batch.py KODI OUT ORIGINAL_SHA STAGED_SHA")
    stage(*(Path(x) for x in sys.argv[1:]))
