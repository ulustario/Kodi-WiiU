# Lettore XBT v2 originale Kodi su Wii U (gate indipendente)

Questo gate compila `CXBTFReader`, `CXBTFBase`, `CXBTFFile` e `CXBTFFrame`
dal commit Kodi 21.3 fissato, con manifest SHA-256 dei sorgenti originali e
staged. Il parsing resta quello upstream; i confini file/offset sono resi
espliciti per il target WUT (chiusura automatica dopo parsing fallito,
verifica lunghezza reale, conteggi, duplicati, dimensioni e offset uint64).

La conversione little-endian usa le funzioni Kodi originali e
`WORDS_BIGENDIAN` nel target PPC. `fseek`/ `ftell` delimitano il range
rappresentabile dello stdio, quindi non si promettono file oltre il range
`long` della piattaforma. Nessun provider file fittizio.

## Prove

- Bundle v2 generato sinteticamente con due entry e tre frame BGRA non
  compressi: dimensioni, alpha/opaque, durata, loop, offset a 64 bit,
  contenuto esatto e guardie della destinazione.
- 11 bundle malformati e file assente: magic/versione, file/header
  troncato, conteggio file/frame, duplicato, offset/size fuori limite,
  dimensione zero. Rifiuto e handle/cache puliti.
- Caricamento fuori range e puntatore nullo, riapertura, recupero e chiusura.
- 28 condizioni effettive e tre marker di metadati/payload con FNV
  indipendente. Host con file reali; RPX collaudabile in Cemu con contenuto
  reale, non incorporato come sostituto.

Il workflow pubblica RPX e `content/xbt-fixtures/` separati nello stesso
artefatto per lanciare il titolo con cartelle sorelle `code/` e `content/`.
Il percorso guest WUT da verificare è `fs:/vol/content/xbt-fixtures/`.
Nessun asset originale, skin protetta, gioco o firmware.

**Limiti:** questa è la sola base lettore XBT e non una GUI Kodi completa.
LZO compresso, decodifica GPU delle texture, manager delle skin, VFS remoto
e integrazione con il renderer sono gate successivi. Non si dichiara
compatibilità del guest finché i log reali non la confermano.
