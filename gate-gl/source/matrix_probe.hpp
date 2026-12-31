// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include "rendering/MatrixGL.h"
#include "utils/TransformMatrix.h"
#include <cmath>
#include <cstdint>

namespace kodi_matrix_gate
{
// Oracolo indipendente: elementi column-major, proiezione e ordine S*T.
inline bool equal(const CMatrixGL& matrix, const float (&expected)[16])
{
  const float* p=matrix;
  for(unsigned i=0;i<16;++i)
    if(!std::isfinite(p[i]) || std::fabs(p[i]-expected[i])>1.e-5f) return false;
  return true;
}
inline bool near(float a,float b)
{
  return std::isfinite(a) && std::fabs(a-b)<=1.e-5f;
}
inline unsigned probe()
{
  static_assert(alignof(CMatrixGL)>=16,"allineamento originale");
  CMatrixGL m,projection;
  m.LoadIdentity();
  const float identity[16]={1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1};
  if(reinterpret_cast<std::uintptr_t>(static_cast<const float*>(m))%16 || !equal(m,identity)) return 1;
  m.Scalef(2,3,4);m.Translatef(5,7,9);
  const float st[16]={2,0,0,0,0,3,0,0,0,0,4,0,10,21,36,1};
  if(!equal(m,st))return 2;
  m.LoadIdentity();m.Translatef(5,7,9);m.Scalef(2,3,4);
  const float ts[16]={2,0,0,0,0,3,0,0,0,0,4,0,5,7,9,1};
  if(!equal(m,ts))return 3;
  // Rotatef originale usa radianti, non gradi.
  m.LoadIdentity();m.Rotatef(1.5707963267948966f,0,0,1);
  const float rotate[16]={0,1,0,0,-1,0,0,0,0,0,1,0,0,0,0,1};
  if(!equal(m,rotate))return 4;
  m.LoadIdentity();projection.LoadIdentity();projection.Ortho(0,32,32,0,-1,1);
  const GLint viewport[4]={0,0,32,32};float x=0,y=0,z=0;
  if(!CMatrixGL::Project(8,8,0,m,projection,viewport,&x,&y,&z)
     ||!near(x,8)||!near(y,24)||!near(z,.5f))return 5;
  m.Translatef(4,2,0);
  if(!CMatrixGL::Project(8,8,0,m,projection,viewport,&x,&y,&z)
     ||!near(x,12)||!near(y,22)||!near(z,.5f))return 6;
  CMatrixGL zero(0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0);
  x=123;y=456;z=789;
  if(CMatrixGL::Project(1,2,3,zero,projection,viewport,&x,&y,&z)
     ||x!=123||y!=456||z!=789)return 7;
  const CMatrixGL converted(TransformMatrix::CreateTranslation(3,4,5));
  const float translation[16]={1,0,0,0,0,1,0,0,0,0,1,0,3,4,5,1};
  if(!equal(converted,translation))return 8;
  CMatrixGLStack stack;stack->LoadIdentity();stack.Push();stack->Scalef(2,3,4);
  stack.PopLoad();
  if(!equal(stack.Get(),identity))return 9;
  m.LoadIdentity();m.LookAt(0,0,5,0,0,0,0,1,0);
  const float camera[16]={1,0,0,0,0,1,0,0,0,0,1,0,0,0,-5,1};
  if(!equal(m,camera))return 10;
  m.LoadIdentity();projection.LoadIdentity();projection.Frustum(-1,1,-1,1,1,10);
  if(!CMatrixGL::Project(0,0,-1,m,projection,viewport,&x,&y,&z)
     ||!near(x,16)||!near(y,16)||!near(z,0))return 11;
  if(!CMatrixGL::Project(0,0,-10,m,projection,viewport,&x,&y,&z)
     ||!near(x,16)||!near(y,16)||!near(z,1))return 12;
  return 0;
}
} // namespace kodi_matrix_gate
