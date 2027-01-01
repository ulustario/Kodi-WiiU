#!/usr/bin/env python3
"""Narrow source-pinned CPython configure admission for the genuine Wii U target.
No Linux pretence, no invented POSIX capability, no entropy stub.
"""
import argparse
import hashlib
from pathlib import Path


def sha(data): return hashlib.sha256(data).hexdigest()


def patch(text):
    # The first switch identifies the actual operating system; the second
    # identifies the host architecture for cross sysconfig. Both reject eabi.
    first = '\t*-*-vxworks*)\n\t    ac_sys_system=VxWorks\n\t    ;;'
    second = '\t*-*-vxworks*)\n\t\t_host_cpu=$host_cpu\n\t\t;;'
    if text.count(first) != 1 or text.count(second) != 1:
        raise ValueError('Unexpected CPython 3.11.7 cross-platform switches')
    text = text.replace(first, first + '\n\tpowerpc-*-eabi)\n\t\tac_sys_system=WiiU\n\t\t;;', 1)
    text = text.replace(second, second + '\n\tpowerpc-*-eabi)\n\t\t_host_cpu=$host_cpu\n\t\t;;', 1)
    return text


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path)
    p.add_argument('proof', type=Path)
    a = p.parse_args()
    proofs = []
    pins = {
        'configure': '7ef4a33d2f8dc47110d38c58961a0f935b2fc5e29b36a1a0fe813cb4e451cf37',
        'configure.ac': '6813283520b6ec1ae91be753bed7820e903608ebe29b6b61457e48fed9223dab',
    }
    for name, expected in pins.items():
        path = a.source / name
        before = path.read_bytes()
        if sha(before) != expected: raise ValueError('Wrong source hash ' + name)
        after = patch(before.decode()).encode()
        path.write_bytes(after)
        proofs += [f'{name} original_sha256={sha(before)} staged_sha256={sha(after)}']
    # devkitPPC newlib (strict C11) exposes ssize_t but not the POSIX
    # SSIZE_MAX macro. Keep the genuine typedef and use the same intptr_t
    # limit already used in CPython's immediately following equal-size branch.
    port = a.source / 'Include/pyport.h'
    before = port.read_bytes()
    if sha(before) != 'f8fa1c9299295b22feae7654cdae6122a27f6db0f4eb158c53b7677105bed4f0':
        raise ValueError('Wrong source hash Include/pyport.h')
    needle = b'#   define PY_SSIZE_T_MAX SSIZE_MAX\n'
    if before.count(needle) != 1:
        raise ValueError('Unexpected CPython 3.11.7 ssize_t limit')
    replacement = (b'#   if defined(__WIIU__) && !defined(SSIZE_MAX) && SIZEOF_VOID_P == SIZEOF_SIZE_T\n'
                   b'#       define PY_SSIZE_T_MAX INTPTR_MAX\n'
                   b'#   else\n'
                   b'#       define PY_SSIZE_T_MAX SSIZE_MAX\n'
                   b'#   endif\n')
    after = before.replace(needle, replacement, 1)
    port.write_bytes(after)
    proofs += [f'Include/pyport.h original_sha256={sha(before)} staged_sha256={sha(after)}']
    # Explicit exclusion of network/crypto, dynamic native add-on loading and
    # subprocess in this offline proof. Required CPython bootstrap modules are not replaced.
    setup = a.source / 'Modules/Setup.local'
    if setup.exists(): raise ValueError('Unexpected Modules/Setup.local already present')
    modules = '*disabled*\n_socket _ssl _hashlib _ctypes _posixsubprocess _multiprocessing _posixshmem\n'
    setup.write_text(modules)
    proofs += ['Modules/Setup.local sha256=' + sha(modules.encode()), 'DYNLOADFILE=dynload_stub.o (configure environment)', 'No capability macros fabricated; no RNG replacement.']
    a.proof.write_text('\n'.join(proofs) + '\n')

if __name__ == '__main__':
    main()
