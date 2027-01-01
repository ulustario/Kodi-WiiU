# Diagnostica host reale: forma dei filename e bitmap FreeType
Ritaglio verificabile, non ABI completa né renderer CGUIFontTTF/CGUILayout.
Usa i corpi originali `CGUITextLayout::AppendToUTF32(wide)` e
`CGUIFontTTF::GetHarfBuzzShapedGlyphs` da Kodi 21.3 a3a448d26, dichiarazione
diagnostica minima con i tipi originali Glyph/RunInfo, reale hb_font_t.
Nessun servizio GUI/CFile/charset global fittizio. ASCII controllato; Bidi,
stili grafici, font manager e rendering non sono qui implementati.
 
Costruisce reali statiche FreeType2.13.2 e HarfBuzz8.3.0 da archivi verificati
SHA512 come Kodi (licenze nei risultati). FreeType senza dipendenze opzionali:
non è il profilo desktop completo; HarfBuzz con interop FreeType vera.
Il font originale diagnostico CC0-1.0 è generato da 14 semplici glifi inclusa
.notdef, nessun asset di terzi, FontTools4.61.1. Hash TTF deterministico
b2fec0e0bf5c2509d1a263ce654394478ef4cef8e0ab96ef501572a31f0d1b81.
Il test usa nomi sintetici malformed.mp4 e sample.mp4, verifica gli ID/cluster
di tutti i 23 caratteri e bit stile mascherati dall'originale; la rasterizzazione
usa chiamate FT_Load_Glyph (TARGET_LIGHT), FT_Get_Glyph, FT_Glyph_To_Bitmap
come CacheCharacter originale, non il suo corpo completo. Verifica bitmap gray
a pitch positivo/uguale larghezza, coverage, CRC ripetibile, cleanup; nessun
finto rendering, nessun font grafico originale né filesystem Wii U attivo.
La futura prova nativa deve usare le stesse sorgenti/fixture e confrontare
esattamente metriche e CRC con l'oracolo host congelato. Poi eventuale
atlas R8, shader font originale e pixel FBO. Non è filename UI già disponibile.
