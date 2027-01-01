// SPDX-License-Identifier: GPL-2.0-or-later
#include <gl/gl.h>
#include <gx2gl/present.h>
#include <gx2gl/shader_cache.h>
#include <coreinit/debug.h>
#include <whb/proc.h>
#include <proc_ui/procui.h>
#include "guilib/GUIFontTTFGL.h"
#pragma pack(push)
#include "guilib/Texture.h"
#pragma pack(pop)
#include "windowing/GraphicContext.h"
#include "rendering/MatrixGL.h"
#include "real_shader_platform.hpp"
#include "texture_platform.hpp"
#include "shader_platform.hpp"
#include "font_gl_platform.hpp"
#include "font_base_platform.hpp"
#include "kodi_clog_original.h"
#include "ServiceBroker.h"
#include <ft2build.h>
#include FT_FREETYPE_H
#include FT_GLYPH_H
#include <harfbuzz/hb.h>
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <memory>
#include <vector>
namespace {
constexpr int W=128,H=64,X=10,Y=8;
using Bytes=std::vector<uint8_t>;
using Pixel=std::array<uint8_t,4>;
constexpr uint32_t WHITE=0xffffffffu,TINT=0xffd06020u;
constexpr char first[]="ad .",second[]="e.";
uint32_t crc32(const uint8_t* bytes,size_t count){
 uint32_t v=0xffffffffu;
 for(size_t i=0;i<count;++i){v^=bytes[i];for(unsigned j=0;j<8;++j)v=(v>>1)^((v&1)?0xedb88320u:0);}
 return v^0xffffffffu;
}
bool clean(){return glGetError()==GL_NO_ERROR;}
vecText text(const char* s){vecText result;for(;*s;++s)result.push_back(static_cast<unsigned char>(*s));return result;}
struct Raster {
 unsigned id=0,w=0,h=0;int left=0,top=0,advance=0;Bytes pixels;
};
class Reference {
 FT_Library library=nullptr;FT_Face face=nullptr;Bytes font;
public:
 int baseline=0;
 bool Init(){
  if(!kodi_font_base_platform::ReadFont(kodi_font_base_platform::FixturePath,font)||
     FT_Init_FreeType(&library)||FT_New_Memory_Face(library,font.data(),font.size(),0,&face)||
     FT_Set_Char_Size(face,0,24*64,72,72))return false;
  int maj=0,min=0,pat=0;FT_Library_Version(library,&maj,&min,&pat);
  baseline=int(std::floor(double(std::max<FT_Pos>(face->bbox.yMax,face->ascender))*24.0/double(face->units_per_EM)+1.0));
  return maj==2&&min==13&&pat==2&&std::strcmp(hb_version_string(),"8.3.0")==0&&face->units_per_EM==1000&&face->num_glyphs==14&&baseline>0&&baseline<32;
 }
 ~Reference(){if(face)FT_Done_Face(face);if(library)FT_Done_FreeType(library);}
 bool Glyph(unsigned c,Raster& r){
  r.id=FT_Get_Char_Index(face,c);
  if(!r.id||FT_Load_Glyph(face,r.id,FT_LOAD_TARGET_LIGHT))return false;
  r.advance=int(std::floor(double(face->glyph->advance.x)/64.0+0.5));
  FT_Glyph glyph=nullptr;
  if(FT_Get_Glyph(face->glyph,&glyph))return false;
  if(FT_Glyph_To_Bitmap(&glyph,FT_RENDER_MODE_NORMAL,nullptr,1)){FT_Done_Glyph(glyph);return false;}
  auto* g=reinterpret_cast<FT_BitmapGlyph>(glyph);
  r.w=g->bitmap.width;r.h=g->bitmap.rows;r.left=g->left;r.top=g->top;
  const auto& b=g->bitmap;
  bool valid=r.advance==14&&r.w<=16&&r.h<=24;
  if(r.w&&r.h){
   valid=valid&&b.buffer&&b.pixel_mode==FT_PIXEL_MODE_GRAY&&b.num_grays==256&&b.pitch==int(r.w);
   if(valid)r.pixels.assign(b.buffer,b.buffer+size_t(r.w)*r.h);
  }
  FT_Done_Glyph(glyph);
  return valid;
 }
};
class ObservedFont final:public CGUIFontTTFGL {
public:
 ObservedFont():CGUIFontTTFGL("local-cc0-diagnostic"){}
 void Draw(CGraphicContext& context,const vecText& v,uint32_t color){
  DrawTextInternal(context,X,Y,{color},v,XBFONT_LEFT,0,false);
 }
 float Width(const vecText& v){return GetTextWidthInternal(v);}
 unsigned Vertices()const{return m_vertex.size();}
 unsigned TextureId()const{return m_nTexture;}
 unsigned AtlasWidth()const{return m_textureWidth;}
 unsigned AtlasHeight()const{return m_textureHeight;}
 size_t Cached()const{return m_char.size();}
 unsigned IndexId()const{return m_elementArrayHandle;}
 int Baseline()const{return m_cellBaseLine;}
 bool Shaped(const vecText& v){
  const auto glyphs=GetHarfBuzzShapedGlyphs(v);
  if(glyphs.size()!=v.size())return false;
  for(unsigned i=0;i<glyphs.size();++i){
   const auto& g=glyphs[i];unsigned want=v[i]=='a'?4:v[i]=='d'?5:v[i]==' '?1:v[i]=='.'?2:v[i]=='e'?6:0;
   if(!want||g.m_glyphInfo.codepoint!=want||g.m_glyphInfo.cluster!=i||
      g.m_glyphPosition.x_advance!=922||g.m_glyphPosition.y_advance||
      g.m_glyphPosition.x_offset||g.m_glyphPosition.y_offset)return false;
  }
  return true;
 }
 bool Atlas(unsigned code,const Raster& r){
  auto* ch=GetCharacter(code,r.id);
  if(!ch||ch->m_glyphIndex!=r.id||ch->m_offsetX!=r.left||
     ch->m_offsetY!=Baseline()-r.top||ch->m_advance!=r.advance||
     ch->m_right-ch->m_left!=r.w||ch->m_bottom-ch->m_top!=r.h)return false;
  if(!r.w||!r.h)return r.pixels.empty();
  if(!m_texture||!m_texture->GetPixels()||m_texture->GetPitch()!=m_textureWidth||
     m_texture->GetWidth()!=m_textureWidth||m_texture->GetHeight()!=m_textureHeight)return false;
  unsigned x=static_cast<unsigned>(ch->m_left),y=static_cast<unsigned>(ch->m_top);
  if(x+r.w>m_textureWidth||y+r.h>m_textureHeight)return false;
  for(unsigned row=0;row<r.h;++row)
   if(std::memcmp(m_texture->GetPixels()+(y+row)*m_texture->GetPitch()+x,r.pixels.data()+row*r.w,r.w)!=0)return false;
  return true;
 }
};
uint8_t channel(unsigned color,unsigned coverage){return static_cast<uint8_t>((color*coverage+127)/255);}
bool expected(Reference& ref,ObservedFont& font,const char* s,uint32_t color,Bytes& pixels,unsigned& visible,unsigned& covered){
 pixels.assign(W*H*4,0);visible=covered=0;int cursor=X;
 for(;*s;++s){
  Raster r;
  if(!ref.Glyph(static_cast<unsigned char>(*s),r)||!font.Atlas(static_cast<unsigned char>(*s),r))return false;
  if(r.w&&r.h){
   const unsigned id=*s=='a'?4:*s=='d'?5:*s=='.'?2:*s=='e'?6:0;
   if(r.id!=id)return false;
   // These independent prior native glyph identities are also checked in
   // the exact static FT/HB shape artifact, not learned from the renderer.
   const uint32_t crc=crc32(r.pixels.data(),r.pixels.size());
   unsigned sum=0;for(auto v:r.pixels)sum+=v;
   if((id==4&&(crc!=0x4bca47c0u||sum!=18665||r.w!=12||r.h!=14||r.left!=1||r.top!=14))||
      (id==5&&(crc!=0x9dbd376au||sum!=18555||r.w!=12||r.h!=16||r.left!=1||r.top!=16))||
      (id==2&&(crc!=0xac5c4a83u||sum!=2277||r.w!=3||r.h!=5||r.left!=6||r.top!=5))||
      (id==6&&(crc!=0x6b1182e1u||sum!=18648||r.w!=12||r.h!=14||r.left!=1||r.top!=14)))return false;
   ++visible;
   const int x=cursor+r.left,y=Y+ref.baseline-r.top;
   if(x<0||y<0||x+int(r.w)>W||y+int(r.h)>H)return false;
   for(unsigned row=0;row<r.h;++row)for(unsigned col=0;col<r.w;++col){
    const unsigned coverage=r.pixels[row*r.w+col];
    const size_t at=(size_t(y+row)*W+x+col)*4;
    if(coverage){if(pixels[at+3])return false;++covered;}
    pixels[at]=channel((color>>16)&255,coverage);
    pixels[at+1]=channel((color>>8)&255,coverage);
    pixels[at+2]=channel(color&255,coverage);
    pixels[at+3]=static_cast<uint8_t>(coverage);
   }
  }
  cursor+=r.advance;
 }
 return visible>0&&covered>0;
}
bool draw(Reference& ref,ObservedFont& font,CGraphicContext& context,unsigned phase,const char* s,uint32_t color,GLuint& atlas){
 glDisable(GL_BLEND);glDisable(GL_SCISSOR_TEST);glDisable(GL_DEPTH_TEST);glDisable(GL_CULL_FACE);
 glColorMask(GL_TRUE,GL_TRUE,GL_TRUE,GL_TRUE);
 glClearColor(0,0,0,0);glClear(GL_COLOR_BUFFER_BIT);
 // Verify real provider restores a non-default unpack alignment and active unit.
 glActiveTexture((GL_TEXTURE0+1));glPixelStorei(GL_UNPACK_ALIGNMENT,1);
 const auto v=text(s);
 if(!font.Shaped(v))return false;
 font.Draw(context,v,color);glFinish();
 GLint active=0,align=0,program=-1;
 glGetIntegerv(GL_ACTIVE_TEXTURE,&active);glGetIntegerv(GL_UNPACK_ALIGNMENT,&align);
 glGetIntegerv(GL_CURRENT_PROGRAM,&program);
 if(active!=(GL_TEXTURE0+1)||align!=1||program!=0||!kodi_font_platform::Good()||!clean())return false;
 glActiveTexture(GL_TEXTURE0);glPixelStorei(GL_UNPACK_ALIGNMENT,4);
 Bytes want;unsigned visible=0,covered=0;
 if(font.Baseline()!=ref.baseline||!expected(ref,font,s,color,want,visible,covered)||
    font.Vertices()!=4*visible||font.Width(v)!=14.f*v.size()||!kodi_font_platform::Good())return false;
 // Actual FBO readback, not a reconstruction from the expected pixels.
 Bytes got(W*H*4,0x55);
 glPixelStorei(GL_PACK_ALIGNMENT,4);glReadPixels(0,0,W,H,GL_RGBA,GL_UNSIGNED_BYTE,got.data());
 unsigned error=0,backgroundBad=0,actualCovered=0;
 for(unsigned row=0;row<H;++row)for(unsigned col=0;col<W;++col){
  const size_t expect=(row*W+col)*4,actual=((H-1-row)*W+col)*4;
  if(got[actual+3])++actualCovered;
  if(!want[expect+3]&&(got[actual]||got[actual+1]||got[actual+2]||got[actual+3]))++backgroundBad;
  for(unsigned k=0;k<4;++k)error=std::max(error,unsigned(std::abs(int(got[actual+k])-int(want[expect+k]))));
 }
 GLuint id=font.TextureId();const bool same=phase==0||id==atlas;
 if(phase==0)atlas=id;
 const bool ok=id&&same&&glIsTexture(id)&&font.AtlasWidth()&&font.AtlasHeight()&&
   clean()&&error<=2&&backgroundBad==0&&actualCovered==covered;
 OSReport("KODI_FONT_RENDER_PHASE phase=%u glyphs=%u vertices=%u cached=%u atlas=%ux%u id=%u same=%u pixels=%u expected_covered=%u actual_covered=%u max=%u background_bad=%u ok=%u\n",
   phase,visible,font.Vertices(),unsigned(font.Cached()),font.AtlasWidth(),font.AtlasHeight(),id,unsigned(same),unsigned(W*H),covered,actualCovered,error,backgroundBad,unsigned(ok));
 return ok;
}
bool run(){
 Reference ref;if(!ref.Init())return false;
 CGraphicContext context;
 kodi_real_shader_platform::Inputs inputs(context,H);
 CGLShader solid("gl_shader_vert_default.glsl","gl_shader_frag_default.glsl","");
 CGLShader textured("gl_shader_frag_texture.glsl","");
 CGLShader fontShader("gl_shader_frag_fonts.glsl","");
 if(!solid.CompileAndLink()||!textured.CompileAndLink()||!fontShader.CompileAndLink()||
     !solid.OK()||!textured.OK()||!fontShader.OK()||!clean())return false;
 GLuint fbo=0,rgba=0;
 glActiveTexture(GL_TEXTURE0);glGenTextures(1,&rgba);glBindTexture(GL_TEXTURE_2D,rgba);
 glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_NEAREST);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_NEAREST);
 glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA8,W,H,0,GL_RGBA,GL_UNSIGNED_BYTE,nullptr);
 glGenFramebuffers(1,&fbo);glBindFramebuffer(GL_FRAMEBUFFER,fbo);glFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,rgba,0);
 bool ok=rgba&&fbo&&glCheckFramebufferStatus(GL_FRAMEBUFFER)==GL_FRAMEBUFFER_COMPLETE&&clean();
 glViewport(0,0,W,H);
 glMatrixProject.Clear();glMatrixModview.Clear();
 glMatrixProject->LoadIdentity();glMatrixProject->Ortho2D(0,W,H,0);
 glMatrixModview->LoadIdentity();glMatrixProject.Load();glMatrixModview.Load();
 context.SetTransform(TransformMatrix(),1.f,1.f);
 GLuint atlas=0,index=0;unsigned pending=0;
 {
  kodi_texture_platform::Scope textures(context,solid,textured);
  kodi_font_platform::Scope shader(fontShader);
  {
   ObservedFont font;
   ok=ok&&font.Load(kodi_font_base_platform::FixturePath,24,1.f,1.f,false);
   OSReport("KODI_FONT_RENDER_LOAD original=1 baseline=%d atlas_lazy=%u glyphs=14\n",font.Baseline(),unsigned(!font.TextureId()));
   if(ok)ok=draw(ref,font,context,0,first,WHITE,atlas);
   if(ok)ok=draw(ref,font,context,1,second,TINT,atlas);
   if(ok)ok=draw(ref,font,context,2,first,WHITE,atlas);
   index=font.IndexId();
  }
  pending=kodi_texture_platform::PendingReleases();
  const bool deferred=atlas&&glIsTexture(atlas)&&pending>0;
  kodi_texture_platform::FlushReleases();
  CGUIFontTTFGL::DestroyStaticVertexBuffers();
  const bool cleaned=atlas&&index&&!glIsTexture(atlas)&&!glIsBuffer(index)&&kodi_texture_platform::PendingReleases()==0&&kodi_font_platform::Good()&&clean();
  OSReport("KODI_FONT_RENDER_RELEASE deferred=%u pending=%u atlas_freed=%u index_freed=%u\n",unsigned(deferred),pending,unsigned(atlas&&!glIsTexture(atlas)),unsigned(index&&!glIsBuffer(index)));
  ok=ok&&deferred&&cleaned;
 }
 context.RemoveTransform();
 glBindFramebuffer(GL_FRAMEBUFFER,0);glDeleteFramebuffers(1,&fbo);glDeleteTextures(1,&rgba);
 const GLuint p=fontShader.ProgramHandle(),v=fontShader.VertexShader()->Handle(),f=fontShader.PixelShader()->Handle();
 fontShader.Free();solid.Free();textured.Free();
 const bool freed=p&&v&&f&&!glIsProgram(p)&&!glIsShader(v)&&!glIsShader(f)&&!glIsFramebuffer(fbo)&&!glIsTexture(rgba)&&clean();
 OSReport("KODI_FONT_RENDER_CLEANUP shader=%u framebuffer=%u\n",unsigned(p&&!glIsProgram(p)),unsigned(fbo&&!glIsFramebuffer(fbo)));
 return ok&&freed&&kodi_shader_platform::ErrorCount()==0;
}
}
int main(){
 static_assert(sizeof(void*)==4&&__BYTE_ORDER__==__ORDER_BIG_ENDIAN__,"PPC32 big endian");
 WHBProcInit();CServiceBroker::CreateLogging();kodi_shader_platform::InitFileSystem();
 auto context=GX2GL_CreateContext();bool ok=context&&GX2GL_MakeCurrent(context)==0;
 if(ok){GX2GL_SetShaderCacheDirectory(nullptr);ok=run();}
 if(context)GX2GL_DeleteContext(context);
 kodi_shader_platform::ShutdownFileSystem();CServiceBroker::DestroyLogging();spdlog::shutdown();
 WHBProcShutdown();
 OSReport("KODI_FONT_RENDER_%s rc=%u\n",ok?"PASS":"FAIL",unsigned(!ok));return ok?0:1;
}
