# Native CPython reusable base package

The existing Python gates build the same 145-member offline CPython 3.11.7
PowerPC archive before compiling a separate small test or extension. The
recorded binary-module native job `164590565449` spent approximately 52 s on
host CPython/freezer and core proof, 20 s on cross configure/ABI checks, 21 s
on compiling the target archive, and 5 s on the extra binary modules and
link. These are one measured run, not a performance guarantee.

This first producer runs the unchanged genuine core build and installs only:

- `lib/libpython3.11.a`;
- exact prepared `.h` files and target `include/pyconfig.h`;
- the original version pin/license and a manifest of every byte.

The manifest binds the version/archive SHA-512, source/preparation scripts,
container digest, compiler/binutils/newlib/WUT identities, configuration
flags, member names and file SHA-256 values. The package excludes build
objects outside the archive, toolchain installations, logs, temporary files,
RPX/WUHB, host interpreter and unrelated modules. The original linked core
RPX and evidence are separate build artifacts. Native package size is
reported from the measured payload; the previous gates did not retain the
archive itself. The prepared original Include tree is about 1.3 MiB locally.

**Build-only until qualified.** The producer does not save a cache. A
subsequent qualification must pin this exact producer artifact and archive,
run the exact original linked core RPX on both qualified emulator CPU modes,
check the original strict guest/teardown oracle, and only then save the
installed package under the exact identity key. No broad restore keys. Cache
consumers must verify that independently pinned manifest, hashes and native
member ABI before use and compare fresh cross-configure/headers using
`package.py verify --source ... --target ...`. If identity differs, build
fresh and qualify again. A new static module profile is not interchangeable
with the base: compile its original registration/object files using the
fresh configuration, apply only the intended member replacements/additions
to a private copy of the archive, and retest that variant. Do not edit the
shared cache. A possible future host-freezer cache requires a separate host
ABI and original build-tool dependency qualification; it is deliberately not
included in this first package.

No network/entropy/add-on/physical console capability is demonstrated here.
