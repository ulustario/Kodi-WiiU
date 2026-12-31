# Gate H.264 OS API Wii U (HLE, non ASIC)

Questo probe distinto da FFmpeg software usa direttamente le API h264 del WUT 1.9.2, compilato con la stessa toolchain ufficiale già verificata. Non contiene decodificatore software aggiunto; Cemu 2.6 implementa le API mediante decoder AVC host, quindi un risultato verde è prova del contratto guest/OS HLE, non del motore hardware.

Riferimenti sorgente:
- [WUT decode.h](https://github.com/devkitPro/wut/blob/0e216c360a305f2fa9ff7eca948132204bfc13ae/include/h264/decode.h) e [stream.h](https://github.com/devkitPro/wut/blob/0e216c360a305f2fa9ff7eca948132204bfc13ae/include/h264/stream.h), con firme e layout ufficiali.
- [Cemu 2.6 H264Dec.cpp](https://github.com/cemu-project/Cemu/blob/a6fb0a48eb437a8a41c13b782ac8ae0433bf8f98/src/Cafe/OS/libs/h264_avc/H264Dec.cpp): callback, user pointer tramite puntatore a puntatore, Begin/End, Execute, callback status 100 e ritorno Execute 0xE4, buffer mode 0/1.
- [Cemu backend AVC](https://github.com/cemu-project/Cemu/blob/a6fb0a48eb437a8a41c13b782ac8ae0433bf8f98/src/Cafe/OS/libs/h264_avc/H264DecBackendAVC.cpp): copia Y e UV, pitch arrotondato a 256 byte, UV a pitch*height. Nessun Flush/CheckSkipableFrame, non esportati da Cemu 2.6.

Fixture: identico stream originale e silenzioso (nessun audio) del gate FFmpeg6, 96x48, 8 frame Constrained Baseline 25fps, 9590 byte, SHA256 abe20dafd6694a54aa022a5098243f7c166adefaa683cc41e157fb7c0257fae9. Ogni access unit contiene AUD/SPS/PPS/IDR. `verify_fixture.py` verifica identità, confini e profilo/livello. Nessuna risorsa esterna protetta.

Due cicli indipendenti Init/Open/Begin → 8 AU → End/Close. Input e output allineati e separati per AU, mantenuti vivi fino a Close; cache flush prima della consegna e invalidate prima di leggere callback, verifica user pointer, dimensioni esatte, no crop, buffer ownership, PTS, CRC delle tre componenti dopo separazione NV12, canary oltre la capacità prevista. Ciclo 0 output-per-frame, ciclo 1 buffered con prova di almeno un callback durante End. Cemu specificamente dovrebbe produrre 3 frame prima di End e 5 con End, ma il numero non è assunto come contratto reale Wii U.

Build: `bash h264-gate/build.sh build/h264-gate artifacts/h264-gate`. Richiede devkitPro devkitPPC r51/WUT 1.9.2 ufficiale già verificato per Gate0 e FFmpeg; workflow nativo fissa digest container e salva RPX/WUHB, manifest SHA, commit e toolchain. Il test Cemu separato verrà fissato al reale artifact, senza ricompilare. Un build riuscito non equivale a esecuzione.

Host: fixture/hash/AU verificati e sintassi C controllata contro firme WUT trascritte; non ABI PPC né prova del dispositivo. Nessun collaudo HLE di questo probe prima del vero run. Dimensioni 96x48 sono intenzionalmente una fixture piccola per Cemu: i limiti minimi effettivi del decoder hardware non sono ancora verificati. Su console occorrerà una seconda fixture originale con risoluzione valida (es. 1280x720) e profiling NV12/texture/pacing, cache coherency e cleanup prima di integrare Kodi. Niente TLS, rete, stream esterni, DRM o credenziali.
