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
#include "original_gui_shaders.hpp"
#include "matrix_probe.hpp"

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
// Solo diagnostica: le tabelle GX2 (GetActive*) e le location gl
// vengono interrogate separatamente per distinguere reflection da lookup.
// Log fuori dal prefisso KODI_GL_ dei marker oracle gia' esistenti.
bool reflectProgram(GLuint p,unsigned mode,bool limited,const char* stage) {
  GLint current=-1,linked=0,attrs=-1,uniforms=-1;
  glGetIntegerv(GL_CURRENT_PROGRAM,&current);
  bool ok=check("reflection current program");
  glGetProgramiv(p,GL_LINK_STATUS,&linked); ok=check("reflection linked")&&ok;
  glGetProgramiv(p,GL_ACTIVE_ATTRIBUTES,&attrs); ok=check("reflection active attribs")&&ok;
  glGetProgramiv(p,GL_ACTIVE_UNIFORMS,&uniforms); ok=check("reflection active uniforms")&&ok;
  OSReport("KODI_REFLECT %s mode=%u limited=%u program=%u current=%d link=%d attrs=%d uniforms=%d\n",
           stage,mode,(unsigned)limited,p,current,linked,attrs,uniforms);
  // Limite diagnostico prudente; i veri shader GUI hanno pochi ingressi.
  if(attrs<0||attrs>64||uniforms<0||uniforms>128) {
    OSReport("KODI_REFLECT invalid count %d/%d\n",attrs,uniforms);
    return false;
  }
  for(GLint i=0;i<attrs;++i) {
    GLchar name[256]{}; GLsizei len=0; GLint count=0; GLenum type=0;
    glGetActiveAttrib(p,(GLuint)i,sizeof(name),&len,&count,&type,name);
    ok=check("reflection GetActiveAttrib")&&ok;
    GLint loc=glGetAttribLocation(p,name);
    ok=check("reflection GetAttribLocation")&&ok;
    OSReport("KODI_REFLECT attr[%d] name=%s len=%d type=0x%x count=%d loc=%d\n",i,name,len,(unsigned)type,count,loc);
  }
  for(GLint i=0;i<uniforms;++i) {
    GLchar name[256]{}; GLsizei len=0; GLint count=0; GLenum type=0;
    glGetActiveUniform(p,(GLuint)i,sizeof(name),&len,&count,&type,name);
    ok=check("reflection GetActiveUniform")&&ok;
    GLint loc=glGetUniformLocation(p,name);
    ok=check("reflection GetUniformLocation")&&ok;
    OSReport("KODI_REFLECT uniform[%d] name=%s len=%d type=0x%x count=%d loc=%d\n",i,name,len,(unsigned)type,count,loc);
  }
  return ok;
}
GLuint shader(GLenum type,const char* source) {
  GLuint id=glCreateShader(type);
  if(!id) return 0;
  glShaderSource(id,1,&source,nullptr);
  if(!check("shader source")) {glDeleteShader(id);return 0;}
  // Confronto round-trip dei byte prima di compilare, nessuna ricostruzione.
  char returned[4096]{};
  GLint declared=-1;GLsizei actual=-1;
  glGetShaderiv(id,GL_SHADER_SOURCE_LENGTH,&declared);
  bool sourceOK=check("shader source length");
  glGetShaderSource(id,sizeof(returned),&actual,returned);
  sourceOK=check("shader source roundtrip")&&sourceOK;
  const auto sourceBytes=std::strlen(source);
  const bool same=sourceOK&&sourceBytes<sizeof(returned)&&actual>=0&&
      (size_t)actual==sourceBytes&&declared==actual+1&&std::memcmp(returned,source,sourceBytes)==0&&returned[sourceBytes]=='\0';
  OSReport("KODI_REFLECT source id=%u type=0x%x declared=%d actual=%d expected=%u byte_equal=%u\n",
           id,(unsigned)type,declared,actual,(unsigned)sourceBytes,(unsigned)same);
  if(!same) {glDeleteShader(id);return 0;}
  glCompileShader(id);
  GLint ok=0; glGetShaderiv(id,GL_COMPILE_STATUS,&ok);
  char log[4096]{}; glGetShaderInfoLog(id,sizeof(log),nullptr,log);
  if(log[0]) OSReport("KODI_GL_SHADER_LOG type=%x %s\n",(unsigned)type,log);
  if(!ok || !check("compile")) { glDeleteShader(id); return 0; }
  return id;
}
GLuint program(unsigned mode,bool limited) {
  const auto& original=kodi_gui_sources[mode];
  std::string frag(original.fragment);
  if(limited) {
    auto line=frag.find('\n');
    if(line==std::string::npos || frag.compare(0,12,"#version 150")!=0) return 0;
    frag.insert(line+1,"#define KODI_LIMITED_RANGE 1\n");
  }
  GLuint v=shader(GL_VERTEX_SHADER,original.vertex);
  GLuint f=shader(GL_FRAGMENT_SHADER,frag.c_str());
  if(!v || !f) { if(v) glDeleteShader(v); if(f) glDeleteShader(f); return 0; }
  GLuint p=glCreateProgram();
  if(p) {
    glAttachShader(p,v); glAttachShader(p,f); glLinkProgram(p);
    GLint ok=0; glGetProgramiv(p,GL_LINK_STATUS,&ok);
    char log[4096]{}; glGetProgramInfoLog(p,sizeof(log),nullptr,log);
    if(log[0]) OSReport("KODI_GL_LINK_LOG %s\n",log);
    if(!ok || !check("link")) { glDeleteProgram(p); p=0; }
    else if(!reflectProgram(p,mode,limited,"after_link")) {glDeleteProgram(p);p=0;}
  }
  glDeleteShader(v); glDeleteShader(f);
  return p;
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
  GLuint t0=0,t1=0,atlas=0,target=0,fbo=0,vbo=0,displayVbo=0,ebo=0,ebo8=0,vao=0,display=0;
  void destroy() {
    glUseProgram(0);
    if(display) glDeleteProgram(display);
    glBindFramebuffer(GL_FRAMEBUFFER,0);
    if(fbo) glDeleteFramebuffers(1,&fbo);
    const GLuint textures[]={t0,t1,atlas,target};
    glDeleteTextures(4,textures);
    const GLuint buffers[]={vbo,displayVbo,ebo,ebo8}; glDeleteBuffers(4,buffers);
    if(vao) glDeleteVertexArrays(1,&vao);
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
bool bind(GLuint p,unsigned mode,bool limited,Resources& r,bool display=false) {
  auto failure=[&](const char* where) {
    OSReport("KODI_REFLECT bind_failure mode=%u limited=%u program=%u where=%s display=%u\n",mode,(unsigned)limited,p,where,(unsigned)display);
    reflectProgram(p,mode,limited,"bind_failure");
    return false;
  };
  glUseProgram(p);
  if(!check("use program"))return failure("use program");
  if(!display) {
    GLint current=-1;glGetIntegerv(GL_CURRENT_PROGRAM,&current);
    if(!check("bind current program"))return failure("current program query");
    OSReport("KODI_REFLECT bind mode=%u limited=%u program=%u current=%d\n",mode,(unsigned)limited,p,current);
  }
  glBindVertexArray(r.vao); if(!check("bind draw VAO"))return failure("VAO");
  glBindBuffer(GL_ARRAY_BUFFER,display?r.displayVbo:r.vbo);
  if(!check("bind draw VBO"))return failure("VBO");
  const char* attr[]={"m_attrpos","m_attrcord0","m_attrcord1","m_attrcol"};
  const GLint sizes[]={3,2,2,4};
  const size_t offsets[]={offsetof(Vertex,pos),offsetof(Vertex,uv0),offsetof(Vertex,uv1),offsetof(Vertex,col)};
  const bool required[]={true,mode!=0,mode==3||mode==6,mode==4};
  for(unsigned i=0;i<4;i++) {
    GLint loc=glGetAttribLocation(p,attr[i]);
    if(!check("bind attrib location"))return failure(attr[i]);
    if(!display) OSReport("KODI_REFLECT bind attr %s loc=%d required=%u\n",attr[i],loc,(unsigned)required[i]);
    if(loc<0) { if(required[i]) {OSReport("KODI_GL_MISSING_ATTRIBUTE %s mode=%u\n",attr[i],mode);return failure(attr[i]);} continue;}
    glEnableVertexAttribArray(loc);
    if(!check("bind enable attrib"))return failure(attr[i]);
    glVertexAttribPointer(loc,sizes[i],i==3?GL_UNSIGNED_BYTE:GL_FLOAT,i==3?GL_TRUE:GL_FALSE,
                          sizeof(Vertex),reinterpret_cast<void*>(offsets[i]));
    if(!check("bind attrib pointer"))return failure(attr[i]);
  }
  GLint proj=glGetUniformLocation(p,"m_proj");if(!check("bind uniform m_proj"))return failure("m_proj");
  GLint model=glGetUniformLocation(p,"m_model");if(!check("bind uniform m_model"))return failure("m_model");
  GLint col=glGetUniformLocation(p,"m_unicol");if(!check("bind uniform m_unicol"))return failure("m_unicol");
  GLint s0=glGetUniformLocation(p,"m_samp0");if(!check("bind uniform m_samp0"))return failure("m_samp0");
  GLint s1=glGetUniformLocation(p,"m_samp1");if(!check("bind uniform m_samp1"))return failure("m_samp1");
  if(!display) OSReport("KODI_REFLECT bind uniforms proj=%d model=%d col=%d s0=%d s1=%d\n",proj,model,col,s0,s1);
  if(proj<0||model<0||((mode==0||mode==1||mode==2||mode==6)&&col<0)||(mode!=0&&s0<0)
     || ((mode==3||mode==6)&&s1<0)) return failure("required uniform");
  // Classi/stack originali Kodi; stesse matrici del gate GL gia' verificato.
  glMatrixProject.Clear(); glMatrixModview.Clear();
  glMatrixProject->LoadIdentity(); glMatrixModview->LoadIdentity();
  if(!display) glMatrixModview->Scalef(.75f,.75f,1.f);
  glMatrixProject.Load(); glMatrixModview.Load();
  glUniformMatrix4fv(proj,1,GL_FALSE,glMatrixProject.Get());
  if(!check("uniform proj matrix"))return failure("proj matrix");
  glUniformMatrix4fv(model,1,GL_FALSE,glMatrixModview.Get());
  if(!check("uniform model matrix"))return failure("model matrix");
  if(col>=0) glUniform4fv(col,1,tint.c);
  if(!check("uniform tint"))return failure("tint");
  glActiveTexture(GL_TEXTURE0); glBindTexture(GL_TEXTURE_2D,display?r.target:(mode==4?r.atlas:r.t0));
  if(!check("bind texture unit0"))return failure("texture0");
  if(s0>=0) glUniform1i(s0,0);
  if(!check("uniform sampler0"))return failure("sampler0");
  glActiveTexture(GL_TEXTURE0+1); glBindTexture(GL_TEXTURE_2D,r.t1);
  if(!check("bind texture unit1"))return failure("texture1");
  if(s1>=0) glUniform1i(s1,1);
  if(!check("uniform sampler1"))return failure("sampler1");
  glActiveTexture(GL_TEXTURE0);
  if(!check("restore texture unit0"))return failure("active texture0");
  glValidateProgram(p); GLint valid=0; glGetProgramiv(p,GL_VALIDATE_STATUS,&valid);
  if(!valid) {
    char log[4096]{}; glGetProgramInfoLog(p,sizeof(log),nullptr,log);
    OSReport("KODI_GL_VALIDATE_FAIL mode=%u %s\n",mode,log);
    return failure("validate");
  }
  return check("bind");
}
void unbind(GLuint p) {
  const char* names[]={"m_attrpos","m_attrcord0","m_attrcord1","m_attrcol"};
  for(auto n:names) { GLint loc=glGetAttribLocation(p,n); if(loc>=0) glDisableVertexAttribArray(loc); }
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
bool draw(GLuint p,unsigned mode,bool limited,Resources& r) {
  glBindFramebuffer(GL_FRAMEBUFFER,r.fbo); glViewport(0,0,W,H);
  glDisable(GL_SCISSOR_TEST); glDisable(GL_DEPTH_TEST); glDisable(GL_CULL_FACE);
  glDisable(GL_BLEND); glClearColor(background.c[0],background.c[1],background.c[2],background.c[3]);
  glClear(GL_COLOR_BUFFER_BIT);
  if(!bind(p,mode,limited,r)) { unbind(p); return false; }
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
  unbind(p);
  return ok;
}
bool present(Resources& r) {
  glBindFramebuffer(GL_FRAMEBUFFER,0);
  const GX2ColorBuffer* tv=WHBGfxGetTVColourBuffer();
  if(!tv||!tv->surface.width||!tv->surface.height) return false;
  // Campiona l'FBO reale sulla superficie TV, poi mirror DRC della libreria.
  glViewport(0,0,tv->surface.width,tv->surface.height);
  glDisable(GL_SCISSOR_TEST);glDisable(GL_BLEND);
  glClearColor(0.05f,0.12f,0.22f,1);glClear(GL_COLOR_BUFFER_BIT);
  if(!bind(r.display,5,false,r,true)) return false;
  glBindBuffer(GL_ELEMENT_ARRAY_BUFFER,r.ebo8);
  glDrawElements(GL_TRIANGLE_STRIP,4,GL_UNSIGNED_BYTE,nullptr);
  glFinish(); bool ok=check("present draw");
  unbind(r.display);
  return ok && GX2GL_Present()==0;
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
  Resources r;
  unsigned compiled=0,drawn=0,presented=0;
  bool fbo16=false,ok=matrixFailure==0 && r.init();
  if(ok) {
    for(unsigned mode=0;mode<7;mode++) for(unsigned limited=0;limited<2;limited++) {
      if(!WHBProcIsRunning()||!ProcUIInForeground()) {ok=false;goto done;}
      GLuint p=program(mode,limited!=0);
      if(!p) {OSReport("KODI_GL_VARIANT_FAIL mode=%u limited=%u\n",mode,limited);ok=false;continue;}
      ++compiled;
      OSReport("KODI_GL_SHADER_PASS mode=%u limited=%u\n",mode,limited);
      if(draw(p,mode,limited!=0,r)) ++drawn;
      else ok=false;
      glUseProgram(0);
      if(mode==5&&!limited) r.display=p; else glDeleteProgram(p);
    }
    if(compiled==14) OSReport("KODI_GL_SHADERS_14_PASS\n");
    if(drawn==14) OSReport("KODI_GL_GUI_PIXELS_PASS\n");
    if(r.display) {
      glBindTexture(GL_TEXTURE_2D,r.target);
      glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA16,W,H,0,GL_RGBA,GL_SHORT,nullptr);
      fbo16=check("rgba16 alloc")&&glCheckFramebufferStatus(GL_FRAMEBUFFER)==GL_FRAMEBUFFER_COMPLETE
          &&draw(r.display,5,false,r);
      if(fbo16) OSReport("KODI_GL_FBO_RGBA16_PASS\n");
      if(ok&&fbo16&&GX2GL_SetAutomaticDRCEnabled(1)==0) {
        while(presented<120&&WHBProcIsRunning()&&ProcUIInForeground()) {
          if(!present(r)) {ok=false;break;} ++presented;
        }
      }
    }
  }
done:
  ok=ok&&compiled==14&&drawn==14&&fbo16&&presented==120;
  OSReport("KODI_GL_GATE_COUNTS compiled=%u drawn=%u rgba16=%u presents=%u\n",compiled,drawn,(unsigned)fbo16,presented);
  if(ProcUIInForeground()) {
    r.destroy();ok=check("cleanup")&&ok;
    GX2GL_DeleteContext(context);
    OSReport("KODI_GL_CLEANUP_COMPLETED\n");
  } else {
    GX2GL_DeleteContext(context);ok=false;
  }
  WHBProcShutdown();
  OSReport("KODI_GL_GATE_%s rc=%d (physical display and HOME resume not verified)\n",ok?"PASS":"FAIL",ok?0:1);
  return ok?0:1;
}
