# Binding Python Kodi originali: checkpoint host

Passo indipendente dal launcher Wii U e dalla verifica nativa CPython.
Il gate genera e compila **due binding originali di Kodi** (`xbmc` e
`xbmcaddon`), senza ricostruire o simulare le API. Non tenta di importarli:
per il link sono ancora necessari i reali servizi core di Kodi.

## Riproduzione

Occorrono Linux host, compilatore C/C++, make, PCRE2 development headers,
Java 21 (o versione compatibile con il medesimo generatore), curl, unzip,
GNU coreutils. Preparare il checkout Kodi esatto
`a3a448d26b8d560a65655dab2cd122994dc4e146` con `xbmc/`,
`tools/codegenerator/` e i pin delle dipendenze; preparare CPython 3.11.7
originale, sorgente e build host (`python-core-gate/build_host.sh`).

```
bash python-binding-gate/build_bindings_host.sh \
  /path/kodi /path/Python-3.11.7 /path/python-host-build \
  /path/work /path/output
```

Il gate verifica gli SHA512 dei sei artefatti originali: SWIG 4.2.0,
Groovy 4.0.26, Commons Lang 3.17.0, Commons Text 1.13.0, fmt 9.1.0 e
spdlog 1.10.0. Poi usa gli input SWIG, `Generator.groovy` e il
`PythonSwig.cpp.template` originali, produce i file C++ e li compila con
l'ABI CPython host. Il report contiene simboli definiti e non risolti,
hash e log. I file generati non sono inclusi nel repository.

## Evidenza locale già ottenuta

- SWIG XML originale: xbmc 16.245 righe, xbmcaddon 2.226 righe.
- C++ originale generato: xbmc 19.082 righe,
  SHA256 `1e7ec1510ac678dd86682765b336bf31d4770b90096b8654a41a4667743242c2`;
  xbmcaddon 2.123 righe,
  SHA256 `ecf7875825bbf340a29b307e98f6ddd5355fffca0eb9aebf3ccfd93061e1a7de`.
- Entrambi gli oggetti ELF host contengono il simbolo autentico
  `PythonBindings::PyInit_Module_xbmc` oppure `...xbmcaddon`.
- `nm -C -u`: xbmc 510 simboli non risolti (354 `XBMCAddon`, 42 `Py`),
  xbmcaddon 141 (34 `XBMCAddon`, 30 `Py`). Sono risultati locali del
  compilatore, non una promessa numerica per ogni piattaforma.

## Chiusura ancora necessaria (sorgente originale)

`interfaces/python/AddonPythonInvoker.cpp` registra `PythonModules` tramite
`PyImport_ExtendInittab` prima dell'inizializzazione. I due oggetti richiedono
l'effettivo runtime SWIG in `interfaces/python/swig.cpp`, LanguageHook,
classi legacy e dipendenze core. `Addon::Addon` richiede un add-on realmente
abilitato dal `CAddonMgr`, ottenuto tramite `CServiceBroker` e
`g_application.m_ServiceManager`; `Addon::~Addon` rimuove la registrazione
updateable. Il manager legge il manifest di sistema, apre il database
SQLite, trova gli add-on e verifica le dipendenze richieste. Anche
`CServiceManager::InitForTesting()` costruisce i reali CNetworkBase,
CDatabaseManager, CBinaryAddonManager e CAddonMgr. Non viene sostituito con
un finto servizio per far passare l'import.

Il generatore originale inizializza una volta i tipi statici del modulo:
la futura prova di integrazione deve seguire il lifecycle di Kodi con un
interprete globale e sub-interpreti seriali, non ripetere a caso il
final/initialize globale. Il primo test reale userà solo metadata locali di
un add-on sintetico e un ID negativo, poi invoker, VFS, impostazioni e
callback reali. Nessun contenuto reale di terzi e nessuna rete o TLS in
questa fase. Questo checkpoint non dimostra l'import di Kodi, l'esecuzione
Wii U, né la compatibilità di alcun add-on esistente.
