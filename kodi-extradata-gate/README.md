# Gate host e nativo Kodi FFmpegExtraData originale

Classe originale completa (FFmpeg.h75–109) e corpi originali (FFmpeg.cpp138–214) compilati con l'effettivo allocator libavutil dallo stesso archivio upstream FFmpeg6.0.1 del target, build host minimale e separata. Nessun decoder, servizio, I/O di rete o reset fittizio.

Fixture sintetico: default/size0, copia profonda/padding iniziale azzerato, move constructor e move-assignment originale a scambio, self move, riuso allocazione e shrink. Il test mostra esplicitamente che l'originale non azzera il nuovo padding dopo shrink (lettura dentro il precedente payload allocato), mentre fresh copy e crescita riallocata hanno padding zero. TakeData trasferisce il puntatore e richiede av_free del chiamante. Il comportamento originale resta intatto; nessuna correzione silenziosa e nessuna garanzia di sicurezza completa.

Dopo la verifica host, stesso fixture originale su Wii U C++17/WUT con OSReport reale; riuso del prefisso FFmpeg-filter già verificato, collegamento della sola libavutil. Il gate Cemu separato verifica l'esecuzione dell'RPX immutabile.
