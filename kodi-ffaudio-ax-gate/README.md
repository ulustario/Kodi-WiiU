# Diagnostica FFmpeg → AX (Wii U)

Prova separata, non modifica la GUI né i test FFmpeg e AX già verificati. Usa il decoder FFmpeg 6.0.1 e il sink AX esistenti, con lo stesso fixture numerico sintetico (due soli impulsi isolati, niente musica). Il formato nativo è PCM16 stereo a 48 kHz, senza ricampionamento.

Il target verifica tutti i 30.720 campioni prima della consegna. L'input decodificato viene rilasciato subito dopo la copia nel sink; i due hash BE canonici del buffer AX devono coincidere con il risultato verificato sul computer host. Prima prova interruzione esplicita sul PCM LE mentre le voci avanzano davvero, chiude il mixer e riparte. Poi riproduce AAC, PCM LE e PCM BE fino allo stop naturale del mixer. Il clock deriva esclusivamente dal minimo offset delle due voci AX, con 320 ms e coda zero alla fine. Le voci devono essere arrestate, il callback deregistrato e il mixer liberato. Il tempo di sistema serve soltanto a limitare le attese, mai a inventare avanzamento.

Compilare il target separato con il prefix verificato di `kodi-ffaudio-gate/build.sh`, l'header generato da `kodi-ffaudio-gate/generate_native_fixture.py` e `WiiU.cmake` ufficiale. Nessuna nuova cache o libreria esterna necessaria. `verify_guest.py --selftest` verifica i rifiuti dell'oracolo; `--log` richiede i marker reali di Cemu, con uscita guest 0. La modalità host `KODI_FFAX_HOST` verifica soltanto decoder e hash delle plane, non simula AX. Il runner futuro deve verificare separatamente modalità CPU, uscita host, provenienza e hash immutabili.

Non è ancora una misura di audio fisico, sincronizzazione A/V, riproduzione di file misti o integrazione Kodi AE. La prova runtime va eseguita prima di ogni dichiarazione di integrazione riuscita.
