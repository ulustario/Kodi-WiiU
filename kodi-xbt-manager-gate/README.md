# Gate originale XbtManager locale

Riusa il vero lettore XBT v2, il metodo statico UnpackFrame, CLog e
CCriticalSection, già verificati separatamente. Tutti i bundle sono
sintetici, generati dal reale compressore LZO 2.10.

Il sorgente Kodi a3a448d26b8d560a65655dab2cd122994dc4e146 è verificato
per blob. XbtManager conserva i corpi originali di cache e gestione dei
reader; un include esplicito <mutex> mantiene il confine OS.
Il gate definisce `KODI_XBT_LOCAL_ONLY`: NormalizePath accetta soltanto
file locali (stesso valore del primo ramo di CURL::Get) o il valore host
del vero CURL per xbt; URI annidati, protocollo remoto e NUL sono
rifiutati esplicitamente. Non viene fornito un falso parser o VFS.
La dichiarazione completa CURL originale è usata con i metodi effettivi
SetFileName, SetProtocol, Decode, Encode, IsProtocolEqual e
GetDirectorySeparator; UrlOptions e Variant sono reali. Il corpo
Variant è mantenuto identico, con l'eccezione di warning per due
parametri lambda inutilizzati solo nella sua unità di compilazione.

I 22 nuovi controlli verificano alias locale/xbt, opzioni URL reali,
reader condiviso, elenco, due bundle distinti, payload BGRA raw e LZO,
rifiuto errori, rilascio del manager con oggetti condivisi ancora vivi
ma chiusi, riapertura di un oggetto nuovo e chiusura finale. Il test
aggiuntivo host cambia davvero il mtime di una copia temporanea di una
fixture e verifica il reload originale. Non modifica il content della
console; reload timestamp guest non verificato.

Conserva i 44 controlli precedenti con i sei veri errori CLog.
Il prefix LZO nativo minimale riusa lo stesso sorgente e configurazione
del gate dual-mode verificato: archivio statico, header, licenza,
identità toolchain/configurazione, manifesto completo e 67 membri
ELF32 big-endian PowerPC ET_REL. Niente cache della build temporanea.
Solo il build nativo riuscito è eleggibile al salvataggio.

Non prova Parse generale, VFS remoto/archive, impostazioni skin,
manager GUI completo, upload texture/render, sicurezza generale di
bundle non fidati o hardware reale. Il gate Cemu successivo deve
eseguire esattamente il RPX nativo prodotto.
