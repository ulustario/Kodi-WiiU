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


# These four stock PY_CHECK_FUNC calls tested only a declaration, not a
# definition. Native CI proved the declarations exist but the final linker
# cannot resolve them. Probe the actual link, never force a cache result.
LINK_PROBED_OS_APIS = ('chroot', 'fchdir', 'fdatasync', 'setgroups')


def patch_link_checks(text, generated):
    if generated:
        for name in LINK_PROBED_OS_APIS:
            first = f'if ${{ac_cv_func_{name}+:}} false; then :'
            last = f'result: $ac_cv_func_{name}'
            if text.count(first) != 1 or text.count(last) != 1:
                raise ValueError(f'Unexpected CPython 3.11.7 {name} probe')
            begin = text.index(first)
            end = text.index(last, begin)
            block = text[begin:end]
            edits = (
                (f'void *x={name}', f'void *volatile x=(void *){name}; return x == 0'),
                ('if ac_fn_c_try_compile "$LINENO"; then :', 'if ac_fn_c_try_link "$LINENO"; then :'),
                ('rm -f core conftest.err conftest.$ac_objext conftest.$ac_ext',
                 'rm -f core conftest.err conftest.$ac_objext ' + chr(92) + '\n    conftest$ac_exeext conftest.$ac_ext'),
            )
            for old, new in edits:
                if block.count(old) != 1:
                    raise ValueError(f'Unexpected CPython 3.11.7 {name} probe body')
                block = block.replace(old, new, 1)
            text = text[:begin] + block + text[end:]
    else:
        first = 'dnl PY_CHECK_FUNC(FUNCTION, [INCLUDES], [AC_DEFINE-VAR])\nAC_DEFUN([PY_CHECK_FUNC],'
        last = '# For some functions, having a definition is not sufficient, since'
        # The second definition is the one adjacent to the four OS API probes.
        if text.count(first) != 2 or text.count(last) != 1:
            raise ValueError('Unexpected CPython 3.11.7 PY_CHECK_FUNC definition')
        begin = text.rindex(first)
        end = text.index(last, begin)
        macro = text[begin:end]
        edits = (('PY_CHECK_FUNC', 'PY_CHECK_LINK_FUNC'),
                 ('AC_COMPILE_IFELSE', 'AC_LINK_IFELSE'),
                 ('void *x=$1', 'void *volatile x=(void *)$1; return x == 0'))
        for old, new in edits:
            expected = 2 if old == 'PY_CHECK_FUNC' else 1
            if macro.count(old) != expected:
                raise ValueError('Unexpected stock function macro body')
            macro = macro.replace(old, new)
        text = text[:end] + macro + text[end:]
        for name in LINK_PROBED_OS_APIS:
            old = f'PY_CHECK_FUNC([{name}],'
            if text.count(old) != 1:
                raise ValueError(f'Unexpected source call for {name}')
            text = text.replace(old, f'PY_CHECK_LINK_FUNC([{name}],', 1)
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
        after = patch_link_checks(patch(before.decode()), name == 'configure').encode()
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
    # Target has sys/resource.h but not core-dump resource-limit APIs.
    # Only the intentional crash-test helper uses these calls; normal
    # faulthandler and all non-WiiU behavior remain unchanged.
    fault = a.source / 'Modules/faulthandler.c'
    before = fault.read_bytes()
    if sha(before) != '17a569295fab9ee537c4a6e46834e47bb66e117f7a2beb40653294639499cdd8':
        raise ValueError('Wrong source hash Modules/faulthandler.c')
    needle = b'#ifdef HAVE_SYS_RESOURCE_H\n    struct rlimit rl;'
    if before.count(needle) != 1:
        raise ValueError('Unexpected CPython 3.11.7 crash-test resource guard')
    after = before.replace(needle,
        b'#if defined(HAVE_SYS_RESOURCE_H) && (!defined(__WIIU__) || defined(RLIMIT_CORE))\n    struct rlimit rl;', 1)
    fault.write_bytes(after)
    proofs += [f'Modules/faulthandler.c original_sha256={sha(before)} staged_sha256={sha(after)}']
    # Genuine path statvfs is available; descriptor fstatvfs is not. The
    # stock shared converter was erroneously guarded only by fstatvfs.
    # Keep the generated fstatvfs method separately guarded by its own API.
    posix = a.source / 'Modules/posixmodule.c'
    before = posix.read_bytes()
    if sha(before) != '55cd916a5b079c2c133f6b242c0d125c72e19a183d1501a06d82d43a759cb64b':
        raise ValueError('Wrong source hash Modules/posixmodule.c')
    needle = b'#if defined(HAVE_FSTATVFS) && defined(HAVE_SYS_STATVFS_H)\n#ifdef _SCO_DS'
    boundary = b'/*[clinic input]\nos.fstatvfs\n'
    if before.count(needle) != 1 or before.count(boundary) != 1:
        raise ValueError('Unexpected CPython 3.11.7 statvfs converter/method boundary')
    after = before.replace(needle,
        b'#if (defined(HAVE_FSTATVFS) || defined(HAVE_STATVFS)) && defined(HAVE_SYS_STATVFS_H)\n#ifdef _SCO_DS', 1)
    after = after.replace(boundary,
        b'#endif /* statvfs conversion shared by both genuine APIs */\n\n#if defined(HAVE_FSTATVFS) && defined(HAVE_SYS_STATVFS_H)\n' + boundary, 1)
    posix.write_bytes(after)
    proofs += [f'Modules/posixmodule.c original_sha256={sha(before)} staged_sha256={sha(after)}']
    # Newlib exposes _timezone/_daylight, and already provides POSIX tzname.
    # Retain actual C library values and all of the original timezone logic.
    tm = a.source / 'Modules/timemodule.c'
    before = tm.read_bytes()
    if sha(before) != '8cf17c2685d46194ca85476b2d40ca3ec70a36a2c1ab9ca23639dde6fe119ab1':
        raise ValueError('Wrong source hash Modules/timemodule.c')
    needle = b'#  define _Py_tzname _tzname\n#else\n#  define _Py_timezone timezone'
    if before.count(needle) != 1:
        raise ValueError('Unexpected CPython 3.11.7 timezone symbol mapping')
    after = before.replace(needle,
        b'#  define _Py_tzname _tzname\n#elif defined(__WIIU__)\n#  define _Py_timezone _timezone\n#  define _Py_daylight _daylight\n#  define _Py_tzname tzname\n#else\n#  define _Py_timezone timezone', 1)
    tm.write_bytes(after)
    proofs += [f'Modules/timemodule.c original_sha256={sha(before)} staged_sha256={sha(after)}']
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
