# Gate GL: shader GUI originali Kodi 21.3 su gx2gl Wii U

Questo gate non è una demo generica né un port Kodi completo. Verifica funzionalità richieste dai sorgenti Kodi effettivi: vedere [audit](../docs/KODI_GL_COMPATIBILITY_AUDIT.md). Nessun asset media, shader compilato sostitutivo, Nintendo SDK proprietario o codice Cemu incluso.

## Provenienza e build

- [Kodi 21.3](https://github.com/xbmc/xbmc/tree/a3a448d26b8d560a65655dab2cd122994dc4e146), GPL-2.0-or-later: checkout anche sparse dei nove file in system/shaders/GL/1.5 e licenza. Il generatore confronta i byte con il blob del commit e produce header temporaneo + manifest SHA-256; nessun sorgente upstream copiato nel repo. Due vertex/sette fragment, #version 150, solo insertion KODI_LIMITED_RANGE 1 identica a Kodi.
- [gx2gl](https://github.com/vbarros22/gx2gl/tree/25fb14263e510e44e42ee523c5619dbfd0cd866e), MIT.
- [CafeGLSL](https://github.com/vbarros22/CafeGLSL/tree/fc444366ecf038914385e88dc2cc7903ef058a67), compiler 0.3.0 con componenti Mesa; conservare tutti i relativi avvisi e licenze. Prima di pubblicare binari, archiviare sorgenti corrispondenti/pin e avvisi completi (inclusi subcomponenti). Nessuna pubblicazione release da questo gate.

Dipendenze: stessa immagine devkitPro/devkitPPC/WUT fissata nel Gate0, CMake/Ninja, git/pkg-config, Meson >=1.4, Python3 con mako, yaml, packaging, setuptools, bison/flex. Checkout tracciati puliti, git safe.directory per i soli percorsi effettivi se container UID differente. Eseguire `bash gate-gl/build.sh /path/kodi /path/gx2gl /path/cafeglsl /path/build`. Non avvia GHA e non scarica dipendenze in autonomia. Configurazione CafeGLSL tratta dal workflow upstream versionato; libreria statica reale, cross compiler Wii U, output RPX/WUHB e mappa. Per runner, usare log separati del compilatore; cache eventualmente solo archive/build-cafe con chiave comprendente pin esatto, toolchain digest, versione Meson/configurazione, hash e verifica architettura. Non riusare build-cafe da altra versione. Nel primo run evitare cache shader runtime, perché il gate deve compilare realmente tutte le varianti.

## Asserzioni e limiti

1. ABI PPC32 big-endian a compile time. Contesto GX2GL/WUT reale, max texture dichiarato soltanto informativo: non prova 8192².
2. Ogni programma originale (7 × 2) usa glCompileShader/glLinkProgram, log, status, attributi/uniform attesi, glValidateProgram dopo bind. `KODI_GL_SHADERS_14_PASS` significa proprio 14 compile/link; non equivale a draw.
3. Draw in FBO RGBA 32×32, input BGRA con stride, R8/RED e glTexSubImage2D, due texture/coordinate UV, normalized UBYTE vertex color, interi ubyte/ushort, matrici non identità, blend separato Kodi, scissor. ROI interno e due esterni confrontati con formule scalari di Kodi (tolleranza 3/255 per quantizzazione). `KODI_GL_GUI_PIXELS_PASS` solo se tutte 14 prove passano, non se il processo si avvia.
4. FBO GL_RGBA16 con GL_SHORT NULL e readback, `KODI_GL_FBO_RGBA16_PASS`; campionamento del target in pass separato su vero default TV, mirror DRC della libreria. `KODI_GL_GATE_COUNTS compiled=14 drawn=14 rgba16=1 presents=120` e `KODI_GL_GATE_PASS rc=0` solo dopo 120 present, cleanup e ritorno; Cemu deve riportare anche coreinit.exit(0). Screenshot TV/DRC indipendente per osservare composizione (non ancora letto automaticamente dal gate). Finestra HOME/foreground persa, errore GL, timeout o API non implementata non sono PASS. Nessuna dichiarazione su display fisico, stereo interlacciato, texture compresse/mipmap/proxy texture o prestazioni.
5. Questo test non include la classe renderer completa Kodi, decode FFmpeg, GL_BGRA readback, scaling video o playback. Prossimi gate separati solo dopo compile/runtime verificati.

**Stato attuale:** sorgente gate controllato sintatticamente su host GCC con dichiarazioni reali dei tre header gx2gl, non prova un link WUT o esecuzione PPC; generatore verifica exact pin prima di build. Nessun RPX/guest PASS ancora. Non etichettare il gate come completato fino alla verifica.
