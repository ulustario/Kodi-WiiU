# CFile local mutators, bounded diagnostic
Source is original Kodi File.cpp at a3a448d26b8d560a65655dab2cd122994dc4e146;
verify source bytes against original Git blob. Adds exact genuine local
CFile::OpenForWrite/Write/Exists/Delete/Rename calls through the previously
proved original CFileFactory/CPosixFile, not a fake CFile service.
The diagnostic explicitly rejects all non-local or credential-bearing
URLs, doesn't initialize the password manager, global directory cache or
URI substitution. Exists, even with its default bUseCache=true, performs
a genuine direct filesystem lookup **without cache**. No cache claim.
String overloads are explicit literal native-path adapters using real
CURL::SetFileName, not full CURL::Parse or SpecialProtocol translation.
The latter remains a separate future source boundary.
The prior read profile's fixture path convention is reused (owned
temporary directory only, not a general security sandbox).
Existing non-regular/oversize file rejected before O_TRUNC; writes reject
counts beyond 1 MiB before addition/write. Genuine same-device rename and
deletion unchanged; no cross-device copy fallback or truncate claim.
File write flag, no-overwrite preserve, overwrite, readback and cleanup
are genuine. No real user profile path, no remote access or credentials.
 
Host test writes own 60-byte synthetic XML text (not a parser), tests
10 rejected URL inputs, explicit missing/actual local existence (with
and without cache request), two size bounds, intact oversized pre-existing
file, actual byte-preserving overwrite/non-overwrite, real Rename/Delete,
literal adapters, load/readback and cleanup. The previous native factory
and PosixFile plus CFile host proofs remain separate; this is source-only
host evidence, not native execution or complete VFS.
