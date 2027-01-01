// SPDX-License-Identifier: GPL-2.0-or-later
// Gate strettamente legato agli shader GUI originali di Kodi 21.3.
#include <gl/gl.h>
#include <gx2gl/present.h>
#include <gx2gl/shader_cache.h>
#include <coreinit/debug.h>
#include <whb/proc.h>
#include <whb/gfx.h>
#include <gx2/surface.h>
#include <proc_ui/procui.h>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <string>
#include <algorithm>
#include <functional>
#include <memory>
#include <iomanip>
#include <sstream>
#include "original_gui_shaders.hpp"
#include "matrix_probe.hpp"
#include "graphic_context_probe.hpp"
#include "guilib/Shader.h"
#include "shader_platform.hpp"
#include "real_shader_probe.hpp"
#include "texture_probe.hpp"
#include "gui_manager_probe.hpp"
#include "gui_batch_probe.hpp"
#include "gui_render_probe.hpp"

namespace {
constexpr int W=32,H=32;
struct Pixel { float c[4]; };
constexpr Pixel tint{{0.6f,0.8f,0.4f,0.5f}};
constexpr Pixel background{{0.1f,0.2f,0.3f,0.4f}};
constexpr Pixel tex0{{96.f/255,160.f/255,224.f/255,192.f/255}};
constexpr Pixel tex1{{224.f/255,128.f/255,64.f/255,160.f/255}};
constexpr Pixel font{{64.f/255,128.f/255,192.f/255,128.f/255}};
struct Vertex { float pos[3], uv0[2], uv1[2]; uint8_t col[4]; };
static_assert(sizeof(Vertex)==32,"Layout del vertice");
const Vertex quad[]={
  {{-1,-1,0},{.75f,.25f},{.25f,.75f},{64,128,192,128}},
  {{ 1,-1,0},{.75f,.25f},{.25f,.75f},{64,128,192,128}},
  {{-1, 1,0},{.75f,.25f},{.25f,.75f},{64,128,192,128}},
  {{ 1, 1,0},{.75f,.25f},{.25f,.75f},{64,128,192,128}}
};
const Vertex displayQuad[]={
  {{-1,-1,0},{0,0},{0,0},{255,255,255,255}},
  {{ 1,-1,0},{1,0},{1,0},{255,255,255,255}},
  {{-1, 1,0},{0,1},{0,1},{255,255,255,255}},
  {{ 1, 1,0},{1,1},{1,1},{255,255,255,255}}
};
const GLushort indices[]={0,1,2,2,1,3};
const GLubyte strip[]={0,1,2,3};

bool check(const char* label) {
  GLenum err=glGetError();
  if(err==GL_NO_ERROR) return true;
  OSReport("KODI_GL_ERROR %s 0x%04x\n",label,(unsigned)err);
  while(glGetError()!=GL_NO_ERROR) {}
  return false;
}
class GateProgram final:public Shaders::CGLSLShaderProgram {
public:
  std::function<bool()> enableHook;
  unsigned linked=0,enabled=0,disabled=0;
  void OnCompiledAndLinked() override {++linked;}
  bool OnEnabled() override {++enabled;return enableHook&&enableHook();}
  void OnDisabled() override {++disabled;}
  bool DisableChecked() {
    const unsigned before=disabled;
    Disable();
    GLint current=-1;glGetIntegerv(GL_CURRENT_PROGRAM,&current);
    return current==0&&disabled==before+1&&check("original Disable");
  }
  bool FreeChecked() {
    if(OK()&&!DisableChecked())return false;
    const GLuint p=ProgramHandle(),v=VertexShader()->Handle(),f=PixelShader()->Handle();
    Free();
    return !OK()&&!ProgramHandle()&&!VertexShader()->Handle()&&!PixelShader()->Handle()&&
      (!p||glIsProgram(p)==GL_FALSE)&&(!v||glIsShader(v)==GL_FALSE)&&(!f||glIsShader(f)==GL_FALSE)&&check("original Free");
  }
};
constexpr const char* fragmentFiles[]={
 "gl_shader_frag_default.glsl","gl_shader_frag_texture.glsl","gl_shader_frag_texture_lim.glsl",
 "gl_shader_frag_multi.glsl","gl_shader_frag_fonts.glsl","gl_shader_frag_texture_noblend.glsl",
 "gl_shader_frag_multi_blendcolor.glsl"
};
const char* vertexFile(unsigned mode){return mode==0?"gl_shader_vert_default.glsl":"gl_shader_vert.glsl";}
bool sourceMatches(GLuint id,GLenum type,const std::string& expected) {
  char returned[4096]{};
  GLint declared=-1;GLsizei actual=-1;
  glGetShaderiv(id,GL_SHADER_SOURCE_LENGTH,&declared);
  glGetShaderSource(id,sizeof(returned),&actual,returned);
  const bool same=check("original shader source roundtrip")&&expected.size()<sizeof(returned)&&
    actual>=0&&(size_t)actual==expected.size()&&declared==actual+1&&
    std::memcmp(returned,expected.data(),expected.size())==0&&returned[expected.size()]=='\0';
  OSReport("KODI_REFLECT source id=%u type=0x%x declared=%d actual=%d expected=%u byte_equal=%u\n",
    id,(unsigned)type,declared,actual,(unsigned)expected.size(),(unsigned)same);
  return same;
}
std::unique_ptr<GateProgram> program(unsigned mode,bool limited) {
  const auto& original=kodi_gui_sources[mode];
  const std::string prefix=limited?"#define KODI_LIMITED_RANGE 1\n":"";
  std::string frag(original.fragment);
  if(limited) {
    auto line=frag.find('\n');
    if(line==std::string::npos||frag.compare(0,12,"#version 150")!=0)return {};
    frag.insert(line+1,prefix);
  }
  auto p=std::make_unique<GateProgram>();
  if(!p->VertexShader()->LoadSource(vertexFile(mode))||
     !p->PixelShader()->LoadSource(fragmentFiles[mode],prefix)||
     !p->CompileAndLink()||!p->OK()||p->linked!=1||!p->ProgramHandle())return {};
  GLint link=GL_FALSE;glGetProgramiv(p->ProgramHandle(),GL_LINK_STATUS,&link);
  if(link!=GL_TRUE||!check("original class link")||
     !sourceMatches(p->VertexShader()->Handle(),GL_VERTEX_SHADER,original.vertex)||
     !sourceMatches(p->PixelShader()->Handle(),GL_FRAGMENT_SHADER,frag))return {};
  OSReport("KODI_SHADER_CLASS_LINK mode=%u limited=%u PASS\n",mode,(unsigned)limited);
  return p;
}
// Oracle indipendente della numerazione: nessun uso del provider Split/Join.
std::string numbered(const std::string& src) {
  if(src.empty())return {};
  std::ostringstream stream;
  unsigned line=1;stream<<std::setw(3)<<line<<": ";
  for(char c:src){stream<<c;if(c=='\n')stream<<std::setw(3)<<++line<<": ";}
  return stream.str();
}
bool shaderFilesProbe() {
  Shaders::CGLSLVertexShader shader;
  const std::string name=vertexFile(0),part=fragmentFiles[0],prefix="#define KODI_TEST_PREFIX 1\n";
  std::string source(kodi_gui_sources[0].vertex),append(kodi_gui_sources[0].fragment);
  source.insert(source.find('\n')+1,prefix);
  bool ok=shader.LoadSource(name,prefix)&&shader.GetName()==name&&shader.GetSourceWithLineNumbers()==numbered(source);
  ok=shader.AppendSource(part)&&ok;source+=append;
  ok=(shader.GetSourceWithLineNumbers()==numbered(source)&&shader.GetName()==name+" "+part)&&ok;
  ok=shader.InsertSource(part,"#version")&&ok;source.insert(0,append);
  const auto names=name+" "+part+" "+part;
  ok=(shader.GetSourceWithLineNumbers()==numbered(source)&&shader.GetName()==names)&&ok;
  ok=!shader.LoadSource("kodi-gate-missing.glsl")&&ok;
  ok=!shader.AppendSource("kodi-gate-missing.glsl")&&ok;
  ok=!shader.InsertSource(part,"__kodi_gate_missing_location__")&&ok;
  ok=!shader.LoadSource("../bad.glsl")&&ok;
  ok=shader.LoadSource("")&&shader.AppendSource("")&&shader.InsertSource("","")&&ok;
  return ok&&shader.GetName()==names&&shader.GetSourceWithLineNumbers()==numbered(source);
}
bool malformedProbe(bool fragment) {
  GateProgram p;
  const std::string bad="#version 150\nvoid main( {\n";
  p.VertexShader()->SetSource(fragment?kodi_gui_sources[0].vertex:bad);
  p.PixelShader()->SetSource(fragment?bad:kodi_gui_sources[0].fragment);
  const bool failed=!p.CompileAndLink()&&!p.OK()&&!p.ProgramHandle()&&!p.Enable();
  const bool freed=p.FreeChecked();
  const bool ok=failed&&freed&&check("original invalid shader cleanup");
  OSReport("KODI_SHADER_CLASS_INVALID stage=%s %s\n",fragment?"fragment":"vertex",ok?"PASS":"FAIL");
  return ok;
}
// Compatibilita' stretta del profilo Wii U gx2gl 25fb142:
// get_texture_format_info_impl(GL_RGBA) accetta soltanto GL_RGBA/UBYTE;
// il percorso sized GL_RGBA8 accetta BGRA/UBYTE e converte davvero B/R.
// Entrambi allocano GX2_SURFACE_FORMAT_UNORM_R8_G8_B8_A8; non modificare
// formato esterno, row length o payload e non applicare ad altri tipi.
constexpr GLint kodiInternalFormat(GLint internal,GLenum external,GLenum type) {
  return internal==GL_RGBA && external==GL_BGRA && type==GL_UNSIGNED_BYTE
       ? GL_RGBA8 : internal;
}
static_assert(kodiInternalFormat(GL_RGBA,GL_BGRA,GL_UNSIGNED_BYTE)==GL_RGBA8);
static_assert(kodiInternalFormat(GL_RGBA,GL_RGBA,GL_UNSIGNED_BYTE)==GL_RGBA);
static_assert(kodiInternalFormat(GL_RGBA,GL_BGRA,GL_FLOAT)==GL_RGBA);
static_assert(kodiInternalFormat(GL_RGBA16,GL_BGRA,GL_UNSIGNED_BYTE)==GL_RGBA16);

bool texParams() {
  glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_NEAREST);
  if(!check("texParameteri MIN_FILTER")) return false;
  glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_NEAREST);
  if(!check("texParameteri MAG_FILTER")) return false;
  glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_CLAMP_TO_EDGE);
  if(!check("texParameteri WRAP_S")) return false;
  glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE);
  return check("texParameteri WRAP_T");
}
GLuint tex(GLint format,int w,int h,GLenum external,GLenum type,const void* bytes,const char* label) {
  GLuint t=0; glGenTextures(1,&t);
  if(!check("genTextures")||!t) return 0;
  glBindTexture(GL_TEXTURE_2D,t);
  if(!check("bindTexture")||!texParams()) { glDeleteTextures(1,&t); return 0; }
  const GLint sized=kodiInternalFormat(format,external,type);
  glTexImage2D(GL_TEXTURE_2D,0,sized,w,h,0,external,type,bytes);
  if(!check(label)) { glDeleteTextures(1,&t); return 0; }
  return t;
}
struct Resources {
  GLuint t0=0,t1=0,atlas=0,target=0,fbo=0,vbo=0,displayVbo=0,ebo=0,ebo8=0,vao=0;
  std::unique_ptr<GateProgram> display;
  bool destroy() {
    glUseProgram(0);
    bool ok=true;
    if(display) {ok=display->FreeChecked();display.reset();}
    glBindFramebuffer(GL_FRAMEBUFFER,0);
    if(fbo) glDeleteFramebuffers(1,&fbo);
    const GLuint textures[]={t0,t1,atlas,target};
    glDeleteTextures(4,textures);
    const GLuint buffers[]={vbo,displayVbo,ebo,ebo8}; glDeleteBuffers(4,buffers);
    if(vao) glDeleteVertexArrays(1,&vao);
    return ok;
  }
  bool init() {
    // BGRA a righe con un pixel di padding: alcuni loader Kodi usano row length.
    const uint8_t source0[]={7,13,31,255,224,160,96,192,255,0,255,0,
                             1,2,3,4, 17,19,23,29, 0,255,0,0};
    const uint8_t source1[]={13,31,7,255,1,2,3,4, 64,128,224,160,17,19,23,29};
    const uint8_t atlas0[]={17,0,32,48};
    const uint8_t coverage=128;
    if(!check("pre-resource context")) return false;
    glPixelStorei(GL_UNPACK_ALIGNMENT,1);
    if(!check("unpack alignment 1")) return false;
    glPixelStorei(GL_UNPACK_ROW_LENGTH,3);
    if(!check("unpack row length 3")) return false;
    t0=tex(GL_RGBA,2,2,GL_BGRA,GL_UNSIGNED_BYTE,source0,"texImage BGRA padded");
    if(!t0) return false;
    glPixelStorei(GL_UNPACK_ROW_LENGTH,0);
    if(!check("unpack row length 0")) return false;
    t1=tex(GL_RGBA,2,2,GL_BGRA,GL_UNSIGNED_BYTE,source1,"texImage BGRA dense");
    if(!t1) return false;
    atlas=tex(GL_R8,2,2,GL_RED,GL_UNSIGNED_BYTE,atlas0,"texImage R8 atlas");
    if(!atlas) return false;
    glTexSubImage2D(GL_TEXTURE_2D,0,1,0,1,1,GL_RED,GL_UNSIGNED_BYTE,&coverage);
    if(!check("texSubImage R8 atlas")) return false;
    glPixelStorei(GL_UNPACK_ALIGNMENT,4);
    if(!check("unpack alignment 4")) return false;
    target=tex(GL_RGBA,W,H,GL_RGBA,GL_UNSIGNED_BYTE,nullptr,"texImage RGBA FBO");
    if(!target) return false;
    glGenFramebuffers(1,&fbo);
    if(!check("genFramebuffers")||!fbo) return false;
    glBindFramebuffer(GL_FRAMEBUFFER,fbo);
    if(!check("bindFramebuffer")) return false;
    glFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,target,0);
    if(!check("framebufferTexture2D")) return false;
    GLenum status=glCheckFramebufferStatus(GL_FRAMEBUFFER);
    if(status!=GL_FRAMEBUFFER_COMPLETE) {
      OSReport("KODI_GL_FBO_STATUS 0x%x\n",(unsigned)status); return false;
    }
    glGenVertexArrays(1,&vao);
    if(!check("genVertexArrays")||!vao) return false;
    glBindVertexArray(vao);
    if(!check("bindVertexArray")) return false;
    auto buffer=[](GLuint& id,GLenum kind,const void* data,size_t bytes,const char* label) {
      glGenBuffers(1,&id);
      if(!check("genBuffers")||!id) return false;
      glBindBuffer(kind,id);
      if(!check("bindBuffer")) return false;
      glBufferData(kind,bytes,data,GL_STATIC_DRAW);
      return check(label);
    };
    return buffer(vbo,GL_ARRAY_BUFFER,quad,sizeof(quad),"bufferData quad") &&
           buffer(displayVbo,GL_ARRAY_BUFFER,displayQuad,sizeof(displayQuad),"bufferData display quad") &&
           buffer(ebo,GL_ELEMENT_ARRAY_BUFFER,indices,sizeof(indices),"bufferData indices u16") &&
           buffer(ebo8,GL_ELEMENT_ARRAY_BUFFER,strip,sizeof(strip),"bufferData strip u8");
  }
};
bool bind(GateProgram& original,unsigned mode,Resources& r,bool display=false) {
  const GLuint p=original.ProgramHandle();
  original.enableHook=[&]() {
  glBindVertexArray(r.vao); glBindBuffer(GL_ARRAY_BUFFER,display?r.displayVbo:r.vbo);
  const char* attr[]={"m_attrpos","m_attrcord0","m_attrcord1","m_attrcol"};
  const GLint sizes[]={3,2,2,4};
  const size_t offsets[]={offsetof(Vertex,pos),offsetof(Vertex,uv0),offsetof(Vertex,uv1),offsetof(Vertex,col)};
  const bool required[]={true,mode!=0,mode==3||mode==6,mode==4};
  for(unsigned i=0;i<4;i++) {
    GLint loc=glGetAttribLocation(p,attr[i]);
    if(loc<0) { if(required[i]) {OSReport("KODI_GL_MISSING_ATTRIBUTE %s mode=%u\n",attr[i],mode);return false;} continue;}
    glEnableVertexAttribArray(loc);
    glVertexAttribPointer(loc,sizes[i],i==3?GL_UNSIGNED_BYTE:GL_FLOAT,i==3?GL_TRUE:GL_FALSE,
                          sizeof(Vertex),reinterpret_cast<void*>(offsets[i]));
  }
  GLint proj=glGetUniformLocation(p,"m_proj"), model=glGetUniformLocation(p,"m_model");
  GLint col=glGetUniformLocation(p,"m_unicol"), s0=glGetUniformLocation(p,"m_samp0"), s1=glGetUniformLocation(p,"m_samp1");
  if(proj<0||model<0||((mode==0||mode==1||mode==2||mode==6)&&col<0)||(mode!=0&&s0<0)
     || ((mode==3||mode==6)&&s1<0)) return false;
  // Classi/stack originali Kodi; stesse matrici del gate GL gia' verificato.
  glMatrixProject.Clear(); glMatrixModview.Clear();
  glMatrixProject->LoadIdentity(); glMatrixModview->LoadIdentity();
  if(!display) glMatrixModview->Scalef(.75f,.75f,1.f);
  glMatrixProject.Load(); glMatrixModview.Load();
  glUniformMatrix4fv(proj,1,GL_FALSE,glMatrixProject.Get());
  glUniformMatrix4fv(model,1,GL_FALSE,glMatrixModview.Get());
  if(col>=0) glUniform4fv(col,1,tint.c);
  glActiveTexture(GL_TEXTURE0); glBindTexture(GL_TEXTURE_2D,display?r.target:(mode==4?r.atlas:r.t0));
  if(s0>=0) glUniform1i(s0,0);
  glActiveTexture(GL_TEXTURE0+1); glBindTexture(GL_TEXTURE_2D,r.t1);
  if(s1>=0) glUniform1i(s1,1);
  glActiveTexture(GL_TEXTURE0);
  return check("bind actual uniforms");
  };
  const unsigned enabledBefore=original.enabled;
  const bool enabled=original.Enable();
  original.enableHook={};
  GLint valid=GL_FALSE,current=-1;
  glGetProgramiv(p,GL_VALIDATE_STATUS,&valid);
  glGetIntegerv(GL_CURRENT_PROGRAM,&current);
  if(!enabled||original.enabled!=enabledBefore+1||valid!=GL_TRUE||current!=(GLint)p) {
    char log[4096]{};glGetProgramInfoLog(p,sizeof(log),nullptr,log);
    OSReport("KODI_GL_VALIDATE_FAIL mode=%u %s\n",mode,log);
    return false;
  }
  return check("original Enable");
}
bool unbind(GateProgram& original) {
  const GLuint p=original.ProgramHandle();
  const char* names[]={"m_attrpos","m_attrcord0","m_attrcord1","m_attrcol"};
  for(auto n:names) { GLint loc=glGetAttribLocation(p,n); if(loc>=0) glDisableVertexAttribArray(loc); }
  return original.DisableChecked();
}
Pixel expected(unsigned mode,bool limited) {
  Pixel p=tint;
  for(unsigned i=0;i<4;i++) {
    switch(mode) {
      case 0:p.c[i]=tint.c[i];break;
      case 1:case 2:p.c[i]=tex0.c[i]*tint.c[i];break;
      case 3:p.c[i]=tex0.c[i]*tex1.c[i];break;
      case 4:p.c[i]=font.c[i]*(i==3?128.f/255:1);break;
      case 5:p.c[i]=tex0.c[i];break;
      case 6:p.c[i]=tex0.c[i]*tex1.c[i]*tint.c[i];break;
    }
    if(i<3) {
      if(mode==2 && !limited) p.c[i]=std::clamp((p.c[i]*255-16)/219,0.f,1.f);
      else if(mode!=2 && limited) p.c[i]=(p.c[i]*219+16)/255;
    }
  }
  if(mode!=5) {
    // Kodi: SRC_ALPHA/ONE_MINUS_SRC_ALPHA RGB, ONE_MINUS_DST_ALPHA/ONE alpha.
    for(unsigned i=0;i<3;i++) p.c[i]=p.c[i]*p.c[3]+background.c[i]*(1-p.c[3]);
    p.c[3]=p.c[3]*(1-background.c[3])+background.c[3];
  }
  return p;
}
bool pixel(int x,int y,const Pixel& p,const char* label) {
  uint8_t actual[4]={};
  glReadPixels(x,y,1,1,GL_RGBA,GL_UNSIGNED_BYTE,actual);
  bool ok=check("readback");
  int want[4];
  for(unsigned i=0;i<4;i++) {
    want[i]=(int)std::lround(255*std::clamp(p.c[i],0.f,1.f));
    if(std::abs((int)actual[i]-want[i])>3) ok=false;
  }
  OSReport("KODI_GL_PIXEL %s xy=%d,%d got=%d,%d,%d,%d expected=%d,%d,%d,%d %s\n",
           label,x,y,actual[0],actual[1],actual[2],actual[3],want[0],want[1],want[2],want[3],ok?"PASS":"FAIL");
  return ok;
}
bool draw(GateProgram& p,unsigned mode,bool limited,Resources& r) {
  glBindFramebuffer(GL_FRAMEBUFFER,r.fbo); glViewport(0,0,W,H);
  glDisable(GL_SCISSOR_TEST); glDisable(GL_DEPTH_TEST); glDisable(GL_CULL_FACE);
  glDisable(GL_BLEND); glClearColor(background.c[0],background.c[1],background.c[2],background.c[3]);
  glClear(GL_COLOR_BUFFER_BIT);
  if(!bind(p,mode,r)) { unbind(p); return false; }
  glEnable(GL_SCISSOR_TEST); glScissor(8,8,16,16);
  if(mode!=5) {glEnable(GL_BLEND); glBlendFuncSeparate(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA,GL_ONE_MINUS_DST_ALPHA,GL_ONE);}
  if(mode==0) {
    glBindBuffer(GL_ELEMENT_ARRAY_BUFFER,r.ebo8);
    glDrawElements(GL_TRIANGLE_STRIP,4,GL_UNSIGNED_BYTE,nullptr);
  } else {
    glBindBuffer(GL_ELEMENT_ARRAY_BUFFER,r.ebo); glDrawElements(GL_TRIANGLES,6,GL_UNSIGNED_SHORT,nullptr);
  }
  glFinish();
  bool ok=check("draw");
  ok=pixel(16,16,expected(mode,limited),"inner")&&ok;
  ok=pixel(6,16,background,"outside_scissor")&&ok;
  ok=pixel(1,1,background,"outside_quad")&&ok;
  glDisable(GL_SCISSOR_TEST); glDisable(GL_BLEND);
  return unbind(p)&&ok;
}
// Draw separato: nessuno scissor hardware. La geometria e gli UV sono
// i risultati reali di CGraphicContext::ClipRect, non i valori attesi.
bool clipPixel(int x,int y,const char* label,const uint8_t expected[4]) {
  uint8_t actual[4]{};
  glReadPixels(x,y,1,1,GL_RGBA,GL_UNSIGNED_BYTE,actual);
  bool ok=check("software clip readback");
  for(unsigned i=0;i<4;i++) if(std::abs((int)actual[i]-expected[i])>3)ok=false;
  OSReport("KODI_CLIP_PIXEL %s xy=%d,%d got=%u,%u,%u,%u expected=%u,%u,%u,%u %s\n",
    label,x,y,(unsigned)actual[0],(unsigned)actual[1],(unsigned)actual[2],(unsigned)actual[3],
    (unsigned)expected[0],(unsigned)expected[1],(unsigned)expected[2],(unsigned)expected[3],ok?"PASS":"FAIL");
  return ok;
}
bool drawSoftwareClip(GateProgram& p,Resources& r) {
  CRect v,uv;
  if(!kodi_clip_gate::draw_geometry(v,uv))return false;
  const Vertex clipped[]={
    {{v.x1,v.y1,0},{uv.x1,uv.y1},{0,0},{255,255,255,255}},
    {{v.x2,v.y1,0},{uv.x2,uv.y1},{0,0},{255,255,255,255}},
    {{v.x1,v.y2,0},{uv.x1,uv.y2},{0,0},{255,255,255,255}},
    {{v.x2,v.y2,0},{uv.x2,uv.y2},{0,0},{255,255,255,255}}
  };
  glBindFramebuffer(GL_FRAMEBUFFER,r.fbo);glViewport(0,0,W,H);
  glDisable(GL_SCISSOR_TEST);glDisable(GL_BLEND);glDisable(GL_DEPTH_TEST);glDisable(GL_CULL_FACE);
  glClearColor(background.c[0],background.c[1],background.c[2],background.c[3]);glClear(GL_COLOR_BUFFER_BIT);
  glBindBuffer(GL_ARRAY_BUFFER,r.vbo);
  glBufferData(GL_ARRAY_BUFFER,sizeof(clipped),clipped,GL_STATIC_DRAW);
  bool ok=check("software clip vertex upload");
  if(ok&&bind(p,5,r)) {
    glBindBuffer(GL_ELEMENT_ARRAY_BUFFER,r.ebo);
    glDrawElements(GL_TRIANGLES,6,GL_UNSIGNED_SHORT,nullptr);
    glFinish();
    ok=check("software clip draw")&&ok;
    // Riferimento indipendente: clip x=[10,25], y=[10,22], stessa .75
    // del modello originale, UV U=.25..875; nearest sulla texture BGRA 2x2.
    const uint8_t left[]={31,13,7,255},right[]={96,160,224,192},outside[]={26,51,77,102};
    ok=clipPixel(12,16,"left_texel",left)&&ok;
    ok=clipPixel(20,16,"right_texel",right)&&ok;
    ok=clipPixel(8,16,"outside_left",outside)&&ok;
    ok=clipPixel(26,16,"outside_right",outside)&&ok;
  } else ok=false;
  ok=unbind(p)&&ok;
  // Ripristina la geometria originale prima di RGBA16/present.
  glBindBuffer(GL_ARRAY_BUFFER,r.vbo);glBufferData(GL_ARRAY_BUFFER,sizeof(quad),quad,GL_STATIC_DRAW);
  return check("software clip restore quad")&&ok;
}
bool present(Resources& r) {
  glBindFramebuffer(GL_FRAMEBUFFER,0);
  const GX2ColorBuffer* tv=WHBGfxGetTVColourBuffer();
  if(!tv||!tv->surface.width||!tv->surface.height) return false;
  // Campiona l'FBO reale sulla superficie TV, poi mirror DRC della libreria.
  glViewport(0,0,tv->surface.width,tv->surface.height);
  glDisable(GL_SCISSOR_TEST);glDisable(GL_BLEND);
  glClearColor(0.05f,0.12f,0.22f,1);glClear(GL_COLOR_BUFFER_BIT);
  if(!bind(*r.display,5,r,true)) {unbind(*r.display);return false;}
  glBindBuffer(GL_ELEMENT_ARRAY_BUFFER,r.ebo8);
  glDrawElements(GL_TRIANGLE_STRIP,4,GL_UNSIGNED_BYTE,nullptr);
  glFinish(); bool ok=check("present draw");
  return unbind(*r.display)&&ok&&GX2GL_Present()==0;
}
} // namespace

