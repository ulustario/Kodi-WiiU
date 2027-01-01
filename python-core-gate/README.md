# CPython 3.11.7 offline core viability, Wii U

**Stato:** proof host CPython reale verificata; build/guest Wii U ancora da
verificare. Questo gate non è Kodi completo, non implementa API `xbmc*`,
non dipende dal primo launcher UI/video e non abilita connessioni di rete.

## Sorgenti e test riproducibili

- Kodi Omega 21.3 pin `a3a448d26b8d560a65655dab2cd122994dc4e146`;
  [PYTHON3-VERSION](https://github.com/xbmc/xbmc/blob/a3a448d26b8d560a65655dab2cd122994dc4e146/tools/depends/target/python3/PYTHON3-VERSION)
  fissa Python 3.11.7, SHA512
  `11e06f2ffe1f66888cb5b4e9f607de815294d6863a77eda6ec6d7c724ef158df9f51881f4a956d4a6fa973c2fb6fd031d495e3496e9b0bb53793fb1cc8434c63`.
  Archivio ufficiale python.org verificato prima di estrarre; originale LICENSE
  conservata nelle prove. Nessun binario commerciale incluso.
- Host interpreter compilato da questo archivio, non Python di sistema;
  `freeze_probe.py` usa CPython esatto per serializzare codice Python reale di
  `encodings`, `aliases`, `utf_8`, `ascii`, `latin_1` e solo il nostro probe
  sintetico. Registra hash SHA256 del sorgente e del marshal per ciascun
  modulo. Il codice non dipende da file stdlib sul target.
- `PyImport_FrozenModules`, `PyImport_AppendInittab`, `PyPreInitialize`,
  `Py_InitializeFromConfig`, `PyImport_ImportModule`, `PyObject_CallNoArgs`,
  `Py_FinalizeEx` originali. Config isolata, filesystem UTF8, path fittizio
  e niente site, segnali, script esterni, bytecode, variabili ambiente.
  Callback C `wiiu_probe.record` è una **sonda sintetica**, non un finto modulo
  Kodi: due label Unicode in UTF8 6 e 3 byte, due ID locali, ritorni 100/101;
  tipo sbagliato e UTF8 overlong devono essere respinti. Log e uscita 0
  richiesti dall'oracolo indipendente; format/ELF non prova esecuzione.
- `prepare_cross.py` verifica SHA256 esatto dei due file `configure` e
  `configure.ac`. I due switch originali rifiutano `powerpc-unknown-eabi`:
  aggiungere solo quel caso con sistema WiiU e CPU reale (MACHDEP wiiu), senza
  fingere Linux. POSIX viene rilevato dai veri header/linker WUT. `Setup.local`
  esclude socket, TLS, ctypes e subprocess/multiprocess; dynamic loading
  disabilitato con `DYNLOADFILE=dynload_stub.o`. I flag `ac_cv_file__dev_ptmx=no`
  e `ac_cv_file__dev_ptc=no` documentano l'assenza dei device PTY del test;
  niente macro di funzionalità inventate. CPython 3.11 richiede pthread:
  qualunque problema di compilazione/link/runtime resta un blocker da
  risolvere, non una ragione per aggiungere stub POSIX ciechi.
- Seed fisso `PyConfig.use_hash_seed=1` **solo** per questa sonda isolata, per
  non dipendere da entropia ancora non provata. Non è casualità sicura e non
  viene adottato nel launcher/port generale. Nessuna prova di `os.urandom`,
  certificati, hostname TLS, stream o credenziali; nessuna connessione.

La build nativa usa il container devkitPro già fissato nel repo, configura e
compila una vera `libpython3.11.a` cross e linka l'RPX con toolchain WiiU.
Verifica ogni header dell'archivio ELF32/PPC BE, macro effettive dal compilatore,
MACHDEP, simboli Python effettivamente linkati, assenza dei moduli esclusi,
map, formato Cafe RPX/WUHB e SHA. Il target usa OSReport/WHBProcInit e
WHBProcShutdown come i gate precedenti. Non si dichiara successo guest prima
che un run Cemu (JIT/interpreter) fornisca `KODI_PY_CORE_PASS` e `EXIT rc=0`.

```sh
bash python-core-gate/build_host.sh \
 /percorso/PYTHON3-VERSION build/py-host artifacts/py-host
# Nel container devkitPro pin del workflow:
bash python-core-gate/build_native.sh \
 /percorso/PYTHON3-VERSION build/py-native artifacts/py-native
```

### Correzione del primo blocco di compilazione nativa

Il primo job nativo ha configurato correttamente il target PPC big-endian a 32 bit,
ma newlib in C11 espone `ssize_t` senza la macro `SSIZE_MAX`. Il sorgente
originale sceglie `ssize_t` in `Include/pyport.h`; solo su Wii U, in assenza
reale della macro e a parità di larghezza tra `size_t` e puntatore, si usa
`INTPTR_MAX` come nel ramo originale immediatamente successivo. Il typedef
nativo rimane invariato. Un assert di compilazione sul vero target verifica
larghezza 32 bit, segno e i limiti `[-2147483648,2147483647]` prima di
compilare l'interprete. Nessuna dichiarazione di funzione inventata.

### Secondo blocco: risorse e statvfs

Il test reale successivo conferma l'ABI di `ssize_t` a 32 bit. Sono emersi
poi due problemi puntuali nella compilazione originale CPython: la routine di
test volutamente in crash del modulo `faulthandler` assume la disponibilità
di `RLIMIT_CORE` per il solo fatto che esiste `sys/resource.h`; su Wii U si
protegge quella routine con la disponibilità effettiva della costante, senza
rimuovere il normale gestore di errori. In `posixmodule.c` il convertitore
comune dei risultati `statvfs` era protetto solo da `HAVE_FSTATVFS`: il
configure reale trova `statvfs` ma non `fstatvfs`. Il helper è ora condiviso
quando esiste almeno una delle API; il metodo `fstatvfs` resta sotto il suo
controllo originale. Nessuna API del sistema viene simulata.

### Terzo blocco: nomi delle variabili timezone newlib

La compilazione nativa è avanzata oltre `faulthandler` e `statvfs`; in
`timemodule.c` mancano i nomi non prefissati `timezone` e `daylight`.
La [time.h originale newlib](https://github.com/devkitPro/newlib/blob/master/newlib/libc/include/time.h)
dichiara `_timezone`, `_daylight` e l'alias POSIX `tzname`. Solo su Wii U si
mappano i primi due nomi reali, lasciando intatta la logica temporale CPython.
Un test C11 con la configurazione originale del target verifica compilazione
**e linking** dei tre simboli e `tzset` prima dell'interprete: non ne simula
valori o comportamento, e non promette ancora la correttezza dell'orologio
su hardware.

### Quarto blocco: reale disponibilità dei simboli POSIX

Il test nativo ha ora completato l'archivio CPython, 145 oggetti ELF32 PPC
big-endian; anche il link ABI timezone è passato. Il link finale RPX ha
rilevato quattro API (`chroot`, `fchdir`, `fdatasync`, `setgroups`) dichiarate
negli header ma prive di definizione nel linker del target. Il `config.log`
mostra che CPython originale usa `PY_CHECK_FUNC`, un controllo di sola
compilazione: la dichiarazione basta a produrre un falso positivo.

Per le sole quattro API il controllo staged di `configure` e il
corrispondente sorgente `configure.ac` usano il collegamento effettivo di
un puntatore volatile alla funzione. Se il simbolo è realmente disponibile
il test passa; altrimenti il consueto meccanismo Autoconf disabilita quella
API. Non si introduce alcuna implementazione fittizia, né si forza l'esito
del cache, né si cambia la disponibilità delle altre funzioni.

### Sonda diagnostica allocazioni (solo variante di prova)

Il primo RPX originale è stato compilato e linkato, ma in Cemu JIT ha
restituito `Py_InitializeFromConfig` con `memory allocation failed`, uscita
4. Questo non prova un esaurimento fisico della RAM: CPython può restituire
lo stesso stato per altre condizioni interne. La nuova variante opzionale
`KODI_PY_ALLOC_TRACE=1` installa dopo `Py_PreInitialize` tre hook ufficiali
`PyMemAllocatorEx` (RAW/MEM/OBJ); ogni chiamata usa esattamente il precedente
allocatore con il medesimo contesto, restituisce lo stesso risultato e non
alloca memoria per le statistiche. Contatori atomici e il primo risultato
NULL vengono registrati solo prima/dopo l'inizializzazione; si registra
anche il campo originale `PyStatus.func`. Non si modifica il risultato o
la condizione di successo originale. Nessuna modifica a heap, RNG o rete.
Il primo RPX verificato resta un artefatto immutabile separato. Il test host
separato imposta un limite reale di memoria al solo processo figlio e
richiede che la precedente allocazione da 128 MiB restituisca NULL, senza
iniezione di un finto allocatore.

### Provider TSS nativo qualificato prima dell'interprete

Entrambe le esecuzioni Cemu della variante diagnostica hanno rilevato zero
allocazioni fallite e lo stato originale `_PyGILState_Init`: il problema
è la creazione della chiave TSS, non la quantità di RAM. Il provider
`python-tss-gate/source/wiiu_tss.c` è stato verificato separatamente con
pthread reali, collisioni, generazioni, cleanup, JIT e interprete (run
`53145503474`). Si collega qui l'identico oggetto direttamente: i riferimenti
deboli di libsysbase non estraggono automaticamente un archivio statico.
Verifica sorgente SHA256, mappa di link e quattro simboli forti nel file ELF.

Il provider si inizializza prima di qualsiasi API CPython, quindi rimane
attiva la logica originale di `_PyGILState_Init` e `PyThread_tss_create`.
Dopo la normale `Py_FinalizeEx` si pulisce esplicitamente il record del
thread corrente, si controllano chiavi/record e si esegue shutdown. Su
una inizializzazione parziale fallita non si cancellano arbitrariamente
chiavi; si registra lo stato e si conserva l'esito negativo. Le cinque
righe originali di successo restano necessarie. La qualifica riguarda
solo TSS con destructor NULL e lo slot applicativo riservato: non è una
promessa generale di compatibilità POSIX, hardware, add-on, rete o RNG.

## Requisiti Kodi reali: integrazione successiva, non simulata

1. [XBPython.cpp](https://github.com/xbmc/xbmc/blob/a3a448d26b8d560a65655dab2cd122994dc4e146/xbmc/interfaces/python/XBPython.cpp)
   inizializza i moduli prima di Python e conserva lo stato principale/GIL;
   [AddonPythonInvoker.cpp](https://github.com/xbmc/xbmc/blob/a3a448d26b8d560a65655dab2cd122994dc4e146/xbmc/interfaces/python/AddonPythonInvoker.cpp)
   registra via `PyImport_ExtendInittab` i veri xbmc, xbmcgui, xbmcplugin,
   xbmcaddon, xbmcvfs e xbmcdrm. Qui nessuno di questi è sostituito da mock.
2. [PythonInvoker.cpp](https://github.com/xbmc/xbmc/blob/a3a448d26b8d560a65655dab2cd122994dc4e146/xbmc/interfaces/python/PythonInvoker.cpp)
   usa `Py_NewInterpreter`, `PyEval_RestoreThread/ReleaseThread`, LanguageHook,
   `PyRun_FileExFlags`, `Py_EndInterpreter`; `getAddonModuleDeps` risolve i veri
   modulo-add-on abilitati via `CServiceBroker::GetAddonMgr`, special:// e
   dipendenze ricorsive. Prossimo gate dopo core: subinterprete/GIL e TLS
   thread effettivi WUT, then bootstrap stdlib e VFS locale letto/scritto.
3. [SWIG CMake](https://github.com/xbmc/xbmc/blob/a3a448d26b8d560a65655dab2cd122994dc4e146/xbmc/interfaces/swig/CMakeLists.txt)
   richiede host SWIG 4.2.0 (pin tools/depends), Java e Groovy 4.0.26, Commons
   Lang 3.17.0, Commons Text 1.13.0; genera i veri wrapper con XML+template.
   Non basta compilare CPython; serve compilare e linkare i wrapper effettivi,
   AddonClass/CallbackHandler/LanguageHook, manager ed oggetti GUI/player.
4. [ModuleXbmcvfs.cpp](https://github.com/xbmc/xbmc/blob/a3a448d26b8d560a65655dab2cd122994dc4e146/xbmc/interfaces/legacy/ModuleXbmcvfs.cpp)
   e [File.cpp](https://github.com/xbmc/xbmc/blob/a3a448d26b8d560a65655dab2cd122994dc4e146/xbmc/interfaces/legacy/File.cpp)
   delegano a CFile/CDirectory/CSpecialProtocol e DelayedCallGuard: prova
   successiva di traduzione special://, percorso profilo privato, file
   apri/leggi/scrivi/lista, errori e distruzione reale. Nessuna ridirezione
   indiscriminata di percorsi esterni.
5. [ModuleXbmcplugin.cpp](https://github.com/xbmc/xbmc/blob/a3a448d26b8d560a65655dab2cd122994dc4e146/xbmc/interfaces/legacy/ModuleXbmcplugin.cpp)
   usa `CFileItem`, ListItem, CPluginDirectory per `addDirectoryItem(s)`,
   `endOfDirectory`, `setResolvedUrl`; serve il vero manager di directory,
   callback e handle. L'add-on sintetico `sample-addon/` è solo un contratto
   di futura prova locale: XML manifest API 3.0.1, scrittura/lettura/cleanup
   marker in profilo, una voce e eventuale riproduzione file sintetico fornito
   dalla harness. Compilato sintatticamente su host, **non eseguito** senza
   Kodi. Nessuna URL esterna, nessun add-on di terzi.
6. Host stdlib: JSON, ElementTree/Expat, ZIP/zlib, struct, file e threading
   effettivi con CPython 3.11.7. SQLite nel mio host build non è disponibile
   (`_sqlite3` mancante); il gate registra l'assenza oppure esegue un DB
   in-memory se realmente compilato. Per Wii U: SQLite pin Kodi 3390400
   (3.39.4), compressione e altri moduli statici da compilare e testare;
   nessuno di questi è dichiarato funzionante sul target dal core gate.

Il launcher locale UI/video prosegue indipendente: se in futuro richiesto,
inizializzazione add-on lazy dopo AppSettings (o prima dell'avvio della
schermata soltanto se verificata), shutdown prima della teardown settings.
Nessun requisito di attendere l'interprete per riproduzione locale.
