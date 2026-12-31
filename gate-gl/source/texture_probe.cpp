// SPDX-License-Identifier: GPL-2.0-or-later
#include "texture_probe.hpp"
#include "texture_platform.hpp"
#include "real_shader_platform.hpp"
#include "rendering/MatrixGL.h"
#include "shader_platform.hpp"
#include <algorithm>
#include <cstdint>
#include <cstring>
#include <cstdlib>

namespace kodi_texture_probe {
namespace {
constexpr int W=32,H=32;
using Color=std::array<unsigned char,4>;
// Mantiene il fixture storico, con ultimo pixel identico nelle due righe.

constexpr std::array<Color,6> rgba{{
  {{31,13,7,255}},{{96,160,224,255}},{{220,90,30,255}},
  {{200,20,90,255}},{{50,210,110,255}},{{220,90,30,255}}
}};
// Fixture aggiuntivo: il bordo della seconda riga deve differire.
constexpr std::array<Color,6> distinctRgba{{
  {{31,13,7,255}},{{96,160,224,255}},{{220,90,30,255}},
  {{200,20,90,255}},{{50,210,110,255}},{{30,180,210,255}}
}};
bool matching(const Color& actual,const Color& want) {
  for(unsigned i=0;i<4;i++)if(std::abs(int(actual[i])-int(want[i]))>3)return false;
  return true;
}
Color bgra(const Color& rgbaColor){return {rgbaColor[2],rgbaColor[1],rgbaColor[0],rgbaColor[3]};}
GLuint boundTexture() {
  GLint id=0;glGetIntegerv(GL_TEXTURE_BINDING_2D,&id);return id>0?static_cast<GLuint>(id):0;
}
}
static Result RunImpl(GLuint fbo,const std::array<Color,6>& colors,bool padded) {
  Result result;
  CGraphicContext context;
  kodi_real_shader_platform::Inputs inputs(context,H);
  CGLShader solid("gl_shader_vert_default.glsl","gl_shader_frag_default.glsl","");
  CGLShader textured("gl_shader_frag_texture.glsl","");
  kodi_texture_platform::Scope scope(context,solid,textured);
  const unsigned beforeErrors=kodi_shader_platform::ErrorCount();
  bool ok=solid.CompileAndLink()&&textured.CompileAndLink()&&solid.OK()&&textured.OK();
  GLuint vao=0;glGenVertexArrays(1,&vao);glBindVertexArray(vao);
  ok=vao!=0&&ok;
  glBindFramebuffer(GL_FRAMEBUFFER,fbo);glViewport(0,0,W,H);
  glDisable(GL_SCISSOR_TEST);glDisable(GL_BLEND);glDisable(GL_DEPTH_TEST);glDisable(GL_CULL_FACE);
  glClearColor(.1f,.2f,.3f,.4f);glClear(GL_COLOR_BUFFER_BIT);
  ok=glCheckFramebufferStatus(GL_FRAMEBUFFER)==GL_FRAMEBUFFER_COMPLETE&&ok;
  glMatrixProject.Clear();glMatrixModview.Clear();
  glMatrixProject->LoadIdentity();glMatrixModview->LoadIdentity();
  glMatrixProject.Load();glMatrixModview.Load();

  std::array<unsigned char,32> source{};
  source.fill(0x5a); // padding di ingresso da non trattare come pixel
  for(unsigned y=0;y<2;y++)for(unsigned x=0;x<3;x++) {
    auto c=bgra(colors[y*3+x]);
    std::copy(c.begin(),c.end(),source.begin()+y*16+x*4);
  }
  const auto saved=source;
  auto texture=CTexture::CreateTexture();
  texture->SetScalingMethod(TEXTURE_SCALING::NEAREST);
  texture->SetCacheMemory(true);
  ok=texture->LoadFromMemory(3,2,16,XB_FMT_A8R8G8B8,true,source.data())&&ok;
  result.width=texture->GetTextureWidth();result.height=texture->GetTextureHeight();result.pitch=texture->GetPitch();
  const auto* pixels=texture->GetPixels();
  result.aligned=pixels&&(reinterpret_cast<std::uintptr_t>(pixels)&31u)==0;
  result.padding=pixels&&result.width==16&&result.height==2&&result.pitch==64
    &&texture->GetWidth()==3&&texture->GetHeight()==2&&texture->GetOriginalWidth()==3
    &&texture->GetOriginalHeight()==2&&texture->HasAlpha()&&texture->GetRows()==2;
  if(result.padding)for(unsigned y=0;y<2;y++)for(unsigned x=0;x<16;x++){
    auto want=bgra(colors[y*3+std::min(x,2u)]);
    result.padding=std::memcmp(pixels+y*64+x*4,want.data(),4)==0&&result.padding;
  }
  result.sourceUnchanged=source==saved;
  if(ok&&result.aligned&&result.padding&&result.sourceUnchanged) {
    texture->LoadToGPU();texture->BindToUnit(0);
    const GLuint id=boundTexture();
    result.retained=id&&glIsTexture(id)==GL_TRUE&&texture->GetPixels()==pixels;
    texture->SetCacheMemory(false);
    texture->LoadToGPU();texture->BindToUnit(0);
    result.released=texture->GetPixels()==nullptr;
    result.reused=id&&boundTexture()==id&&glIsTexture(id)==GL_TRUE;
    const CRect uv(0,0,padded?1.f:3.f/16.f,1.f);
    // Corpo DrawQuad originale: selezione shader, attributi, VBO/IBO,
    // tint/alpha e draw GL reali. Nessun CGUITexture base fittizio.
    kodi_texture_platform::DrawQuadOriginalBody(CRect(-.75f,-.75f,.75f,.75f),0xffffffff,texture.get(),&uv);
    kodi_texture_platform::DrawQuadOriginalBody(CRect(-1.f,-1.f,-.75f,-.75f),0xff00ff00,nullptr,nullptr);
    glFinish();
    for(auto& sample:result.samples)glReadPixels(sample.x,sample.y,1,1,GL_RGBA,GL_UNSIGNED_BYTE,sample.got.data());
    texture.reset();
    result.deferred=kodi_texture_platform::PendingReleases()==1&&glIsTexture(id)==GL_TRUE;
    kodi_texture_platform::FlushReleases();
    result.flushed=kodi_texture_platform::PendingReleases()==0&&glIsTexture(id)==GL_FALSE;
  } else {
    ok=false;texture.reset();kodi_texture_platform::FlushReleases();
  }
  const GLuint sp=solid.ProgramHandle(),tp=textured.ProgramHandle();
  solid.Free();textured.Free();
  result.freed=sp&&tp&&!solid.OK()&&!textured.OK()&&glIsProgram(sp)==GL_FALSE&&glIsProgram(tp)==GL_FALSE;
  glBindVertexArray(0);glDeleteVertexArrays(1,&vao);
  glDisable(GL_BLEND);
  bool pixelOK=true;
  for(unsigned i=0;i<colors.size();i++)pixelOK=matching(result.samples[i].got,padded?colors[(i/3)*3+2]:colors[i])&&pixelOK;
  pixelOK=matching(result.samples[6].got,{0,255,0,255})&&matching(result.samples[7].got,{26,51,77,102})&&pixelOK;
  kodi_shader_platform::VerifyGLState();
  result.pass=ok&&result.aligned&&result.padding&&result.sourceUnchanged&&result.retained&&result.released&&result.reused
      &&result.deferred&&result.flushed&&result.freed&&pixelOK&&kodi_texture_platform::ShaderOK()
      &&kodi_shader_platform::ErrorCount()==beforeErrors;
  return result;
}
Result Run(GLuint fbo){return RunImpl(fbo,rgba,false);}
Result RunDistinctEdge(GLuint fbo){return RunImpl(fbo,distinctRgba,true);}
}
