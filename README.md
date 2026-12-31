# Kodi-WiiU

Progetto indipendente di ricerca per un port nativo di Kodi su Nintendo Wii U (PowerPC, big-endian, WUT/GX2). **Non è una versione funzionante di Kodi per Wii U, né un progetto ufficiale Kodi o Nintendo.** Nessun binario completo di Kodi disponibile ancora.

**Compatibilità prevista con Stream4Me**: l'obiettivo è supportare l'add-on tramite le API Kodi e Python; compatibilità non ancora convalidata. Stream4Me non è incluso né verrà distribuito nelle release GitHub del porting: resta un add-on separato, da installare autonomamente.

## Obiettivi

- Interfaccia Kodi con TV e GamePad, touchscreen calibrato (selezione, scorrimento, tastiera).
- Riproduzione H.264 con decodifica hardware Wii U; formati ulteriori solo dopo prova tecnica. H.265/HEVC non è accelerato dall'hardware.
- Compatibilità con l'ecosistema add-on Python e API Kodi, incluso Stream4Me per contenuti accessibili legittimamente; nessuna promessa di supporto prima dei collaudi e nessuna inclusione del plugin nei pacchetti o nelle release.
- Build riproducibili, dipendenze documentate e test separati host, emulatore e hardware reale.
- Ricerca prima dell'implementazione: riusare i port e le librerie già disponibili, nel rispetto delle licenze.

## Documentazione viva

- [Stato, prerequisiti e prossimi passi](PROGRESS.md)
- [Ricerca architetturale e sorgenti di riferimento](docs/ARCHITECTURE_RESEARCH.md)
- [Toolchain riproducibile e primo gate nativo](docs/BUILD_AND_FIRST_GATE.md)
- [Precedenti Wii U e PowerPC, analisi sorgente e limiti](docs/PORT_PRECEDENTS.md)

Base candidata: Kodi 21.3 Omega, con API Python moderne. I port storici XBMC4Xbox, XBMC-360 e i player Wii U sono riferimenti: non costituiscono una base direttamente compilabile.

Niente contenuti protetti, credenziali, stream o dati proprietari nel repository. Licenza del nuovo progetto GPL-2.0; i componenti upstream conservano licenze, attribuzioni e condizioni proprie.
