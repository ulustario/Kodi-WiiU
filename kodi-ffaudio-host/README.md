# FFmpeg 6.0.1 audio PCM48k, studio host separato
Nessun workflow, cache target o modifica al primo launcher video muto.
Prova standalone di stream audio-only MOV/MP4 (max 16 MiB), custom AVIO
memory con read/seek reali e deny io_open esterno, decoder AAC/PCM S16LE/BE
FFmpeg6.0.1 effettivo (stessa tar SHA512 già pin di Kodi). Config minimale:
no protocollo, network, swresample, asm, GPL/nonfree; non usa una libreria
host finta o dati protetti. Stream stereo esatto layout native L/R, rate48000,
timebase 1/48000, start0, durata finita max10s; no fallback su PTS mancanti,
corruzione, sample format o rate non supportato. Blocchi consecutivi,
automatico trim priming FFmpeg e vero send/receive/drain EOF. S16 copiato
bit-esatto, AAC FLTP convertito numericamente a S16 con saturazione
(no remapping, no resampling). Output vector own-copy interleaved rimane
valido dopo AVFrame/AVPacket/AVCodec/AVFormat/AVIO free e distruzione input;
su ogni errore nessun output accettato. Future file A/V deve demux una
sola volta su AVFormatContext e passare packet a audio/video, non aprire
due volte. Il path SD iniziale del collega rimane video-only.

Fixture originale: 15360 campioni/canale, 320ms a 48k; silenzio con impulsi
L4800 +1234, R12000 -2345; nessuna musica. FFmpeg CLI 7.1.6 genera
AAC LC e PCM MOV LE/BE; decode reale con FFmpeg6.0.1 libavcodec60.3.100
host scalar. Effettivi AAC 16 packet (priming incluso) → 15 blocchi e
15360 sample/canale, picchi918/1752 esattamente agli indici4800/12000.
PCM LE/BE 15 packet/blocchi, identici all'input, picchi1234/2345
e un solo nonzero per canale. Cross-check CLI indipendente 7.1.6
AAC output61440B SHA7fef9b4d8f73da2d477ee260f4d51a96788aa64b7d44db067f96cd18eca0bd02
max sample error0; PCM LE/BE SHA8a20fd8813e4fde13126d73671bbeb446f88fec4d052807bfbe119b1240fd99b zero error.
Reject 44100, mono, truncated AAC, invalid pointer/length and corruption,
PTS noncontigui e durata inconsistente. Alcuni negativi checked dal
codice senza fixture dedicata; non dichiarati test guest.
Host comando: `bash build_host.sh <empty-work-dir>`. Solo prova host,
niente native PPC/Cemu né audio/AV sync hardware. Decoder può alimentare
`audio_start(pcm.data(),frames,rate,channels)` del gate AX quando
verificato; conserva il vector solo fino alla copia owning AX.
