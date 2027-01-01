# Bootstrap locale Wii U (diagnostico)

Questo target riunisce in un solo RPX il contesto WUT/GX2GL, il ciclo di vita reale del CLog e CSettingsBase originali, il menu composto da CGUIImage e CGUIControl originali con touch e keymap reali, il decoder software H.264 originale FFmpeg/Kodi e il renderer YUV GL derivato dai sorgenti Kodi. **Non è ancora Kodi completo.**

- `kodi-wiiu-app-local.wuhb`: applicazione diagnostica interattiva, due pannelli sintetici. Toccare il pannello sinistro per riprodurre il breve filmato di test silenzioso incorporato; il destro chiude. Dopo la clip il menu ricompare. Durante la clip un tocco sul lato destro può fermarla. Nessuna lettura di file arbitrari o accesso di rete; nessuna musica.
- `kodi-wiiu-app-selftest.rpx`: stessa applicazione con input sintetico esplicito, non hardware. Avvia il menu, legge realmente VPAD una volta, riproduce 8 frame (25fps, 320 ms), torna al menu, riproduce 2 frame e interrompe tramite la stessa route touch, drena 8 frame e torna al menu, chiude. Lettura reale completa di 4.099.200 pixel video contro oracolo BT.601/709 indipendente, 18 pixel menu, PTS/CRC per piano, pool e risorse GL rilasciati. Il test esige tutti i marker in ordine e nessun errore. Solo la build nativa e il test Cemu separato possono promuovere queste garanzie.
- FBO applicativo RGBA8 854×480, shader originale Kodi no-blend per presentazione TV e mirror DRC della libreria GX2GL; clip visualizzata scalata al FBO in questo primo test (letterbox interno al video non ancora disponibile).
- Impostazioni temporanee: CSettingsBase originale carica due impostazioni locali XML, autoplay disabilitato; nessun salvataggio, no profilo utente, no SettingsComponent completo.
- Niente audio in questo target, niente clock audio simulato. Il sink AX reale è un gate separato; sarà integrato solo dopo le prove di timing e teardown. Python indipendente.
- Nessun add-on di terze parti, contenuto originale protetto, TLS, credenziali, VFS generale, decoder hardware o supporto HOME resume/console fisica dichiarato.

I componenti canonici rimangono i precedenti gate pubblici. Non vengono ricompilate le stesse definizioni CLog, Variant, StringUtils, CURL o mutex sotto simboli diversi: il nuovo stage verifica i corpi originali condivisi. Toolchain, sorgenti Kodi, GX2GL, CafeGLSL e librerie statiche conservano i pin precedenti; i fixture XBT sono generati dai precedenti test sintetici. I contenuti WUHB sono solo fixture sintetici e shader open source.

## Stato

Host: ciclo reale CSettingsBase inizializza/carica/svuota/distrugge due volte, marker `KODI_LOCAL_APP_SETTINGS_PASS original=1 loads=2 unloads=2 autoplay=0 writes=0`; log verificato SHA256 `8eaa08e6cdacb48a3948a10b1e6a89d199e5610475aa98b4f26c6f4396fc66ba`. I componenti decoder e shader hanno prove indipendenti; la specifica combinazione RPX/Cemu non è ancora verificata.

`build.sh KODI GX2GL CAFEGLSL WORK OUT` usa le sorgenti esatte e i prefix esistenti, produce i due pacchetti e conserva mappa, simboli, hash e licenze. `tests/oracle.py --self-test` verifica il classificatore, non il guest. `build_settings_host.sh` riproduce la prova host delle impostazioni.
