# Gate reale XBT / LZO

Questo gate amplia il lettore XBT v2 gia' collaudato. Non è il gestore
delle texture completo né carica skin Kodi originali. Tutti i file sono
sintetici, generati con il vero compressore LZO upstream.

- Kodi commit a3a448d26b8d560a65655dab2cd122994dc4e146;
  blob e corpo del metodo statico CTextureBundleXBT::UnpackFrame verificati.
  Il corpo è identico all'originale; la dichiarazione proiettata comprende
  solo il metodo statico, non pretende ABI completa della classe.
- CXBTFReader originale con le limitazioni stdio/WUT gia' verificate;
  vengono riutilizzati tutti i 28 controlli precedenti.
- CLog e ciclo di vita CServiceBroker originali gia' collaudati; sink host
  stdout e vero sink OSReport nativo; 6 errori reali attesi.
- LZO 2.10 (GPL v2+), archive SHA256
  c0f892943208266f9b6543b3ae308fab6284c5c90e627931446fb49b4221a072
  come ricetta devkitPro [switch/liblzo2](https://github.com/devkitPro/pacman-packages/blob/master/switch/liblzo2/PKGBUILD);
  compilazione statica in C portabile, senza assembly.
  Per i flag PPC si segue [wiiuvars.sh](https://github.com/devkitPro/pacman-packages/blob/master/dkp-toolchain-vars/wiiuvars.sh).
- Vera fixture compressa di 39 byte con 256 byte BGRA, digest indipendente
  FNV deb16045. Controlli raw, flusso troncato/corrotto, lunghezze
  decompresse errate piccola/grande, offset illecito, reader chiuso,
  recupero/riapertura.
- LZO non viene ancora messo in cache; si riusa soltanto il prefisso
  fmt/spdlog nativo verificato, con manifest e controllo architettura.
- La provenienza del proprio commit viene controllata con safe.directory
  esplicita e GITHUB_SHA; un valore assente non puo' diventare artefatto PASS.

Esclude l'intera ABI TextureBundle, apertura automatica della skin e dei
temi, manager/cache texture, upload/render, limiti assoluti di memoria dei
bundle non fidati, hardware reale. Il primo gate verifica build nativa e
host; un distinto gate eseguira' lo stesso RPX su Cemu con contenuti locali.
