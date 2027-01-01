# Gate host e nativo Kodi CDVDStreamInfo originale

Dichiarazione completa originale CDVDStreamInfo con include selezionati dagli enum StreamType/Source/Flags/HdrType reali, vera dichiarazione DemuxCryptoSession ma fixture esclusivamente null. Corpi originali costruttori hint-to-hint, distruttore, Clear, Equal e Assign, vero FFmpegExtraData e libavutil già verificati. Non implementa gli overload CDemuxStream, non crea addon/crypto, non prova Open.

Fixture: campi default e trasferimento, copia profonda Extradata e condivisione reale metadata HDR, maschere di confronto ID/extradata, differenze audio/colore e HDR rational/luminance/light/DOVI, comportamento originale del comparatore che ignora alcuni campi copiati (aspect/orientation/source/filename/dvd/codecOptions); Clear originale conserva demuxerId mentre azzera gli altri e rilascia proprie referenze. Nessuna correzione silenziosa e nessuna pretesa del flusso demux completo.

Dopo la verifica host, stesso fixture su Wii U C++17/WUT con reale OSReport; riuso del prefisso FFmpeg-filter già verificato, solo libavutil. L'RPX prova la compilazione; gate Cemu separato per esecuzione.