int main() {
  static_assert(sizeof(void*)==4,"ABI Wii U 32 bit");
  static_assert(__BYTE_ORDER__==__ORDER_BIG_ENDIAN__,"PPC big endian");
  WHBProcInit();
  auto context=GX2GL_CreateContext();
  if(!context || GX2GL_MakeCurrent(context)!=0) {
    OSReport("KODI_GL_GATE_FAIL context\n");
    if(context) GX2GL_DeleteContext(context);
    WHBProcShutdown(); return 1;
  }
  GX2GL_SetShaderCacheDirectory(nullptr);
  GLint maxtex=0;glGetIntegerv(GL_MAX_TEXTURE_SIZE,&maxtex);
  OSReport("KODI_GL_CONTEXT max_texture=%d version=%s\n",maxtex,reinterpret_cast<const char*>(glGetString(GL_VERSION)));
  const unsigned matrixFailure=kodi_matrix_gate::probe();
  OSReport("KODI_GL_MATRIX_ORIGINAL_%s checks=12 failure=%u\n",matrixFailure?"FAIL":"PASS",matrixFailure);
  const unsigned clipFailure=kodi_clip_gate::probe();
  OSReport("KODI_CLIP_ORIGINAL_%s checks=%u failure=%u\n",clipFailure?"FAIL":"PASS",kodi_clip_gate::checks,clipFailure);
  kodi_shader_platform::InitFileSystem();
  const bool fileProbe=shaderFilesProbe();
  OSReport("KODI_SHADER_CLASS_FILE_%s\n",fileProbe?"PASS":"FAIL");
  const bool invalidVertex=malformedProbe(false),invalidFragment=malformedProbe(true);
  Resources r;
  unsigned compiled=0,drawn=0,presented=0,released=0;
  bool fbo16=false,clipDraw=false,ok=matrixFailure==0 && clipFailure==0 && fileProbe && invalidVertex && invalidFragment && kodi_shader_platform::ErrorCount()==0 && r.init();
  if(ok) {
    for(unsigned mode=0;mode<7;mode++) for(unsigned limited=0;limited<2;limited++) {
      if(!WHBProcIsRunning()||!ProcUIInForeground()) {ok=false;goto done;}
      auto p=program(mode,limited!=0);
      if(!p) {OSReport("KODI_GL_VARIANT_FAIL mode=%u limited=%u\n",mode,limited);ok=false;continue;}
      ++compiled;
      OSReport("KODI_GL_SHADER_PASS mode=%u limited=%u\n",mode,limited);
      if(draw(*p,mode,limited!=0,r)) ++drawn;
      else ok=false;
      if(mode==5&&!limited) r.display=std::move(p);
      else {
        const bool freed=p->FreeChecked();
        OSReport("KODI_SHADER_CLASS_FREE mode=%u limited=%u %s\n",mode,limited,freed?"PASS":"FAIL");
        if(freed)++released;else ok=false;
      }
    }
    if(compiled==14) OSReport("KODI_GL_SHADERS_14_PASS\n");
    if(drawn==14) OSReport("KODI_GL_GUI_PIXELS_PASS\n");
    if(r.display) {
      clipDraw=drawSoftwareClip(*r.display,r);
      OSReport("KODI_CLIP_GPU_%s samples=4\n",clipDraw?"PASS":"FAIL");
      // Prova additiva del vero CGLShader: shader GUI e primitive scissor reali.
      const auto realShader=kodi_real_shader_probe::Run(r.fbo,r.t0);
      OSReport("KODI_REAL_SHADER_FACTORS enabled=%u clip=%u x=%.3f xoff=%.3f y=%.3f yoff=%.3f\n",
        (unsigned)realShader.enabled,(unsigned)realShader.hardwareClip,
        realShader.factors[0],realShader.factors[1],realShader.factors[2],realShader.factors[3]);
      OSReport("KODI_REAL_SHADER_SCISSOR x=%d y=%d w=%d h=%d\n",
        realShader.scissor[0],realShader.scissor[1],realShader.scissor[2],realShader.scissor[3]);
      for(const auto& sample:realShader.samples)
        OSReport("KODI_REAL_SHADER_PIXEL xy=%d,%d got=%u,%u,%u,%u\n",sample.x,sample.y,
          (unsigned)sample.got[0],(unsigned)sample.got[1],(unsigned)sample.got[2],(unsigned)sample.got[3]);
      OSReport("KODI_REAL_SHADER_%s rotation_rejected=%u freed=%u\n",realShader.pass?"PASS":"FAIL",
        (unsigned)realShader.rotationRejected,(unsigned)realShader.freed);
      ok=realShader.pass&&ok;
      // Texture Kodi originale e corpo DrawQuad originale selezionato.
      const auto texture=kodi_texture_probe::Run(r.fbo);
      OSReport("KODI_ORIGINAL_TEXTURE_CPU width=%u height=%u pitch=%u aligned=%u padding=%u source_unchanged=%u\n",
        texture.width,texture.height,texture.pitch,(unsigned)texture.aligned,(unsigned)texture.padding,(unsigned)texture.sourceUnchanged);
      for(const auto& sample:texture.samples)
        OSReport("KODI_ORIGINAL_TEXTURE_PIXEL xy=%d,%d got=%u,%u,%u,%u\n",sample.x,sample.y,
          (unsigned)sample.got[0],(unsigned)sample.got[1],(unsigned)sample.got[2],(unsigned)sample.got[3]);
      OSReport("KODI_ORIGINAL_TEXTURE_%s retained=%u released=%u reused=%u deferred=%u flushed=%u freed=%u\n",
        texture.pass?"PASS":"FAIL",(unsigned)texture.retained,(unsigned)texture.released,(unsigned)texture.reused,
        (unsigned)texture.deferred,(unsigned)texture.flushed,(unsigned)texture.freed);
      ok=texture.pass&&ok;
      // Prova separata: UV estesa a tutta la texture fisica, non solo l'immagine.
      const auto edge=kodi_texture_probe::RunDistinctEdge(r.fbo);
      OSReport("KODI_TEXTURE_EDGE_CPU width=%u height=%u pitch=%u aligned=%u padding=%u source_unchanged=%u\n",
        edge.width,edge.height,edge.pitch,(unsigned)edge.aligned,(unsigned)edge.padding,(unsigned)edge.sourceUnchanged);
      for(const auto& sample:edge.samples)
        OSReport("KODI_TEXTURE_EDGE_PIXEL xy=%d,%d got=%u,%u,%u,%u\n",sample.x,sample.y,
          (unsigned)sample.got[0],(unsigned)sample.got[1],(unsigned)sample.got[2],(unsigned)sample.got[3]);
      OSReport("KODI_TEXTURE_EDGE_%s retained=%u released=%u reused=%u deferred=%u flushed=%u freed=%u\n",
        edge.pass?"PASS":"FAIL",(unsigned)edge.retained,(unsigned)edge.released,(unsigned)edge.reused,
        (unsigned)edge.deferred,(unsigned)edge.flushed,(unsigned)edge.freed);
      ok=edge.pass&&ok;
      // CGUITextureGL batch originale con CTextureArray/Map e ownership veri.
      const auto batch=kodi_gui_batch_probe::Run(r.fbo);
      for(unsigned phase=0;phase<batch.phases.size();phase++){
        const auto& p=batch.phases[phase];
        OSReport("KODI_GUI_BATCH_PHASE phase=%u mode=%u vertices=%u indices=%u exact=%u\n",
          phase,p.mode,p.vertices,p.indices,(unsigned)p.exactIndices);
        for(const auto& sample:p.samples)
          OSReport("KODI_GUI_BATCH_PIXEL phase=%u xy=%d,%d got=%u,%u,%u,%u\n",phase,sample.x,sample.y,
            (unsigned)sample.got[0],(unsigned)sample.got[1],(unsigned)sample.got[2],(unsigned)sample.got[3]);
      }
      OSReport("KODI_GUI_BATCH_%s factory=%u clone=%u main_refs=%u diffuse_refs=%u map_released=%u owner_retained=%u diffuse_deferred=%u both_deferred=%u flushed=%u freed=%u\n",
        batch.pass?"PASS":"FAIL",(unsigned)batch.factory,(unsigned)batch.clone,(unsigned)batch.mainRefs,
        (unsigned)batch.diffuseRefs,(unsigned)batch.mapReleased,(unsigned)batch.ownerRetained,
        (unsigned)batch.diffuseDeferred,(unsigned)batch.bothDeferred,(unsigned)batch.flushed,(unsigned)batch.freed);
      ok=batch.pass&&ok;
      const auto render=kodi_gui_render_probe::Run(r.fbo);
      for(unsigned phase=0;phase<render.phases.size();phase++){
        const auto& p=render.phases[phase];
        OSReport("KODI_GUI_RENDER_PHASE phase=%u mode=%u vertices=%u indices=%u exact=%u rect=%u clip=%u\n",
          phase,p.mode,p.vertices,p.indices,(unsigned)p.exactIndices,(unsigned)p.rect,(unsigned)p.clipRestored);
        for(const auto& sample:p.samples)
          OSReport("KODI_GUI_RENDER_PIXEL phase=%u xy=%d,%d got=%u,%u,%u,%u\n",phase,sample.x,sample.y,
            (unsigned)sample.got[0],(unsigned)sample.got[1],(unsigned)sample.got[2],(unsigned)sample.got[3]);
      }
      OSReport("KODI_GUI_RENDER_HIDDEN_CONTROL installed=%u changed=%u invisible=%u begin=%u draw=%u end=%u vertices=%u indices=%u\n",
        (unsigned)render.hiddenInstalled,(unsigned)render.hiddenChanged,(unsigned)render.hiddenInvisible,
        render.hiddenBegin,render.hiddenDraw,render.hiddenEnd,render.hiddenVertices,render.hiddenIndices);
      const auto printHidden=[](const char* kind,const auto& pixel){
        OSReport("KODI_GUI_RENDER_HIDDEN_PIXEL kind=%s got=%u,%u,%u,%u\n",kind,
          (unsigned)pixel[0],(unsigned)pixel[1],(unsigned)pixel[2],(unsigned)pixel[3]);
      };
      printHidden("original",render.hiddenGot);
      printHidden("clear_before",render.clearControlBefore);
      printHidden("clear_after",render.clearControlAfter);
      OSReport("KODI_GUI_RENDER_%s hidden=%u border_clamp=%u aspect_pixels=%u map_released=%u deferred=%u flushed=%u freed=%u\n",
        render.pass?"PASS":"FAIL",(unsigned)render.hidden,(unsigned)render.borderClamp,(unsigned)render.aspectPixels,
        (unsigned)render.mapReleased,(unsigned)render.deferred,(unsigned)render.flushed,(unsigned)render.freed);
      ok=render.pass&&ok;
      const bool bundle=kodi_gui_manager_local::Run(r.fbo,"fs:/vol/content/xbt-fixtures",
        +[](const std::string& line){OSReport("%s\n",line.c_str());});
      ok=bundle&&ok;
      glBindTexture(GL_TEXTURE_2D,r.target);
      glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA16,W,H,0,GL_RGBA,GL_SHORT,nullptr);
      fbo16=check("rgba16 alloc")&&glCheckFramebufferStatus(GL_FRAMEBUFFER)==GL_FRAMEBUFFER_COMPLETE
          &&draw(*r.display,5,false,r);
      if(fbo16) OSReport("KODI_GL_FBO_RGBA16_PASS\n");
      if(ok&&fbo16&&clipDraw&&GX2GL_SetAutomaticDRCEnabled(1)==0) {
        while(presented<120&&WHBProcIsRunning()&&ProcUIInForeground()) {
          if(!present(r)) {ok=false;break;} ++presented;
        }
      }
    }
  }
