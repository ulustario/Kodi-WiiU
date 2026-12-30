# Stato del progetto Kodi-WiiU

Ultimo aggiornamento: 30 dicembre 2026, 19:13 CET.

## Stato verificato

- Repository pubblico creato, licenza GPL-2.0, commit iniziale [4c679db](https://github.com/ulustario/Kodi-WiiU/commit/4c679db0b922c3cf0c5389c8d622099783c71fb7).
- Studio sorgente [0c38e15](https://github.com/ulustario/Kodi-WiiU/commit/0c38e1579a531f81158b91d43f04d8d4082f868a) pubblicato in [docs/ARCHITECTURE_RESEARCH.md](docs/ARCHITECTURE_RESEARCH.md).
- [Piano riproducibile e primo gate](docs/BUILD_AND_FIRST_GATE.md) pubblicato in `40799750788e447e6dada8384a8ab85e0066f9da`: digest immagine devkitPro, API WUT e percorso di build, FFmpeg moderna, dipendenze Python e rischio TLS documentato.
- [Precedenti Wii U e PowerPC](docs/PORT_PRECEDENTS.md) pubblicati in `eccfbd2da4d7cb23be2905f9a6c76191c3e7d5bd`: Debian Kodi ppc64 BE (non Wii U), WUT 1.9.2 threading e limiti, CoffeeFlix/Moonlight/Chiaki H.264 NV12, allineamenti, ritardo GPU e gestione HOME/ProcUI, libgui TV/DRC e touch. Licenze incompatibili solo spunti, nessun codice importato.
- Prima prova minima nativa preparata; nessun port Kodi completo né test hardware eseguito. RPX e WUHB Gate0 verificati come build, esecuzione Gate0 in Cemu ora confermata, hardware non testato.

## Prerequisiti / versioni candidate

Le versioni sono punti di partenza verificati nel sorgente, non una toolchain già collaudata.

| Componente | Riferimento |
|---|---|
| Kodi 21.3 Omega | [a3a448d](https://github.com/xbmc/xbmc/commit/a3a448d26b8d560a65655dab2cd122994dc4e146) |
| Kodi dipendenze | FFmpeg 6.0.1, Python 3.11.7, Kodi Python API 3.0.1 |
| Target | Wii U PowerPC 32 bit big-endian, WUT/devkitPPC; versione compilatore/container da fissare prima della build |
| WUT | [v1.9.2, 0e216c3](https://github.com/devkitPro/wut/commit/0e216c360a305f2fa9ff7eca948132204bfc13ae) (corregge snapshot preliminare 1.7.0) |
| Immagine devkitPPC ufficiale | `devkitpro/devkitppc@sha256:f97cca81c09ce3a24ebb34cc3e0eb515a9d0490ae3c8be6f1d8e7f4960f17170` (amd64, tag 20261102; pacchetti effettivi da inventariare) |
| Esempi WUT | [011d95b](https://github.com/devkitPro/wut-examples/commit/011d95b67c6ed87ccff8b62d5e55ae4eaea1c7a5) |
| FFmpeg Wii U | [24997bd](https://github.com/GaryOderNichts/ffmpeg-wiiu/commit/24997bdb3e5a3bc666f05e1497b0c102390f9ae0) (API storica, da adattare) |
| GX2GL | [25fb142](https://github.com/vbarros22/gx2gl/commit/25fb14263e510e44e42ee523c5619dbfd0cd866e) (compatibilità GL da misurare) |
| Riferimenti add-on | CPython moderno, Kodi xbmc/xbmcgui/xbmcplugin/xbmcvfs, SQLite, TLS, inputstream dove applicabile; vedere dossier |
| Riferimenti storici | XBMC4Xbox, XBMC-360 PowerPC, CaféMP: vedere dossier e limiti |

## Sequenza di lavoro

1. Prima ricognizione svolta; completare la ricognizione di Kodi su architetture analoghe, port Wii U, librerie di rete/audio/video, GX2 e toolchain; confrontare direttamente i sorgenti e le licenze.
2. Disegnare i confini OS, grafica, input, filesystem, rete, Python. Fissare versioni e criteri di prova. **Non introdurre codice prima di una motivazione tecnica verificabile.**
3. Primo gate documentato: build WUT minimale riproducibile, display TV/DRC e touchscreen VPAD (coordinate e tap), AX 48 kHz, cleanup ProcUI; [criteri dettagliati](docs/BUILD_AND_FIRST_GATE.md#3-gate-0-prova-nativa-minima-proposta-non-implementata). Tastiera, swipe, integrazione Kodi seguiranno.
4. Gate futuro: decoder H.264 con fixture originale sintetica, verifica stride/pitch, colore e sincronizzazione audio-video. Confrontare FFmpeg attuale con il backend storico.
5. Gate futuro: bootstrap Kodi effettivo, menu e player, Python e API add-on, test di compatibilità con Stream4Me con contenuto locale/legittimo. **Rete reale non ancora sicura:** pacchetto mbedTLS Wii U usa `rand()` basato su tick nella patch entropy; serve una sorgente CSPRNG affidabile e verifica certificati/hostname, altrimenti fallire chiuso. Nessuna credenziale reale durante i test. [Audit entropy](https://github.com/ulustario/Kodi-WiiU/commit/4c1b370eb91ebc3800ec3b0934c7a8b142e4667b): WUT esporta `NSSGetRandom`, ma non risultano documentati prototipo, qualità ed accesso; Cemu non implementa quell’API. Il percorso TLS nativo OS richiede prove su console, non sostituisce automaticamente Python OpenSSL. Nessuna chiamata ipotetica e fail-closed finché non verificato.
6. Hardware reale: validare stabilità, carico CPU/RAM, frame pacing, I/O e compatibilità. Nessun risultato emulator-only è prova di prestazioni Wii U.

## Vincoli

- Progetto separato da Jet2 e Galaxy-360. Nessun servizio a pagamento o uso PC dell'utente senza accordo.
- Nessun asset/stream protetto, credenziale, SDK proprietario redistribuito.
- Ogni aggiornamento deve riportare commit, build, log, prerequisiti e distinzione tra confermato, ipotesi e da verificare.
- Opzioni e release solo dopo test verificati; i risultati temporanei non vanno accumulati inutilmente.

## Chiusura ricognizione iniziale
Piano per primo gate nativo riproducibile, display TV/DRC, touch, H.264, audio e add-on definito; fonti e precedenti fissati. La ricognizione iniziale è conclusa. Resta da installare/verificare il container effettivo, compilare la prima prova minima e collaudare emulatore e hardware. Non è stato scritto un port, né dichiarata compatibilità funzionante.

## Primo gate implementato — 30 dicembre, 19:01 CET
- [Commit 424154f](https://github.com/ulustario/Kodi-WiiU/commit/424154f3036e5e234337f4e162f3b8086d82d026) contiene il primo test documentato in `gate0/`: ProcUI/TV-DRC actual WHB, VPAD calibrato, AX 48 kHz clock/ownership, cleanup, verifica RPX/WUHB, manifest toolchain. Test sintassi host e negativi header formato riusciti, non collaudo target. Workflow pubblico free, immagine fissata per digest, 7 giorni log e binari temporanei.
- [Run 52807915189](https://github.com/ulustario/Kodi-WiiU/actions/runs/52807915189): container ufficiale inizializzato, checkout riuscito; fase build fallita prima della compilazione per `git rev-parse` ownership diversa nel container. [Correzione 488fcd36](https://github.com/ulustario/Kodi-WiiU/commit/488fcd36f1435d602c3a9fe4edff97c5b1d7a92b) trust soltanto nella singola invocazione e checkout fisico verificato con GITHUB_WORKSPACE/GITHUB_SHA, non wildcard. [Run 52808259984](https://github.com/ulustario/Kodi-WiiU/actions/runs/52808259984) conclusa con successo. RPX/WUHB confermati come binari nativi; esecuzione non ancora verificata.
- Nuovo requisito utente: **Cemu in GitHub Actions e cache**, pacchetto ufficiale fissato per release/checksum e cache separata minimale, display virtuale e Mesa software quando compatibile, test RPX homebrew senza firmware/asset distribuiti. Conservare log/immagini utili e marcare solo marker reali; nessun PASS su timeout o API non implementata. Cemu non dimostra prestazioni Wii U o touch fisico, H.264 hardware e TLS necessitano prove dedicate. In studio.

### Esito Gate0 seconda build
- [Artifact 18263553292](https://github.com/ulustario/Kodi-WiiU/actions/runs/52808259984/artifacts/18263553292) verificato direttamente. `KODI_WIIU_GATE0_TOUCH_HOST_PASS`, `KODI_WIIU_GATE0_FORMAT_PASS`, `KODI_WIIU_GATE0_BUILD_PASS (native execution not tested)`. ELF32 BE PPC ET_EXEC 1.010.192 byte; RPX tipo FE01 64.703 byte, SHA256 `e64ae69288ae6747f67fd4fade11b49aa9efe69c06ea2ae7c0a9e822bb20bd38`; WUHB 65.520 byte SHA256 `e52a03e8a1948cd6a132b8af1535e9169731118dffff6cec20435ca9bf8efa48`. Entrambi hash ricalcolati e corrispondenti a SHA256SUMS. Nessun claim Cemu/hardware.
- Inventario effettivo del container immutabile: devkitPPC r51-1 / GCC16.2.0 target powerpc-eabi, newlib4.6.0.20260123-4, WUT1.9.2-1, wut-tools1.3.5-1, WiiU CMake1.3.2-1, CMake3.31.6, SDL2 2.32.10-2, curl8.7.1-4, mbedtls2.28.8-1, zlib1.3.1-1. Hash WiiU.cmake `1e868f8e0b68253dc1c98d62b9934cc7fba359d2bc2cf0e484b417516e5a88cf`; GCC `be3ef2cd21bc7da3f0689c3be2a0c427ad0f0df4b808281c1d4a99064456b302`; elf2rpl `3cabdacf59452a2ae556abf2cac1d1cd722e413ccc1a4236688028c6177c66e7`; wuhbtool `c7805e61cb714a7c128e3c355bdc13c2a0b441d8e400d6201f9ee0c6b16b367a`.
- Primo test nativo della toolchain dunque riuscito. Prossimo gate Cemu con cache ufficiale, log effettivi e limite verifiche software/hardware.

## Cemu — 30 dicembre, 19:11 CET
- [Cemu 2.6 official](https://github.com/cemu-project/Cemu/releases/tag/v2.6), tag source a6fb0a48eb437a8a41c13b782ac8ae0433bf8f98. AppImage linux x64 effettivo 61.423.960 byte, SHA256 `0c20c4aeb800bb13d9bab9474ef45a6f8fcde6402cad9b32ac2a1bbd03186313`, verificato indipendentemente con digest ufficiale. Cache esclusiva del binario, nessun MLC/firmware, settings XDG temporanei e log/immagini di test. Riuso RPX esatto già costruito tramite ID run/sha/hash e artifact, niente ricompilazione per prova emulatore. [Istruzioni](ci/cemu/README.md).
- [Commit c924b2db](https://github.com/ulustario/Kodi-WiiU/commit/c924b2db45afc139a818ba52145efd0005d14ab1): due iniziali run senza job a causa di contesto runner.temp non consentito in job env. [Fix 0c2fd59d](https://github.com/ulustario/Kodi-WiiU/commit/0c2fd59d004a98dc1bbb5ef17ba97a5b3246d33d) validato con actionlint ufficiale (prima fail, dopo pass), usa RUNNER_TEMP nel primo step.
- [Run 52809600272](https://github.com/ulustario/Kodi-WiiU/actions/runs/52809600272): **cache Cemu salvata** con chiave release/hash; artifact nativo scaricato e verificato; Mesa Lavapipe Vulkan1.4.318 e llvmpipe GL4.5 realmente disponibili, setup display OK. [Log effettivi](https://github.com/ulustario/Kodi-WiiU/actions/runs/52809600272/artifacts/18264762296) avvio Cemu fallito host rc127 per `libOpenGL.so.0` mancante, nessun guest marker. Non è errore RPX. [Fix 32eac43b](https://github.com/ulustario/Kodi-WiiU/commit/32eac43b5c9257e3eac5a2dfea2c921f7033d0e3) installa loader libopengl0 e dipendenze runtime riscontrate dal DT_NEEDED dell'eseguibile ufficiale, actionlint PASS. [Run 52810144329](https://github.com/ulustario/Kodi-WiiU/actions/runs/52810144329) conclusa con successo, cache ripristinata e prova guest riuscita. Niente allentamenti marker/timeout.
- Audit HLE Cemu reale: GX2 present/swap counter, ProcUI, AX48k e callback implementati; VPADRead può dare sample blank, quindi non confondere API attiva con touch fisico verificato. L'OSReport richiede bit17 logflag131072, parser distingue OSConsole e richiede marker/contatori cleanup. Il primo eseguibile Wii U è ora collaudato come test nativo in Cemu; non è Kodi completo e non sostituisce la console reale.

### Cemu Gate0 riuscito — 19:13 CET
- [Run 52810144329](https://github.com/ulustario/Kodi-WiiU/actions/runs/52810144329) SUCCESS, [artifact 18266055504](https://github.com/ulustario/Kodi-WiiU/actions/runs/52810144329/artifacts/18266055504). Cache hit ufficiale 2.6, SHA verificato, nessun download/ricompilazione RPX; log OSConsole guest autentico: PPC32 BE, TV1920×1080 e DRC854×480, 714 frame /714 swap /713 flip, AX48000 Hz/144 samples per frame, 4009 callback e cleanup1; `KODI_WIIU_GATE0_CORE_PASS rc=0` e messaggio reale Cemu `The title terminated the process by calling coreinit.exit(0)`. Harness SIGTERM solo dopo exit guest. Non è un PASS su timeout. Vulkan CPU software; fallback OpenGL non necessario.
- Due screenshot 1280×720 Xvfb mostrano superfici realmente distinte TV e GamePad con colori diagnostici attesi, conteggi pixel501030 TV/409920 DRC. Non è prova di prestazioni o uscita hardware. Touch `read1/down0/up0 NOT_VERIFIED`, nessun touchscreen fisico provato; callback AX non equivale a riproduzione fisica. Cemu segnala GX2SetTVScale/TVEnable/DRCEnable/GX2Shutdown non implementate: non pretendere validazione lifecycle fisico.
- Richiesta Cemu/caching soddisfatta e verificata. Prossimi gate source-first: intersezione reale Kodi 21.3 GL e GX2GL shader/texture/FBO/alpha, e FFmpeg6.0.1 PPC BE (decodifica sintetica silenziosa e percorso WUT H.264). Documentare disponibilità HLE H.264 e separare runtime software da hardware. Nessun add-on online finché TLS sicuro non provato.

## FFmpeg software — 30 dicembre, 19:22 CET
- [Piano FFmpeg sorgente](docs/FFMPEG_WIIU_PLAN.md) pubblicato in `803dabdba8e19360924b3da7db3760a06cecfa06`: H.264 HLE Cemu2.6 effettivamente implementato tramite ih264d, non ASIC Wii U, `H264DECFlush`/`H264DECCheckSkipableFrame` assenti, non riutilizzare backend legacy invariato. Primo gate software separato con FFmpeg6.0.1 statico avcodec/avutil PPC BE, niente rete/codec esterni/ASM/threads. Il gate hardware farà test separato.
- [Commit 6085ffa7](https://github.com/ulustario/Kodi-WiiU/commit/6085ffa717b0b9e434ed420d30511ac5fdaf087f), [run 52812152957](https://github.com/ulustario/Kodi-WiiU/actions/runs/52812152957) avviata una sola volta. Source tar ufficiale FFmpeg6.0.1 SHA512 esatto Kodi, toolchain WUT già verificata. Fixture originale sintetica H.264 AnnexB silenziosa 96×48, 8 frame, constrained baseline no B, 9590 byte, SHA256 abe20dafd6694a54aa022a5098243f7c166adefaa683cc41e157fb7c0257fae9; encoder host locale FFmpeg7.1.6/libx264 e decoder indipendente CRC Y/U/V, rigenerata byte-identico. Guest target parser con chunk arbitrari/padding, versioni avcodec60.3.100/avutil58.2.100, 8 frame per ciclo×2, PTS25 fps/CRC/teardown; nessun claim host FFmpeg=target. Stati separati build, Cemu software decode, ASIC WiiU. Cache prefisso installato verificata, limite128MiB, no temp/stream utente. Stato: target build in corso, Cemu gate dopo artifact.
- [Audit grafico Kodi](https://github.com/ulustario/Kodi-WiiU/commit/13be28c250dd286616de9de94df7e561a17f014a) isolato: sette shader GUI #version150 × full/limited (14 link), nove file upstream reali, VBO/EBO ushort/ubyte, BGRA strided/R8 atlas/alpha, sampler2, FBO/ROI. GX2GL non supporta proxy texture, Kodi fallback2048 anziché discovery effettiva; legacy stipple/stereo/weave non supportati, niente stub. CafeGLSL pin fc444366... API0.3.0. Prossimo gate sorgente esatto, build e Cemu non confermati. Nessuna demo generica duplicata.
