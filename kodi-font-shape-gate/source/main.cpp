// SPDX-License-Identifier: GPL-2.0-or-later
#include "original_font_shape.h"
#include <ft2build.h>
#include FT_FREETYPE_H
#include FT_GLYPH_H
#include <harfbuzz/hb-ft.h>
#include <array>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <vector>
#include <string>
namespace {
constexpr unsigned fontBytes=3488;
struct FTState {
 FT_Library library=nullptr;FT_Face face=nullptr;hb_font_t* hb=nullptr;
 bool Start(const uint8_t* bytes,size_t size){
  if(FT_Init_FreeType(&library)||FT_New_Memory_Face(library,bytes,size,0,&face)||
     FT_Set_Char_Size(face,0,24*64,72,72))return false;
  hb=hb_ft_font_create(face,nullptr);return hb&&face->units_per_EM==1000&&face->num_glyphs==14;
 }
 ~FTState(){if(hb)hb_font_destroy(hb);if(face)FT_Done_Face(face);if(library)FT_Done_FreeType(library);}
};
uint32_t crc32(const uint8_t* bytes,size_t count){
 uint32_t v=0xffffffff;
 for(size_t i=0;i<count;++i){v^=bytes[i];for(unsigned j=0;j<8;++j)v=(v>>1)^((v&1)?0xedb88320:0);}
 return v^0xffffffff;
}
struct Raster {
 unsigned width=0,rows=0,pitch=0,sum=0;uint32_t crc=0;int left=0,top=0;long advance=0;
 bool operator==(const Raster& a)const{return width==a.width&&rows==a.rows&&pitch==a.pitch&&sum==a.sum&&crc==a.crc&&left==a.left&&top==a.top&&advance==a.advance;}
};
bool Render(FT_Face face,unsigned id,Raster& r){
 // Stessa sequenza FreeType del metodo Kodi CacheCharacter (stile normale).
 if(FT_Load_Glyph(face,id,FT_LOAD_TARGET_LIGHT))return false;
 r.advance=face->glyph->advance.x;FT_Glyph glyph=nullptr;
 if(FT_Get_Glyph(face->glyph,&glyph))return false;
 if(FT_Glyph_To_Bitmap(&glyph,FT_RENDER_MODE_NORMAL,nullptr,1)){FT_Done_Glyph(glyph);return false;}
 auto* bit=reinterpret_cast<FT_BitmapGlyph>(glyph);const auto& b=bit->bitmap;
 r.width=b.width;r.rows=b.rows;r.pitch=unsigned(b.pitch);r.left=bit->left;r.top=bit->top;
 bool valid=b.width>0&&b.rows>0&&b.width<=16&&b.rows<=24&&b.pitch==int(b.width)&&b.pixel_mode==FT_PIXEL_MODE_GRAY&&b.buffer&&r.advance>0;
 if(valid){const auto n=size_t(b.width)*b.rows;for(size_t i=0;i<n;++i)r.sum+=b.buffer[i];r.crc=crc32(b.buffer,n);valid=r.sum>0;}
 FT_Done_Glyph(glyph);return valid;
}
unsigned expected(wchar_t c){
 switch(c){case L' ':return 1;case L'.':return 2;case L'4':return 3;case L'a':return 4;case L'd':return 5;
 case L'e':return 6;case L'f':return 7;case L'l':return 8;case L'm':return 9;case L'o':return 10;
 case L'p':return 11;case L'r':return 12;case L's':return 13;default:return 0;}
}
bool Shape(FTState& state,const wchar_t* name,unsigned index){
 CGUIFontTTF shaper(state.hb);vecText plain,styled;
 const std::wstring text(name);
 CGUITextLayout::AppendToUTF32(text,0,plain);
 CGUITextLayout::AppendToUTF32(text,0x01000000,styled);
 if(plain.size()!=text.size()||styled.size()!=text.size())return false;
 const auto glyphs=shaper.GetHarfBuzzShapedGlyphs(plain),style=shaper.GetHarfBuzzShapedGlyphs(styled);
 if(glyphs.size()!=text.size()||style.size()!=text.size())return false;
 int advance=0;
 for(unsigned i=0;i<glyphs.size();++i){
  const auto& g=glyphs[i];const auto& s=style[i];const unsigned want=expected(text[i]);
  if(!want||plain[i]!=unsigned(text[i])||styled[i]!=(unsigned(text[i])|0x01000000)||
     FT_Get_Char_Index(state.face,text[i])!=want||g.m_glyphInfo.codepoint!=want||g.m_glyphInfo.cluster!=i||
     s.m_glyphInfo.codepoint!=want||s.m_glyphInfo.cluster!=i||
     g.m_glyphPosition.x_advance<=0||g.m_glyphPosition.y_advance||g.m_glyphPosition.x_offset||g.m_glyphPosition.y_offset||
     s.m_glyphPosition.x_advance!=g.m_glyphPosition.x_advance||s.m_glyphPosition.y_advance||s.m_glyphPosition.x_offset||s.m_glyphPosition.y_offset)return false;
  advance+=g.m_glyphPosition.x_advance;
  std::printf("KODI_FONT_SHAPE name=%u index=%u glyph=%u cluster=%u advance=%d styled=1\n",index,i,want,i,g.m_glyphPosition.x_advance);
 }
 std::printf("KODI_FONT_NAME name=%u glyphs=%u advance=%d original=1\n",index,unsigned(glyphs.size()),advance);
 return true;
}
bool Run(const uint8_t* bytes,size_t size){
 if(size!=fontBytes)return false;
 FTState state;if(!state.Start(bytes,size))return false;
 int maj=0,min=0,patch=0;FT_Library_Version(state.library,&maj,&min,&patch);
 if(maj!=2||min!=13||patch!=2||!hb_version_atleast(8,3,0)||std::strcmp(hb_version_string(),"8.3.0"))return false;
 std::printf("KODI_FONT_LIBS ft=%d.%d.%d hb=%s units=1000 glyphs=14\n",maj,min,patch,hb_version_string());
 CGUIFontTTF shaper(state.hb);
 if(!shaper.GetHarfBuzzShapedGlyphs({}).empty()||FT_Get_Char_Index(state.face,L'Z')!=0)return false;
 std::printf("KODI_FONT_NEGATIVE empty_shape=1 missing_glyph=1\n");
 if(!Shape(state,L"malformed.mp4",0)||!Shape(state,L"sample.mp4",1))return false;
 for(unsigned id=2;id<14;++id){
  Raster a{},b{};if(!Render(state.face,id,a)||!Render(state.face,id,b)||!(a==b))return false;
  std::printf("KODI_FONT_RASTER glyph=%u width=%u rows=%u pitch=%u left=%d top=%d advance=%ld coverage=%u crc=%08x repeat=1\n",
   id,a.width,a.rows,a.pitch,a.left,a.top,a.advance,a.sum,unsigned(a.crc));
 }
 std::printf("KODI_FONT_PASS names=2 glyphs=23 raster=12 actual_ft_hb=1 original_shape=1\n");return true;
}
}
int main(int argc,char** argv){
 if(argc!=2)return 2;
 std::FILE* file=std::fopen(argv[1],"rb");if(!file)return 1;
 std::array<uint8_t,fontBytes+1> bytes{};
 size_t len=std::fread(bytes.data(),1,bytes.size(),file);
 const bool read=std::feof(file)&&!std::ferror(file);
 const bool closed=std::fclose(file)==0;
 return read&&closed&&Run(bytes.data(),len)?0:1;
}