done:
  ok=ok&&compiled==14&&drawn==14&&fbo16&&clipDraw&&presented==120;
  OSReport("KODI_GL_GATE_COUNTS compiled=%u drawn=%u rgba16=%u presents=%u\n",compiled,drawn,(unsigned)fbo16,presented);
  if(ProcUIInForeground()) {
    if(r.display) {
      const bool freed=r.display->FreeChecked();
      OSReport("KODI_SHADER_CLASS_FREE mode=5 limited=0 %s\n",freed?"PASS":"FAIL");
      if(freed)++released;else ok=false;
      r.display.reset();
    }
    ok=r.destroy()&&check("cleanup")&&ok;
    GX2GL_DeleteContext(context);
    OSReport("KODI_GL_CLEANUP_COMPLETED\n");
  } else {
    r.display.reset();GX2GL_DeleteContext(context);ok=false;
  }
  kodi_shader_platform::ShutdownFileSystem();
  const bool classOK=compiled==14&&released==14&&kodi_shader_platform::ErrorCount()==0;
  OSReport("KODI_SHADER_CLASS_%s compiled=%u released=%u gl_errors=%u\n",classOK?"PASS":"FAIL",compiled,released,kodi_shader_platform::ErrorCount());
  ok=ok&&classOK;
  WHBProcShutdown();
  OSReport("KODI_GL_GATE_%s rc=%d (physical display and HOME resume not verified)\n",ok?"PASS":"FAIL",ok?0:1);
  return ok?0:1;
}
