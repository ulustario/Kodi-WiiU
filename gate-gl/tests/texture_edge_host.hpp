// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include "guilib/TextureFormats.h"
// Proiezione dichiarativa dei soli campi/metodi CPU originali usati dal
// corpo ClampToEdge. Non è una CTexture completa, non crea GPU/servizi.
struct CTexture{
 unsigned int m_imageWidth,m_imageHeight,m_textureWidth,m_textureHeight;
 unsigned char* m_pixels;
 XB_FMT m_format;
 void ClampToEdge();
 unsigned int GetPitch(unsigned int width) const;
 unsigned int GetRows(unsigned int height) const;
 unsigned int GetBlockSize() const;
};
