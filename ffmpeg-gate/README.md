# FFmpeg 6.0.1 — software PowerPC guest gate

Nuovo test indipendente da Gate0, nessuna grafica/AX/rete. Decoder **H264 software realmente compilato in libavcodec PPC32 big-endian**: non h264.rpl HLE, non acceleratore ASIC. Il test esegue tutto il decode sul guest CPU (Cemu emulerà il codice PPC). Target FFmpeg statico avcodec 60.3.100 / avutil 58.2.100, tar SHA512 esatta del manifest Kodi Omega. Build minimale single-thread C, senza assembler/AltiVec/VSX/POWER8, senza networking, librerie esterne o encoder. Non è prestazione finale né Kodi core.

## Fixture originale
`generate_fixture.py` produce da zero piccoli pattern di luma/chroma (96x48, otto frame, 25 fps, nessuna traccia audio), li codifica tramite FFmpeg host/libx264 Constrained Baseline Annex B, niente B-frame, e ricava CRC32 di ogni piano visibile da decode **indipendente** host. Generatore e fixture C header committati; versione esatta host 7.1.6-0+deb13u1, hash bitstream abe20dafd6694a54aa022a5098243f7c166adefaa683cc41e157fb7c0257fae9 (9590 byte). Rigenerazione locale già eseguita e confrontata byte per byte con header. Non occorrono ffmpeg/encoder host nella CI Wii U: fixture già deterministica. Generatore stampa solo sorgente, non usa rete o input esterni. Differenze normative decoder devono essere indagate, non cambiare CRC per far passare il target. I timestamp vengono assegnati dal gate ai packet 25 fps/90kHz, non estratti da Annex B privo di PTS.

## Build
`bash ffmpeg-gate/build.sh build/ffmpeg-work build/ffmpeg-prefix artifacts/ffmpeg-gate`
L'immagine ufficiale digest già validata Gate0, verifica SHA512 sorgente, configure+make, install statico. Verifica config PPC BE e decoder/parser, inventario header archivi oggetto, hash di ogni file include/lib/metadata e identità toolchain/config script. Cache solo prefix installato verificato, max128MiB, chiave immagine+script+FFmpeg6.0.1; niente source tar, intermedi, asset, dati privati. La cache non sostituisce test link e guest. Workflow build-only push main filtrata/dispatch; root lancia una volta. Artifact RPX/WUHB, map, report e licenza FFmpeg LGPL2.1 e log. 

## Runtime (da eseguire dopo build)
- parser con input chunk 1,7,31,113,257 byte e padding reale, no loop senza avanzamento; otto access unit, send/receive EAGAIN/EOF, flush parser e decoder, due aperture indipendenti e close.
- `KODI_WIIU_FF6_ABI` versioni reali libavcodec/util, `...FRAME` 16 frame totali (8+8), PTS assegnati e CRC Y/U/V, `...DRAIN` esattamente packets=8 frames=8 result=0 per ciclo, `...PPC_PASS rc=0` e guest exit0. 
- Software guest proof soltanto. Non dimostra H264 hardware, NV12, GX2, audio, rete, seek o perf 720p. Test Cemu separato in seguito; ASIC richiede hardware, come piano docs/FFMPEG_WIIU_PLAN.md.
- In caso di mismatch, conservare frame CRC e log esatti; controllare compiler/endian/decoder FFmpeg6, non alterare expected. Non disabilitare controlli. Troncamento/malformed stream e altri formati sono regressioni successive.

Stato iniziale: fixture e oracolo host realmente generati/decodificati e rigenerazione PASS; nessuna toolchain Docker/PPC locale, build cross e runtime ancora da verificare.
