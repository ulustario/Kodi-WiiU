#!/usr/bin/env python3
"""Diagnostica temporanea dei metadati dei due provider, vincolata ai blob upstream."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

SPECS = [
    ("cafe", "fc444366ecf038914385e88dc2cc7903ef058a67",
     "cafecompiler/cafe_compiler.cpp", "28604112632e2ec42b5689b2a914a55088fba98a",
     [
  [
    "#include \"cafe_compiler.h\"\n",
    "#include \"cafe_compiler.h\"\n#include <coreinit/debug.h>\n"
  ],
  [
    "   nir_build_program_resource_list(&m_ctx->Const, state.shader_program, false);\n",
    "   nir_build_program_resource_list(&m_ctx->Const, state.shader_program, false);\n   unsigned inputs = 0, uniforms = 0;\n   nir_foreach_variable_with_modes(variable, state.nir, nir_var_shader_in) {\n      ++inputs;\n   }\n   nir_foreach_variable_with_modes(variable, state.nir, nir_var_uniform) {\n      ++uniforms;\n   }\n   OSReport(\"KODI_PROVIDER frontend stage=%u program=%p nir=%p resources=%u inputs=%u uniforms=%u\\n\",\n            (unsigned)state.stage, (void*)state.shader_program, (void*)state.nir,\n            (unsigned)state.shader_program->data->NumProgramResourceList, inputs, uniforms);\n"
  ],
  [
    "   std::vector<int> block_to_output(program->info.num_ubos, -1);\n",
    "   std::vector<int> block_to_output(program->info.num_ubos, -1);\n   unsigned input_resources=0, uniform_resources=0;\n   for (unsigned i=0; i<shader_program->data->NumProgramResourceList; ++i) {\n      const auto type=shader_program->data->ProgramResourceList[i].Type;\n      input_resources += type==GL_PROGRAM_INPUT;\n      uniform_resources += type==GL_UNIFORM || type==GL_BUFFER_VARIABLE;\n   }\n   OSReport(\"KODI_PROVIDER reflection_in stage=%u resources=%u input_rows=%u uniform_rows=%u\\n\",\n            (unsigned)stage,(unsigned)shader_program->data->NumProgramResourceList,\n            input_resources,uniform_resources);\n"
  ],
  [
    "                return a.name < b.name;\n             });\n\n   return true;\n}",
    "                return a.name < b.name;\n             });\n   OSReport(\"KODI_PROVIDER reflection_out stage=%u attrs=%u uniforms=%u samplers=%u blocks=%u\\n\",\n            (unsigned)stage,(unsigned)reflection.attributes.size(),(unsigned)reflection.uniforms.size(),\n            (unsigned)reflection.samplers.size(),(unsigned)reflection.blocks.size());\n\n   return true;\n}"
  ],
  [
    "   FillVertexRegisters(state.pipe_shader, state.vertex_semantics, *output);\n",
    "   FillVertexRegisters(state.pipe_shader, state.vertex_semantics, *output);\n   OSReport(\"KODI_PROVIDER gx2_vs shader=%p attrs=%u uniforms=%u samplers=%u bytes=%u\\n\",\n            (void*)output.get(),(unsigned)output->attribVarCount,(unsigned)output->uniformVarCount,\n            (unsigned)output->samplerVarCount,(unsigned)output->size);\n"
  ],
  [
    "   FillPixelRegisters(state.pipe_shader, *output);\n",
    "   FillPixelRegisters(state.pipe_shader, *output);\n   OSReport(\"KODI_PROVIDER gx2_ps shader=%p uniforms=%u samplers=%u bytes=%u\\n\",\n            (void*)output.get(),(unsigned)output->uniformVarCount,\n            (unsigned)output->samplerVarCount,(unsigned)output->size);\n"
  ],
  [
    "      if (shader_program)\n         standalone_destroy_shader_program(shader_program);\n",
    "      if (shader_program) {\n         OSReport(\"KODI_PROVIDER frontend_destroy stage=%u program=%p\\n\",(unsigned)stage,(void*)shader_program);\n         standalone_destroy_shader_program(shader_program);\n      }\n"
  ]
]),
    ("gx2gl", "25fb14263e510e44e42ee523c5619dbfd0cd866e",
     "src/core/gl_shader.cpp","d80c7f5407e55cbcb3bc03f7b1256ac2dce41731",
     [
  [
    "  if (binary) ++binary->reference_count;\n",
    "  if (binary) {\n    ++binary->reference_count;\n    OSReport(\"KODI_PROVIDER retain binary=%p refs=%u\\n\",(void*)binary,(unsigned)binary->reference_count);\n  }\n"
  ],
  [
    "  if (--binary->reference_count != 0) return;\n",
    "  --binary->reference_count;\n  OSReport(\"KODI_PROVIDER release binary=%p refs=%u vs=%p ps=%p\\n\",(void*)binary,\n           (unsigned)binary->reference_count,(void*)binary->vertex_shader,(void*)binary->pixel_shader);\n  if (binary->reference_count != 0) return;\n"
  ],
  [
    "  if (shader->compile_succeeded) {\n    shader->compiled_binary = new_binary;\n",
    "  if (shader->compile_succeeded) {\n    OSReport(\"KODI_PROVIDER compile shader=%u binary=%p vs=%p va=%u vu=%u ps=%p pu=%u\\n\",\n             (unsigned)s,(void*)new_binary,(void*)new_binary->vertex_shader,\n             new_binary->vertex_shader?(unsigned)new_binary->vertex_shader->attribVarCount:0u,\n             new_binary->vertex_shader?(unsigned)new_binary->vertex_shader->uniformVarCount:0u,\n             (void*)new_binary->pixel_shader,new_binary->pixel_shader?(unsigned)new_binary->pixel_shader->uniformVarCount:0u);\n    shader->compiled_binary = new_binary;\n"
  ],
  [
    "  prog->owned_group.pixelShader = pixel_shader->compiled_pixel_shader;\n\n  if (!initialize_program_from_group",
    "  prog->owned_group.pixelShader = pixel_shader->compiled_pixel_shader;\n  OSReport(\"KODI_PROVIDER pre_link program=%u vs=%p va=%u vu=%u ps=%p pu=%u\\n\",\n           (unsigned)p,(void*)prog->owned_group.vertexShader,\n           (unsigned)prog->owned_group.vertexShader->attribVarCount,(unsigned)prog->owned_group.vertexShader->uniformVarCount,\n           (void*)prog->owned_group.pixelShader,(unsigned)prog->owned_group.pixelShader->uniformVarCount);\n\n  if (!initialize_program_from_group"
  ],
  [
    "  apply_uniform_initializers(p, pixel_shader->source);\n}\nvoid _gl_UseProgram",
    "  apply_uniform_initializers(p, pixel_shader->source);\n  OSReport(\"KODI_PROVIDER post_link program=%u linked=%u vs=%p ps=%p attrs=%u uniforms=%u\\n\",\n           (unsigned)p,(unsigned)prog->linked,(void*)prog->group->vertexShader,(void*)prog->group->pixelShader,\n           (unsigned)get_active_attribute_count(prog),(unsigned)get_active_uniform_count(prog));\n}\nvoid _gl_UseProgram"
  ]
])
]

def git(root, *args):
    return subprocess.check_output(["git","-C",str(root),*args])

def digest(data):
    return hashlib.sha256(data).hexdigest()

def stage(root, spec, verify):
    name,pin,path,blob,edits=spec
    if git(root,"rev-parse","HEAD").decode().strip()!=pin:
        raise ValueError(f"{name}: pin inatteso")
    if git(root,"rev-parse",f"HEAD:{path}").decode().strip()!=blob:
        raise ValueError(f"{name}: blob originale inatteso")
    raw=git(root,"show",f"HEAD:{path}")
    patched=raw
    for old,new in edits:
        old,new=old.encode(),new.encode()
        if patched.count(old)!=1:
            raise ValueError(f"{name}: ancora inattesa {old[:80]!r}")
        patched=patched.replace(old,new,1)
    target=root/path
    current=target.read_bytes()
    modified=git(root,"diff","--name-only","-z","HEAD","--").split(b"\0")
    modified=[p.decode() for p in modified if p]
    allowed=[path] if verify else []
    if modified!=allowed or current!=(patched if verify else raw):
        raise ValueError(f"{name}: sorgenti non corrispondenti allo staging dichiarato: {modified}")
    if not verify:
        target.write_bytes(patched)
    return dict(provider=name,commit=pin,path=path,original_git_blob=blob,
                original_sha256=digest(raw),staged_sha256=digest(patched),edits=len(edits))

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("cafe",type=Path)
    parser.add_argument("gx",type=Path)
    parser.add_argument("manifest",type=Path)
    parser.add_argument("--verify",action="store_true")
    args=parser.parse_args()
    records=[stage(root,spec,args.verify) for root,spec in zip((args.cafe,args.gx),SPECS)]
    report=json.dumps(records,indent=2,sort_keys=True)+"\n"
    if args.verify:
        if args.manifest.read_text()!=report:
            raise ValueError("Manifest trace non corrispondente")
    else:
        args.manifest.parent.mkdir(parents=True,exist_ok=True)
        args.manifest.write_text(report)
    print("KODI_PROVIDER_STAGE_VERIFIED (solo diagnostica)")

if __name__=="__main__":
    main()
