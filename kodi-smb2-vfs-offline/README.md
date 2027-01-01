# Offline Kodi VFS metadata and file-position contract

This is a pure C++17 host-only adapter checkpoint, not a loaded Kodi VFS
add-on or a network client. It uses actual Kodi Omega developer API
`a3a448d26b8d560a65655dab2cd122994dc4e146` and actual libsmb2 7.0.0
`62a861a043fadb69ee375464efb17e94099f8f76` headers. The previous native
archive gate remains independent.

Run `bash host.sh <Kodi checkout> <libsmb2 checkout> <output dir>`.
No library connection methods, session instances, discovery or real file-share
access are used, and no library is linked. The original Omega vfs.smb2
CSMBFile constructor starts NetBIOS discovery; it is deliberately not
instantiated. The original VFS source remains unchanged.

Metadata mapping operates on a real `smb2_stat_64` and Kodi `FileStatus`
wrapping its actual `STAT_STRUCTURE`. Type flags are explicit, not inferred
from link count; existing metadata is unchanged on errors or unrepresentable
timestamps. The ABI stores whole seconds and does not preserve nanoseconds
or distinguish a missing device ID. This is not a full metadata policy.

Pure seek arithmetic has an independent wide-integer oracle for signed
boundaries including >4 GiB, with no mutation on failure. The bounded read
calculation demonstrates exact partial/EOF behavior against a 9-byte
synthetic in-memory fixture, not a transport. Host O2 and ASan/UBSan each
passed 13,868 checks; leak detection disabled in the sanitizer run because
the host environment does not permit LeakSanitizer. Native time_t width
and runtime addon loading have not been tested.

No network, security configuration, credentials or runtime SMB claims.
