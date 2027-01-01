// SPDX-License-Identifier: GPL-2.0-or-later
// Explicit real shader/GL-state boundary; no fabricated render/window services.
#include "font_gl_platform.hpp"
#include <cstdlib>
namespace kodi_font_platform {
namespace {
CGLShader* shader=nullptr;
GLuint vao=0;
bool drawing=false,failed=false;
GLint oldVao=0,oldArray=0,oldActive=0,oldTexture=0,oldUnpackBuffer=0;
GLint oldAlignment=0,oldRowLength=0,oldSkipRows=0,oldSkipPixels=0;
bool Check() {
 if(glGetError()!=GL_NO_ERROR)failed=true;
 return !failed;
}
void Restore() {
 glBindVertexArray(static_cast<GLuint>(oldVao));
 glBindBuffer(GL_ARRAY_BUFFER,static_cast<GLuint>(oldArray));
 glBindBuffer(GL_PIXEL_UNPACK_BUFFER,static_cast<GLuint>(oldUnpackBuffer));
 glPixelStorei(GL_UNPACK_ALIGNMENT,oldAlignment);
 glPixelStorei(GL_UNPACK_ROW_LENGTH,oldRowLength);
 glPixelStorei(GL_UNPACK_SKIP_ROWS,oldSkipRows);
 glPixelStorei(GL_UNPACK_SKIP_PIXELS,oldSkipPixels);
 glActiveTexture(GL_TEXTURE0);
 glBindTexture(GL_TEXTURE_2D,static_cast<GLuint>(oldTexture));
 glActiveTexture(static_cast<GLenum>(oldActive));
 Check();
}
}
Scope::Scope(CGLShader& real) {
 if(shader||drawing||vao)std::abort();
 shader=&real;failed=false;
 glGenVertexArrays(1,&vao);
 if(!vao||!Check())failed=true;
}
Scope::~Scope() {
 if(!shader||drawing)std::abort();
 if(vao)glDeleteVertexArrays(1,&vao);
 vao=0;shader=nullptr;
 Check();
}
bool EnableShader() {
 if(!shader||drawing||!vao||failed)return false;
 GLint current=0;glGetIntegerv(GL_CURRENT_PROGRAM,&current);
 if(current!=0)return RejectAtlas();
 glGetIntegerv(GL_VERTEX_ARRAY_BINDING,&oldVao);
 glGetIntegerv(GL_ARRAY_BUFFER_BINDING,&oldArray);
 glGetIntegerv(GL_ACTIVE_TEXTURE,&oldActive);
 glGetIntegerv(GL_PIXEL_UNPACK_BUFFER_BINDING,&oldUnpackBuffer);
 glGetIntegerv(GL_UNPACK_ALIGNMENT,&oldAlignment);
 glGetIntegerv(GL_UNPACK_ROW_LENGTH,&oldRowLength);
 glGetIntegerv(GL_UNPACK_SKIP_ROWS,&oldSkipRows);
 glGetIntegerv(GL_UNPACK_SKIP_PIXELS,&oldSkipPixels);
 glActiveTexture(GL_TEXTURE0);glGetIntegerv(GL_TEXTURE_BINDING_2D,&oldTexture);
 glBindVertexArray(vao);glBindBuffer(GL_PIXEL_UNPACK_BUFFER,0);
 glPixelStorei(GL_UNPACK_ALIGNMENT,4);
 glPixelStorei(GL_UNPACK_ROW_LENGTH,0);
 glPixelStorei(GL_UNPACK_SKIP_ROWS,0);
 glPixelStorei(GL_UNPACK_SKIP_PIXELS,0);
 if(!Check()||!shader->Enable()) {failed=true;shader->Disable();Restore();return false;}
 GLint program=0,valid=0;
 glGetIntegerv(GL_CURRENT_PROGRAM,&program);
 glGetProgramiv(shader->ProgramHandle(),GL_VALIDATE_STATUS,&valid);
 if(program!=static_cast<GLint>(shader->ProgramHandle())||valid!=GL_TRUE||
    shader->GetPosLoc()<0||shader->GetColLoc()<0||shader->GetCord0Loc()<0||!Check()){
  failed=true;shader->Disable();Restore();return false;
 }
 drawing=true;return true;
}
void DisableShader() {
 if(!drawing||!shader)std::abort();
 shader->Disable();drawing=false;
 Restore();
}
bool IsDrawing(){return drawing;}
GLint ShaderGetPos(){return drawing?shader->GetPosLoc():-1;}
GLint ShaderGetCol(){return drawing?shader->GetColLoc():-1;}
GLint ShaderGetCoord0(){return drawing?shader->GetCord0Loc():-1;}
void VerifyGLState(){Check();}
bool RejectAtlas(){failed=true;return false;}
bool Good(){return shader&&!drawing&&Check();}
}
