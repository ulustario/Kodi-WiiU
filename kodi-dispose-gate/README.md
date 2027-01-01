# Gate host Kodi Dispose software

Corpi originali CDVDVideoCodecFFmpeg::Dispose e FilterClose con dichiarazione diagnostica dei soli campi originali usati, vera enum VCReturn e completa dichiarazione originale IHardwareDecoder/IDVDResourceCounted. Nessuna istanza hardware, nessuna implementazione sostitutiva e nessuna pretesa di full ABI del codec.

Host FFmpeg 6.0.1 esatto dallo stesso archivio upstream del prefisso nativo, con decoder H264 effettivo e vero grafo buffer/null/buffersink, no rete, no decoder hardware host, LGPL. Fixture sintetico verifica context realmente aperto, tre AVFrame con callback AVBufferRef, riferimento esterno all'output e buffer realmente trattenuto nel grafo, Dispose annulla i puntatori e libera solo le proprie referenze. Rilascio esterno e callback una volta sola; Dispose ripetuto e stato parzialmente allocato. Nessuna prova del ramo hardware non nullo, settings, GetPicture o Open originale.
