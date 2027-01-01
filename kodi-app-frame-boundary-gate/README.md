# Diagnostica isolata del confine frame GX2GL

Il candidato AV ad85811d e la prova guest aad5c021 rimangono invariati:
su entrambi i core Cemu il frame 0 era corretto, ma il frame 1
restituiva esattamente tutti i byte RGBA del frame 0 (errore massimo 222),
anche dopo il ripristino reale di read/draw FBO a zero.

Questo gate genera una variante separata da blob sorgenti fissati,
mantiene lo stesso decoder H.264, renderer e oracolo pixel completi,
ma dopo ogni lettura verificata del FBO offscreen chiama il vero
GX2GL_Present. Sul framebuffer predefinito non disegna mai il video:
l'unico disegno/mirror iniziale è il menu. La chiamata prova insieme
flush, fine/inizio del frame, ring/deferred cleanup e swap del backend;
non attribuisce a uno solo di questi effetti il risultato, se positivo.
Non modifica la libreria GX2GL o il provider Cemu.

Criterio: 8 immagini distinte reali (3.279.360 pixel, max errore 3),
CRC YUV e PTS noti, FBO ripristinato dopo ogni lettura, confine frame
effettivo senza mirror video, decoder e pool rilasciati, exit 0.
Nessun AX, sincronizzazione A/V, riproduzione video visibile o garanzia
temporale; il candidato AV completo e il player originale non cambiano.
Il contenuto video e le immagini dei test sono sintetici originali.
