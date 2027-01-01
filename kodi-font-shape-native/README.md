# Diagnostica nativa shape e raster FreeType
Riuso byte-esatto del font CC0 e delle 40 righe host del run53152318497,
artifact18406208557. Non costruisce il renderer/font manager completo.
Il solo adattamento del probe host è std::printf → OSReport e l'entry
Wii U su font incorporato; i corpi originali di shaping, raster test e
oracolo restano identici. Nessun servizio, GL, rete, CFile o asset terzo.
 
Compila statiche minime FreeType 2.13.2 senza dipendenze opzionali,
HarfBuzz 8.3.0 con interop FreeType vera, toolchain WUT/PowerPC fissata.
Verifica tutti gli oggetti ELF32 BE PPC, link e simboli effettivi. Esporta
soltanto header/librerie/licenze/manifest dell'installazione, nessun cache
save finché la prova guest esatta non passa. In Cemu il medesimo RPX deve
riprodurre tutte le 40 righe host, incluse metriche e CRC raster, e terminare
realmente 0 nei due backend. Il risultato nativo è diagnostico, non
rendering di testo o verifica hardware.
