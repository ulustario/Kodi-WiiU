// SPDX-License-Identifier: GPL-2.0-or-later
#include "real_shader_probe.hpp"
#include "real_shader_platform.hpp"
#include "rendering/gl/GLShader.h"
#include "rendering/MatrixGL.h"
#include <array>
#include <cmath>
#include <cstddef>
#include <mutex>

namespace kodi_real_shader_probe {
namespace {
constexpr int W=32,H=32;
struct Vertex {float position[3],uv[2];};
bool near(float a,float b) {return std::isfinite(a)&&std::fabs(a-b)<0.001f;}
bool matching(const std::array<unsigned char,4>& got,const std::array<int,4>& expected) {
  for(unsigned i=0;i<4;i++)if(std::abs(int(got[i])-expected[i])>3)return false;
  return true;
}
bool glClean() {return glGetError()==GL_NO_ERROR;}
}
Result Run(GLuint fbo,GLuint texture) {
  Result result;
  CGraphicContext context;
  std::lock_guard<CGraphicContext> lock(context);
  kodi_real_shader_platform::Inputs inputs(context,H);
  CGLShader shader("gl_shader_frag_texture_noblend.glsl","");
  bool ok=shader.CompileAndLink()&&shader.OK()&&shader.ProgramHandle()!=0&&glClean();
  GLuint vao=0,vbo=0;
  glGenVertexArrays(1,&vao);
  glGenBuffers(1,&vbo);
  ok=vao!=0&&vbo!=0&&glClean()&&ok;
  glBindFramebuffer(GL_FRAMEBUFFER,fbo);
  glViewport(4,6,24,20);
  glDisable(GL_SCISSOR_TEST);glDisable(GL_BLEND);glDisable(GL_DEPTH_TEST);glDisable(GL_CULL_FACE);
  glClearColor(.1f,.2f,.3f,.4f);glClear(GL_COLOR_BUFFER_BIT);
  ok=glCheckFramebufferStatus(GL_FRAMEBUFFER)==GL_FRAMEBUFFER_COMPLETE&&glClean()&&ok;
  glMatrixProject.Clear();glMatrixModview.Clear();
  glMatrixProject->LoadIdentity();glMatrixProject->Frustum(-1.f,1.f,1.f,-1.f,1.f,10.f);
  glMatrixModview->LoadIdentity();glMatrixModview->Translatef(.25f,-.25f,-2.f);
  glMatrixProject.Load();glMatrixModview.Load();

  context.SetTransform(TransformMatrix::CreateScaler(2.f,3.f,1.f),2.f,3.f);
  // Coordinate effettive generate dal contesto Kodi originale.
  std::array<Vertex,4> verts{{{{-1.f,-1.f,0.f},{.75f,.25f}},{{1.f,-1.f,0.f},{.75f,.25f}},
                              {{-1.f,1.f,0.f},{.75f,.25f}},{{1.f,1.f,0.f},{.75f,.25f}}}};
  for(auto& v:verts)context.ScaleFinalCoords(v.position[0],v.position[1],v.position[2]);
  glBindVertexArray(vao);glBindBuffer(GL_ARRAY_BUFFER,vbo);
  glBufferData(GL_ARRAY_BUFFER,sizeof(verts),verts.data(),GL_STATIC_DRAW);
  glActiveTexture(GL_TEXTURE0);glBindTexture(GL_TEXTURE_2D,texture);
  const GLint pos=shader.GetPosLoc(),uv=shader.GetCord0Loc();
  if(ok&&pos>=0&&uv>=0) {
    glEnableVertexAttribArray(pos);
    glVertexAttribPointer(pos,3,GL_FLOAT,GL_FALSE,sizeof(Vertex),
                          reinterpret_cast<void*>(offsetof(Vertex,position)));
    glEnableVertexAttribArray(uv);
    glVertexAttribPointer(uv,2,GL_FLOAT,GL_FALSE,sizeof(Vertex),
                          reinterpret_cast<void*>(offsetof(Vertex,uv)));
  } else ok=false;
  result.enabled=ok&&glClean()&&shader.Enable(); // OnEnabled originale: uniform/clip.
  GLint valid=GL_FALSE,current=-1;
  glGetProgramiv(shader.ProgramHandle(),GL_VALIDATE_STATUS,&valid);
  glGetIntegerv(GL_CURRENT_PROGRAM,&current);
  result.enabled=result.enabled&&valid==GL_TRUE&&current==static_cast<GLint>(shader.ProgramHandle())&&glClean();
  result.hardwareClip=result.enabled&&shader.HardwareClipIsPossible();
  if(result.enabled)result.factors={shader.GetClipXFactor(),shader.GetClipXOffset(),
                                    shader.GetClipYFactor(),shader.GetClipYOffset()};
  // Derivazione indipendente: clipW=2, xMult=6, yMult=-5, GUI scale2/3.
  // Proiezione invertita sull'asse Y (come il renderer Kodi), quindi
  // i fattori attesi sono x=12, y=15, offset x=17.5, y=14.75.
  bool factors=result.hardwareClip&&near(result.factors[0],12.f)&&near(result.factors[1],17.5f)
      &&near(result.factors[2],15.f)&&near(result.factors[3],14.75f);
  if(factors&&pos>=0&&uv>=0) {
    // Rettangolo reale in coordinate GUI; i fattori sono quelli originali
    // appena prodotti da CGLShader, non l'oracle analitico sopra.
    const CRect rect(-.5f,-.4f,.5f,.4f);
    const int x1=std::lround(rect.x1*result.factors[0]+result.factors[1]);
    const int y1=std::lround(rect.y1*result.factors[2]+result.factors[3]);
    const int x2=std::lround(rect.x2*result.factors[0]+result.factors[1]);
    const int y2=std::lround(rect.y2*result.factors[2]+result.factors[3]);
    glEnable(GL_SCISSOR_TEST);glScissor(x1,H-y2,x2-x1,y2-y1);
    glGetIntegerv(GL_SCISSOR_BOX,result.scissor.data());
    glDrawArrays(GL_TRIANGLE_STRIP,0,4); glFinish();
    for(auto& sample:result.samples)
      glReadPixels(sample.x,sample.y,1,1,GL_RGBA,GL_UNSIGNED_BYTE,sample.got.data());
  } else ok=false;
  glDisable(GL_SCISSOR_TEST);
  if(pos>=0)glDisableVertexAttribArray(pos);
  if(uv>=0)glDisableVertexAttribArray(uv);
  if(shader.OK()) shader.Disable();
  context.RemoveTransform();
  // Una GUI con rotazione non e' separabile; il vero shader deve
  // disabilitare il percorso scissor e azzerare tutti i fattori.
  context.SetTransform(TransformMatrix::CreateZRotation(.5f,0.f,0.f),1.f,1.f);
  if(result.enabled&&shader.Enable()) {
    result.rotationRejected=!shader.HardwareClipIsPossible()&&near(shader.GetClipXFactor(),0.f)
      &&near(shader.GetClipXOffset(),0.f)&&near(shader.GetClipYFactor(),0.f)&&near(shader.GetClipYOffset(),0.f);
    shader.Disable();
  }
  context.RemoveTransform();
  const GLuint program=shader.ProgramHandle(),vs=shader.VertexShader()->Handle(),fs=shader.PixelShader()->Handle();
  shader.Free();
  result.freed=program&&vs&&fs&&!shader.OK()&&!shader.ProgramHandle()&&!shader.VertexShader()->Handle()
      &&!shader.PixelShader()->Handle()&&glIsProgram(program)==GL_FALSE&&glIsShader(vs)==GL_FALSE
      &&glIsShader(fs)==GL_FALSE;
  glBindVertexArray(0);glBindBuffer(GL_ARRAY_BUFFER,0);
  glDeleteBuffers(1,&vbo);glDeleteVertexArrays(1,&vao);
  glMatrixProject.Clear();glMatrixModview.Clear();
  glMatrixProject->LoadIdentity();glMatrixModview->LoadIdentity();
  glMatrixProject.Load();glMatrixModview.Load();
  bool pixels=matching(result.samples[0].got,{96,160,224,192});
  for(unsigned i=1;i<result.samples.size();i++)
    pixels=matching(result.samples[i].got,{26,51,77,102})&&pixels;
  result.pass=ok&&result.enabled&&factors&&result.scissor==std::array<int,4>{12,11,12,12}
      &&pixels&&result.rotationRejected&&result.freed&&glClean();
  return result;
}
} // namespace kodi_real_shader_probe
