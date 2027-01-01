# Original Kodi profile model, host-only in-memory proof

Actual pinned Omega `a3a448d26b8d560a65655dab2cd122994dc4e146`
complete Profile.cpp and XMLUtils.cpp, unchanged; exact original
ToLower/CompareNoCase/CURL::Decode helper bodies staged with
Git object verification. Uses Kodi's exact TinyXML 2.6.2_2, TinyXML2
9.0.0 and fmt 9.1.0 archives; SHA512 verified before extraction.
The full original XML/common model is linked with normal dead-section
elimination. The unrelated localized-current-date function is uncalled
and not linked, not stubbed.

Reproduce offline with `bash host.sh <Kodi checkout> <tinyxml-2.6.2_2.tar.gz>
<tinyxml2-9.0.0.tar.gz> <fmt-9.1.0.tar.gz> <output>`. The original Kodi
dependency mirrors provide these pinned public source archives.
Host actual source proof: 22 checks PASS (missing ID fallback, explicit
ID, XML entity and URL-decoded synthetic directory, flags, save/reload
via native TinyXML DOM, pathversion=1, defaults, unsupported localized
date code absent). No real user profile, persistent writes, account
information or access-control changes. CProfileManager, Kodi
application startup and Wii U native build/runtime are not claimed.
