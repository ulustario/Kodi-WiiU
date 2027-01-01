# Kodi VFS native interface compile gate

Separate from the previous libsmb2 native archive. Pinned exact Kodi
Omega and libsmb2 headers, real `CInstanceVFS` member signature static
assertions (Open/Read/Close/Seek/GetLength/GetPosition/Stat/GetDirectory),
real `STAT_STRUCTURE` and `CDirEntry` with ordinary file metadata.
No derived VFS instance is created. The directory adapter accepts an
already supplied label/path and only file/directory entries. It rejects
unrepresentable size/time or other types without changing the prior
entry. It performs no path resolution or directory discovery.

The native job produces a PPC32 big-endian relocatable contract object
and verifies symbols. It does not link an RPX or a client library.
The host job reruns all previous 13,868 checks in optimized and
sanitized configurations and verifies 3 positive/3 negative entry cases
against the actual Add-on SDK headers. Host results verified locally.
No credential handling, security configuration or network connection.
Native runtime, transport and add-on loading remain unverified.
