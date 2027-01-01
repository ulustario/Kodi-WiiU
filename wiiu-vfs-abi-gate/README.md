# Prerequisito locale VFS Wii U (gate separato)

Questo gate verifica il livello reale delle API file POSIX esposte da newlib/WUT,
non ancora `XFILE::CFile`, `CFileFactory`, SMB, la libreria multimediale Kodi o
un add-on. Non modifica codice Kodi, servizi di sistema, rete o credenziali.

## Prove riproducibili

- `build_host.sh <build> <artefatti>` compila la stessa sonda con il compilatore
  host e verifica le operazioni su una cartella temporanea. Fixture originale
  sintetica del repository, `sample.mp4` (10061 byte, CRC32 `d764e49b`); nessun
  contenuto esterno. Il caso negativo con contenuto errato deve fallire.
- `build.sh <build> <artefatti>` usa l'immagine devkitPro fissata: asserzioni
  ABI (`off_t` e `stat.st_size` 64 bit, `ssize_t` 32 bit signed), indirizzi
  reali delle funzioni obbligatorie e link finale PPC big endian. I link
  opzionali `stat64`, `fstat64`, `lseek64`, `ioctl`, `posix_fadvise`, `fdatasync`
  restano osservazioni separate; nessuna disponibilità inventata.
- Il programma RPX apre il filesystem WUT reale attraverso `WHBMountSdCard`,
  percorso `fs:/vol/external01`, e richiede `sample.mp4` nella radice SD
  predisposta per il test. Verifica stat, directory, fstat, CRC, lettura EOF,
  seek/lettura e seek negativo, poi osserva un seek in sola lettura oltre 2 GiB.
  Un rifiuto esplicito è registrato, una posizione troncata è un errore; non
  viene creato alcun file di grandi dimensioni.
- Verifica mkdir esclusivo, open esclusivo, scrittura 64 byte, fsync, lettura,
  ftruncate a 31 byte, rename, riapertura, EOF, rifiuto di scrittura su fd in
  sola lettura, unlink, rmdir, smontaggio. Non rimuove directory preesistenti,
  non sovrascrive i file di origine. I soli file di test sono creati nella
  directory dedicata `wiiu-vfs-probe.dir` e rimossi dal programma.

Il successo della compilazione non equivale al successo dell'esecuzione
nativa. Il successivo gate emulatorio deve fissare hash RPX/fixture/provider,
verificare tutte le righe `KODI_WIIU_VFS_*` in ordine e l'uscita reale 0;
eventuali differenze o errori dei servizi reali devono restare visibili.

## Motivazione sorgente e limiti

Kodi originale `CPosixFile` usa stat/fstat/lseek, `CFileFactory` instrada per
URL/protocollo, `CFile` dipende inoltre da servizi, cache e factory. La
compilazione isolata dei componenti non dimostra linking/servizi completi.
Per il futuro confronto con `CPosixFile` è essenziale distinguere l'ABI
larghezza 64 bit dal limite del dispositivo: WUT v1.9.2
`libraries/wutdevoptab/devoptab_fsa_seek.cpp` usa offset FSA 32 bit e rifiuta
oltre `UINT32_MAX`; non si promette lettura >4 GiB né supporto SMB.
