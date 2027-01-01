# Gate nativo mixed MP4/MOV

La prova PPC32 big-endian collega gli stessi sorgenti host
`kodi-mixed-mp4-host/source/mixed_decode.cpp` e gli helper audio
originali fissati, un solo nuovo prefisso FFmpeg 6.0.1 (H.264 software,
AAC, PCM LE/BE, demux MOV) e nessuna rete o resampling. Non usa i
prefissi audio/video separati né tocca i gate AV, SD o player.
Il nuovo prefisso non viene messo in cache prima del collaudo
effettivo; il RPX è una diagnostica separata.

Le fixture sono i container remuxati dal generatore host
(FFmpeg CLI 7.1.6, stream copy) della clip H264 sintetica originale
e del silenzio con due impulsi numerici già qualificato. Il piccolo
archivio testuale xz/base64 contiene esclusivamente tali container
sintetici, non i risultati del decoder. Il manifest verifica
l'identità prima della generazione del header; CRC video e
riferimento audio sono invece estratti dalle fixture originali
fissate, indipendenti dal codice misto.

Criterio guest: tre container, 24 frame/165.888 byte YUV copiati
con CRC e PTS/durata reali, 92.160 campioni stereo 48 kHz confrontati
dopo il rilascio input, nessuna ricampionatura; interleave effettivo,
due drain EOF e AVFrame trattenuto dopo la chiusura del formato,
rilasciato in seguito; 8 negativi e input nullo/lunghezza illecita.
Nessuna presentazione, audio fisico, sincronizzazione A/V né
throughput realtime. Il collegamento ai corpi originali Kodi
GetPictureCommon/VideoBufferPool e alla pipeline GX2GL/AX resta una
prova successiva separata.
