# Gate MP4/MOV audio-video misto (host)
 
Un unico prefisso FFmpeg 6.0.1 statico: demux MOV, H.264 software
YUV420P, AAC, PCM signed 16-bit LE/BE. Niente rete, protocolli,
resampling, hardware decode, riproduzione grafica o audio, clock fisico.
La prova è deliberatamente limitata alla clip sintetica originale
di 8 frame 96x48 a 25 fps e 320 ms di stereo nativo 48 kHz.
 
`generate_fixture.py` verifica i blob originali e rimuxa senza
ricodificare; l'audio contiene esclusivamente silenzio e due impulsi
numerici sintetici. Il riferimento AAC è quello indipendente già
qualificato dal gate audio. Non vengono distribuiti media esterni.
I container MOV PCM sono distinti dal contenitore MP4 AAC.
 
`mixed_decode.cpp` apre un solo AVFormatContext/custom AVIO, trova
esattamente una traccia video e una audio, instrada i pacchetti ai due
decoder (conteggi e interleave reali) e sottopone entrambi a drain EOF.
I PTS video vengono riscalati in microsecondi come Kodi; l'audio rimane
in unità di campioni 48 kHz, senza resampling. Le routine di AVIO e
conversione campioni sono estratte byte-identiche dal gate audio.
Tutti i 55.296 byte YUV su 8 frame sono verificati tramite CRC origine,
e 30.720 campioni stereo tramite riferimento indipendente
(AAC tolleranza 1 LSB, PCM zero). Viene trattenuto un vero AVFrame e
ricontrollato dopo la chiusura di formato, AVIO e sotto-decoder;
i dati in uscita sono owning e ricontrollati dopo aver azzerato l'input.
Con input non valido il risultato non pubblica dati parziali.
 
`bash kodi-mixed-mp4-host/build_host.sh /tmp/kodi-mixed-work`
richiede g++, make, Python 3, ffmpeg CLI (solo remux), curl.
Compila la sorgente FFmpeg fissata SHA512; esegue prova normale e
ASAN/UBSAN del wrapper (non della libreria FFmpeg, LSan disabilitato
per compatibilità con runner/sandbox). Nessun cache o target nativo.
 
Otto negativi: 44.1 kHz, mono, offset audio reale 40 ms,
file silenzioso, solo audio, tre tracce, durata audio corta,
MP4 troncato; anche input nullo. Non è ancora CDVDVideoCodecFFmpeg
GetPictureCommon di Kodi, CVideoBufferPoolFFmpeg, il player misto
nativo né la sincronizzazione A/V: prossimo checkpoint separato.
