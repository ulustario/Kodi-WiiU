# Wii U Gate 0 (nativo, non ancora Kodi)

Probe originale per avviare un RPX reale con WUT: ProcUI, TV/DRC GX2, VPAD touchscreen, AX 48 kHz, cleanup. Nessun codec, Kodi core, rete, asset o musica. Il callback AX prova clock/mixer callback, **non** riproduce PCM né dimostra uscita audio fisica. 

## Build e verifiche
Immagine ufficiale devkitpro/devkitppc amd64 digest f97cca81c09ce3a24ebb34cc3e0eb515a9d0490ae3c8be6f1d8e7f4960f17170; senza aggiornamenti pacchetti. Il comando entry point è `bash gate0/build.sh build/gate0 artifacts/gate0`. La CI esegue il test host C sulla macchina x64 e build target via CMake/WUT, con inventario effettivo installato, map, readelf, hash, RPX e WUHB. Il verificatore legge header effettivi ELF32 BE PPC (RPX type FE01 secondo [elf2rpl 1.3.5](https://github.com/devkitPro/wut-tools/blob/07bc2575c5dc018d45e1af8800d00f12b67cb385/src/elf2rpl/main.cpp)) e WUHB magic, non misura esecuzione.

Per l'hardware solo quando autorizzato: avviare RPX con loader homebrew compatibile oppure WUHB su Aroma. Per circa 12 secondi in foreground devono vedersi TV blu/verde e DRC rosso/magenta, con colore del DRC che cambia lungo x/y calibrate del touch. Toccare, trascinare e alzare il dito; B termina il gate (prima di 120 frame sarà incompleto/fail), HOME può sospendere/uscire secondo ambiente. Raccogliere log CafeOS/OSReport, niente rete automatica. Ripetere TV480/720/1080p e sospensione/reacquisizione con GamePad reale; non interpretare colore come confronto pixel/scanout. Nessun accesso a servizi non autorizzati.

Marker separati:
- `KODI_WIIU_GATE0_TOUCH_HOST_PASS`: logica campioni, limiti DRC, down/move/up/abort e no-sample, **host**, non VPAD reale.
- `KODI_WIIU_GATE0_FORMAT_PASS`, `...BUILD_PASS`: build cross e controllo file.
- `...ABI`, `...SURFACES`, `...VIDEO`: target runtime, almeno 120 frame e incremento contatori swap e flip con due superfici non nulle; non misurazione fisica. Il DRC è calibrato 854x480 con VPADGetTPCalibratedPointEx, VPAD read ogni frame e invalidi/no samples non producono tocchi finti.
- `...TOUCH ... OBSERVED` solo se almeno una transizione down→up valida; se nessuna interazione, NOT_VERIFIED. Cemu può emulare un dito ma non valida calibrazione hardware.
- `...AX_INIT` / `...AX_CLOCK`: frequenza input effettiva 48k, campioni/frame, callback in esecuzione e deregistrazione; non interrompere AX già aperto da altro owner. AXQuit solo se inizializzato dal gate. Non c'è test sonoro né ricampionamento.
- `...CORE_PASS` solo se submission counters + AX effettivi + cleanup passano; touch hardware è indicatore a sé. Se manca API in Cemu, non sostituire con stub o dichiarare PASS. HOME/chiusura anticipata non è prova di 120 frame; marker INCOMPLETE/FAIL distingue.

Stato iniziale: sorgenti/API consultati e test host syntax controllato; **build PowerPC e runtime Cemu/hardware ancora da verificare**. GitHub Actions lanciata solo da push su main che tocca gate/workflow o dispatch esplicito, non dal branch isolato. Documentazione di ricerca in docs/BUILD_AND_FIRST_GATE.md.
