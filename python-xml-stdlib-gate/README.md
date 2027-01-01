# Original CPython static bundled XML prerequisite

Source-only checkpoint: genuine CPython 3.11.7 `pyexpat`, `_elementtree`,
and bundled Expat archive. No substitute Kodi API or real add-on.
`build_host.sh` first runs the exact existing core host gate, then proves
its isolated static interpreter cannot import `pyexpat`. Exact configured
original XML modules are admitted to a distinct static archive. The real
bundled parser contains three original objects. The generated frozen closure
contains 28 original CPython modules and a small artificial fixture (verify
module count from manifest); no installed host Python module is used at
runtime. The fixture checks genuine built-in origins, ElementTree C
accelerator identity, seven start/end events with seven-byte chunk feeding,
UTF-8 including non-ASCII, namespaced metadata and four malformed-input
rejections across both interfaces. Finalization must succeed.

The original bundled Expat config and its `XML_SetHashSalt` logic remain
unchanged. This is a fixed, local, deterministic test seed; neither entropy
nor hostile/untrusted XML security nor any network behavior is claimed.
No external entities, real add-on, external media, credentials or URLs.
The host proof passed; native Wii U archive/link/guest remain separate.
