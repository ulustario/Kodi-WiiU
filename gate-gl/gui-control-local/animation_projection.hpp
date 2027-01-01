// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include "guilib/TextureManager.h"
#include <cstdint>
// Solo campo e metodi originali usati nel test CPU; non layout CGUITexture.
class CGUITexture {
public:
 bool UpdateAnimFrame(unsigned int currentTime);
 void ResetAnimState();
 int m_currentLoop;
 unsigned int m_currentFrame;
 uint32_t m_lasttime;
 CTextureArray m_texture;
};
