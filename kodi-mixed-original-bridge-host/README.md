# Bridge originale Kodi per demux misto (host)
 
Questo checkpoint separato mantiene il gate mixed MP4/MOV già
qualificato. Stagia esattamente il suo ciclo condiviso AVFormatContext
da blob fissato, aggiungendo due hook, senza modificare il baseline.
 
* Esegue il file originale completo `CDVDDemuxUtils.cpp` di Kodi
  21.3 (commit a3a448d26b8d560a65655dab2cd122994dc4e146), con
  `DemuxPacket` ABI/header originale e gli allocator allineati
  originali POSIX. Copia ogni packet nel vero DemuxPacket, verifica
  il padding e copia le side data tramite StoreSideData originale;
  ricostruisce un AVPacket owning da questo packet e rilascia entrambi
  i proprietari precedenti prima di inviarlo al decoder.
* I PTS/DTS/durata passano per i campi microsecondi DemuxPacket e
  tornano esattamente alle unità originali (timing limitato al fixture).
  L'originale `CDVDDemuxFFmpeg::ConvertTimestamp` può troncare i PTS
  negativi vicini allo start: non viene invocato qui, preservando
  priming AAC -1024 campioni e la side data skip-samples 1024.
  Non è un'estrazione dell'intero ReadInternal/ABI.
* I veri AVFrame video arrivano a `GetPictureCommon` originale,
  `VideoPicture::CopyRef/Reset`, `CVideoBufferPoolFFmpeg`,
  `CConvertMatrix::GetYuvMat` e cache DAR originali già qualificati.
  Il SetRef sposta davvero AVFrame, 8 immagini e 6 riusi per codec;
  un riferimento rimane valido dopo la chiusura del formato e dei
  due decoder, poi la weak reference del pool scade.
* Usa il CLog e CServiceBroker logging originali già stagati,
  con sink host reale, non servizi finti. Non implementa l'intera
  sessione Kodi (input stream, rete, settings, programmi, timeout,
  seek, DRM, audio AddData o GUI).
 
La prova host esegue tre container sintetici già qualificati
(silenzio e due impulsi numerici, H264 originale sintetico).
Per AAC 24 packet, una side data priming 1024; PCM LE/BE 23 packet,
zero side data. Confronto di tutti i campioni 48 kHz e CRC video;
8 negativi e input nullo, uscita vuota senza successo parziale.
Nessun resampling, playback, throughput realtime o sync fisica.
 
Riproduzione host (sorgenti Kodi fissati e un solo insieme FFmpeg:
riutilizzare il work appena prodotto da `kodi-mixed-mp4-host/build_host.sh`):
 
```bash
bash kodi-mixed-original-bridge-host/build_host.sh \
  /path/kodi-pinned /tmp/mixed-host /tmp/bridge-work /tmp/bridge-evidence
```
 
Il codice stampa l'identità delle librerie statiche esistenti, i
blob originali, le prove di staging e gli effettivi simboli T del
host. Le librerie fmt/spdlog sono scaricate con SHA512 fissati
(o da archivio locale verificato). Nessun cache o workflow aggiunto;
il successivo gate nativo deve usare un unico prefisso FFmpeg
già qualificato e adattare solo il confine host/Wii U.
