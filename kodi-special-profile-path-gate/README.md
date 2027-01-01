# Original bounded special profile paths (host diagnostic)

A separate synthetic-only path model, not the general Kodi URI parser,
filesystem or full profile manager. Stage exact original Omega
`a3a448d26b8d560a65655dab2cd122994dc4e146` selected local root map and
translation bodies from SpecialProtocol.cpp and SystemGlobals.cpp,
original special virtual-path dispatch and Reset from URL.cpp,
local URIUtils path join/slash methods, full original ValidatePath,
and exact original string helper bodies. The explicit local diagnostic
profile rejects unsupported root/service/URL branches rather than
implementing dummy services; no general CURL::Parse support. Uses the
same scoped local literal fixture path policy as the existing verified
CPosixFile gate. No access to files at all.

Positive cases: actual masterprofile/profile/home synthetic root
mapping, string and structured CURL, literal path join. Negative cases:
unbound root, unsupported services/roots, malformed/traversal fixture
paths, wrong protocol/host, path outside the existing diagnostic domain.
Resets the diagnostic mappings before teardown. Existing real CLog
service and genuine URL/string/Variant providers are reused. This is
not general access control or path sandboxing.

Reproduce with `bash host.sh <exact Kodi checkout> <prior local Posix host proof dir> <new output dir>`.
The prior local POSIX host proof must be obtained using its own pinned
archive verification build; this gate restages the original sources
and compiles only the needed provider objects, not a prior executable.
It does not invoke any CFile operation. Integrating a real profile
manager requires actual CFile XML load/save, local SpecialProtocol
mapping and lifecycle, and a private fixture; no real user profile.
