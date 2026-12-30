#!/usr/bin/env python3
"""Genera header dai nove shader Kodi effettivi al pin, senza copiarli nel repository."""
import argparse
import hashlib
import pathlib
import subprocess

PIN = "a3a448d26b8d560a65655dab2cd122994dc4e146"
PREFIX = "system/shaders/GL/1.5/"
VERTICES = ["gl_shader_vert_default", "gl_shader_vert"]
FRAGMENTS = ["gl_shader_frag_default", "gl_shader_frag_texture", "gl_shader_frag_texture_lim",
             "gl_shader_frag_multi", "gl_shader_frag_fonts", "gl_shader_frag_texture_noblend",
             "gl_shader_frag_multi_blendcolor"]

def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args])

def generate(root):
    if git(root, "rev-parse", "HEAD").decode().strip() != PIN:
        raise RuntimeError("Pin Kodi errato")
    result = ["// Generato da Kodi 21.3, commit " + PIN,
              "// SPDX-License-Identifier: GPL-2.0-or-later",
              "#pragma once"]
    manifest = []
    for name in VERTICES + FRAGMENTS:
        path = PREFIX + name + ".glsl"
        actual = git(root, "show", PIN + ":" + path)
        if not actual.startswith(b"#version 150\n") or b"\0" in actual:
            raise RuntimeError("Sorgente GLSL inatteso: " + path)
        if (root / path).read_bytes() != actual:
            raise RuntimeError("Checkout modificato: " + path)
        manifest.append(hashlib.sha256(actual).hexdigest() + "  " + path)
        # Escape byte per byte, senza modifica del sorgente/terminatori.
        # Array char statico, bytes ASCII verificati.
        actual.decode("ascii")
        literals = [str(x) for x in actual] + ["0"]
        result.append("static constexpr char " + name + "[] = {")
        result.extend("  " + ",".join(literals[i:i+24]) + "," for i in range(0,len(literals),24))
        result.append("};")
    result += ["struct KodiGuiSource { const char* vertex; const char* fragment; };",
               "static constexpr KodiGuiSource kodi_gui_sources[] = {"]
    for i, fragment in enumerate(FRAGMENTS):
        result.append("  {" + VERTICES[0 if i==0 else 1] + "," + fragment + "},")
    result.append("};")
    return "\n".join(result)+"\n", "\n".join(manifest)+"\n"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("checkout", type=pathlib.Path)
    parser.add_argument("header", type=pathlib.Path)
    parser.add_argument("manifest", type=pathlib.Path)
    args = parser.parse_args()
    header, manifest = generate(args.checkout)
    args.header.write_text(header, encoding="ascii")
    args.manifest.write_text(manifest, encoding="ascii")

if __name__ == "__main__":
    main()
