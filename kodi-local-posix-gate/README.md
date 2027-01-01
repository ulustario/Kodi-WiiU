# Kodi Wii U: primo collegamento locale CFileFactory/CPosixFile, solo host

**Gate diagnostico, non un port VFS completo.** Usa il commit originale
Kodi `a3a448d26b8d560a65655dab2cd122994dc4e146`, verificando tutti i blob
di partenza e registrando SHA-256 dei sorgenti prodotti. Il gate non
configura rete, account, credenziali, VFS add-on o un CFile completo.

## Confine realmente collegato

- Il profilo `KODI_WIIU_LOCAL_VFS_TEST` conserva il ramo originale locale
  di `CFileFactory::CreateLoader(const CURL&)`, che crea il vero
  `CPosixFile`. Prima del ramo applica una restrizione esplicita ai
  percorsi del test e rifiuta schemi esterni e proprietà URL di rete.
  Non compila il percorso iniziale di WakeOnAccess/add-on cache e non
  sostituisce servizi mancanti con successi fittizi.
- Costruzione del vero CURL tramite costruttore predefinito e metodo
  originale SetFileName; SetProtocol e le funzioni originali richieste
  sono presenti, così come CUrlOptions e Variant originali. Non
  utilizza né collega CURL::Parse o l'overload di fabbrica da stringa:
  quei percorsi hanno dipendenze reali CUtil/URIUtils/CFile::Stat
  per gli archivi impliciti.
- CPosixFile completo, IFile, AliasShortcutUtils originali; ABI
  POSIX Wii U esplicita senza TARGET_LINUX. I simboli stat64/fstat64
  mancanti vengono associati alle vere stat/fstat solo nella
  configurazione Wii U dopo gli assert della larghezza di off_t e
  st_size. Nessuna dichiarazione fittizia di statx o lseek64.
- Limita gli offset al dominio FSA32 prima della chiamata reale e evita
  l'overflow INT64_MIN. Troncamento via questo adattatore non supportato
  esplicitamente: il problema WUT del cursore dopo ftruncate va risolto
  separatamente. La vera rename sullo stesso volume è conservata;
  EXDEV non tenta copia/eliminazione senza il CFile originale.
  IOCTRL_NATIVE manca e restituisce ENOTSUP; il resto non viene
  dichiarato collaudato. Non è un sandbox per URL arbitrari:
  il test crea una directory propria ed usa solo nomi fissi.
- Riuso del core logging CLog già qualificato e del ciclo di vita
  ServiceBroker originale; su host il provider di log usa un vero
  sink stderr spdlog. Nessun CServiceBroker fittizio.

## Riproduzione host

Fornire un checkout del commit Kodi fissato, gli archivi sorgenti
fmt 9.1.0, spdlog 1.10.0, pcre 8.45, libcdio 0.80 corrispondenti
ai manifesti originali e una directory di output nuova:

```sh
bash host/build.sh /path/to/xbmc /path/to/archives /path/to/fresh-output
```

Il test crea un file con pattern sintetico di 64 byte in directory
temporanea propria, usa il loader autentico, controlla lettura,
scrittura, EOF, Stat, rinomina e cancellazione, quattro limiti seek
che non mutano il cursore, nove rifiuti URL, rifiuto diretto, e
troncamento non supportato senza modifica. Verifica simboli di
collegamento e assenza di servizi non disponibili. Successo host
effettivo; nessun eseguibile PPC32 o risultato console implicato.

Passo successivo: compilazione PPC32/WUT del medesimo profilo e
collaudo della vera SD sintetica su provider Cemu qualificato, dopo
la verifica separata della correzione WUT di stat. Rimangono fuori
CFile completo, factory di tutti i protocolli, parser URI completo,
file oltre il limite FSA, durabilità fisica e ogni rete/autenticazione.
