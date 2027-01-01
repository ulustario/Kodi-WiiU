# Diagnostica isolata shadow uniform / heap
Sonda separata, non modifica il launcher o il provider. Usa i corpi shader originali
già generati da `kodi-video-present-gate/stage_video.py`, GX2GL fissato a
`25fb14263e510e44e42ee523c5619dbfd0cd866e` e WUT. Nessun asset esterno.
Non è una prova di riproduzione video, né una correzione del crash JIT.

Fasi reali:
1. Tre mat4 attive, 16 riscritture con valori diversi, verifiche
   `glGetUniformfv` prima/dopo su programma reale.
2. 16 iterazioni su due programmi, allocazione/free nello stesso heap newlib
   (12/48/64 byte, 854×480×4, 896×480×4); verifica di tutti i byte allocati
   prima del free e di tutte le shadow prima/dopo.
3. Otto readback RGBA8 reali 854×480 da backing 896×480, 3.279.360 pixel
   confrontati con clear indipendente e guardie da 64 byte prima/dopo ciascun
   buffer, poi present valido e verifica delle shadow prima/dopo nuove scritture.

Ogni get/set ha marker individuale con programma, location e indice. Le
allocazioni non sono sostituite da mock. Il titolo deve uscire realmente 0
e il launcher Cemu deve terminare 0 senza segnale o trap.

Inclusione CMake esplicita, **solo in un build diagnostico** dopo il target
`gl33_gx2_core` e dopo lo staging degli shader originali:

```cmake
include("${REPO}/kodi-uniform-stress-gate/native_gate.cmake")
kodi_add_uniform_stress_gate("${REPO}/kodi-uniform-stress-gate" "${CMAKE_BINARY_DIR}/video-generated")
```

Compilare il target `kodi-uniform-stress.rpx` e usare
`uniform-stress-files.txt` per l'ELF/RPX. Eseguire prima su interpreter, poi
JIT con lo stesso RPX immutato e provider fissato. I risultati attuali sono
solo verifica sintattica con header reali; nessun esito Wii U/Cemu ancora.
