# Presentazione video progressiva (profilo diagnostico)

Modulo riusabile dal gate applicativo, non un player Kodi completo. Accetta il
prestito sincrono `kodi_local_playback::DecodedFrameView`, senza trattenerlo né
eseguire copie persistenti. Il chiamante crea il contesto GL e il framebuffer
RGBA8; il modulo compila gli shader, crea texture `GL_R8` e carica i tre piani
con il corpo originale `CLinuxRendererGL::LoadPlane`. Il chiamante fornisce la
matrice originale `CConvertMatrix`, ottenuta dal modulo local-playback.
`glFinish` precede il ritorno; `Shutdown()` libera gli oggetti prima che il
chiamante distrugga il contesto. L'origine è GL (riga decodificata 0 in alto).
Il modulo riserva le unità texture 0–2, VAO, programma, framebuffer, viewport,
allineamento unpack e gli stati di depth/blend/scissor/cull/color mask;
il chiamante configura esplicitamente il passaggio grafico seguente.

Il generatore verifica il checkout Kodi 21.3 `a3a448d26...`, estrae due corpi
C++ senza modifiche e compone lo shader progressivo come l'originale: define
YV12, insert tonemap, append output, senza conversione primarie, HDR,
dithering, stretch, deinterlace o PBO. Il profilo dichiara una piccola classe
slice con i soli campi usati dal metodo, non emula il renderer completo.
L'helper GL originale ammette esclusivamente GL_RED nel chiamante, il ramo
sconosciuto è fatale anziché sostituito da risultati inventati.

**Build applicativa:** invocare `stage_video.py <Kodi checkout> <generated>`;
compilare `source/video_presenter.cpp` con include `source`, `generated`,
`../kodi-local-playback-gate/source`; linkare il provider GL già verificato
(`gl33_gx2_core`), non una seconda istanza del provider. Non richiede una nuova
cache FFmpeg, né nuovi asset. L'oracolo `source/pixel_oracle.h` confronta il
buffer RGBA letto dal framebuffer con un calcolo bilineare e BT.601/709
indipendente, senza riutilizzare i coefficienti della matrice originale.

## Prova host riproducibile

Richiede compilatore C++17, OpenGL/EGL Mesa, intestazioni pubbliche Khronos
(GL/glcorearb.h, EGL/egl.h, EGL/eglplatform.h, KHR/khrplatform.h), Python e
FFmpeg CLI. `bash tests/host.sh <Kodi checkout> <work> <Khronos include>`.
Il bitstream è esclusivamente il fixture sintetico MP4 silenzioso già
tracciato, tutte le 24 CRC dei piani sono confrontate con il fixture originale.
La prova host usa i coefficienti BT.601 indipendenti; la futura prova nativa
usa il risultato della vera `PlayFixture` e della vera `CConvertMatrix`.
Risultato host riscontrato: Mesa llvmpipe 25.0.7, otto frame, 36.864 pixel,
errore massimo 2 (limite 3), stride con padding 17 byte e rifiuto di stride
invalido. Non costituisce già prova su Wii U o Cemu.
