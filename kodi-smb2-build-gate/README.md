# Kodi Wii U — preparazione VFS SMB2/3 (build-only)

**Stato:** prima libreria statica e contratto API, non un VFS utilizzabile.
Non si inizializza alcun contesto SMB, non si aprono connessioni e non si
gestiscono credenziali. Il launcher Kodi locale rimane invariato.

## Sorgenti e compatibilità esatti

| Componente | Riferimento |
|---|---|
| Kodi attuale | [21.3/Omega a3a448d](https://github.com/xbmc/xbmc/tree/a3a448d26b8d560a65655dab2cd122994dc4e146) |
| VFS originale | [xbmc/vfs.smb2 Omega cb5f09c2](https://github.com/xbmc/vfs.smb2/tree/cb5f09c2f34c22bbf65339d5fe23cba3e5e194b9), add-on 21.0.0, GPL-2.0-or-later |
| Vecchia dipendenza Windows UWP | [afedchin/libsmb2 v2.0.0b 9310c725](https://github.com/afedchin/libsmb2/tree/9310c725dd063683aab20ca89b4ec2dbb388d4fe), esattamente dichiarata in `depends/windows/smb2/smb2.txt` |
| Libreria per Wii U da compilare | [sahlberg/libsmb2 7.0.0 62a861a0](https://github.com/sahlberg/libsmb2/tree/62a861a043fadb69ee375464efb17e94099f8f76), client LGPL-2.1-or-later |
| Toolchain | devkitPPC r51/WUT 1.9.2, stesso container fissato dei gate Kodi |

La libreria upstream ha un target Wii U già nel `Makefile.platform`,
tramite `WiiU.cmake`; CMake riconosce CafeOS, libreria statica e adattamenti
`NEED_READV`, `NEED_WRITEV`, `NEED_GETLOGIN_R`. Il gate usa la stessa
toolchain in una directory privata e **non installa** nulla nel portlibs
globale. Il client è SMB2/SMB3, non SMB1; gli enum pubblici dichiarano
2.0.2, 2.1, 3.0, 3.0.2, 3.1.1. La presenza di enum e simboli non prova
negoziazione, autenticazione, signing/encryption o funzionamento su console.

Il VFS Omega è realmente un add-on UWP e non è direttamente portabile:
`SMBSession.cpp` usa `WSAPOLLFD`, `WSAPoll` e `WSAGetLastError`,
tipo `__stat64` e `_ino_t`. La sua `smb2_share_enum_async(ctx,cb,data)`
usa tre argomenti e risposte srvsvc legacy; la 7.0.0 ne richiede quattro
(incluso `enum smb2_share_info_level`) e `smb2_share_enum_reply`.
La DCE/RPC avanzata è un progetto BSD separato, non attivo su CafeOS.
La build non modifica gli originali, non finge di compilare il VFS UWP e
non aggiunge discovery NetBIOS (il vecchio codice liBDSM porta inoltre
propri avvisi LGPL).

## Confini del gate

- Fixture host upstream `tests/utf8-unit.c` (18 verifiche, incluse stringhe
  malformate) e `tests/timestamps-unit.c` (25 verifiche FILETIME); nessun
  `make check` o test di rete. Il contratto C verifica firme API e
  dimensioni file/seek a 64 bit, senza chiamarle.
- Modello numerico offline del bug originale `SMBSession.cpp:648`:
  `int ret = smb2_lseek(...)` restringe un ritorno int64 a int.
  Offset valido 4.294.967.274 (0xFFFFFFEA, 4 GiB−22) diventa −22
  (`-EINVAL`) e viene rifiutato. Un offset 4.294.967.328 non è
  rappresentabile nel valore di ritorno int. Il modello non esegue il VFS;
  una futura implementazione deve mantenere risultato/posizione a 64 bit
  e validare le somme SEEK_CUR/END prima di chiamare la libreria.
  Verifica host indipendente del corpo originale `libsmb2.c:2377`:
  SEEK_END(−51, EOF50) rifiuta ma cambia la posizione precedente10 in50;
  SEEK_CUR(INT64_MAX,+1) produce overflow segnalato da UBSan. Un modello
  separato di somma con guardia confrontato con riferimento `__int128`
  ha verificato 100.225 vettori (50.211 rifiuti, nessuna scrittura
  sul rifiuto). Sono evidenze host di analisi del sorgente, non parte
  del gate nativo né una modifica della libreria o del VFS.
- Native: compilazione del vero archivio `libsmb2.a` e oggetto
  `api-contract.o`, verifica tutti i membri ELF32 BE PowerPC e simboli
  delle API di lettura/stat/seek/list/close. Nessun launcher, RPX o WUHB.
- WUT 1.9.2 `libraries/wutsocket/fcntl.c` converte O_NONBLOCK in
  SO_NONBLOCK; `poll.c` mappa su select soltanto IN/OUT/PRI, non
  ERR/HUP/NVAL. Le semantiche di timeout, rifiuto, EOF e IPv4/IPv6 sono
  ancora da verificare in un futuro ambiente autorizzato; non in questo gate.
- La 7.0.0 sceglie fonti random forti solo per host identificati;
  CafeOS rimane sul fallback random() (time/PID/indirizzo contesto).
  Nessuna fonte crittografica console è verificata; **non usare la libreria
  risultante per connessioni reali** e non interpretare una compilazione
  come prova di sicurezza. Nessuna modifica di sicurezza viene introdotta.

Futuro confine di integrazione: adattatore VFS per normali file media,
inizialmente solo lettura (lista esplicita, stat, open/read/seek/close,
proprietà e cancellazione sicure); confronto delle firme moderne con la
VFS API di Kodi. Non ancora esposto via menu o add-on.

## Riproduzione

```bash
bash kodi-smb2-build-gate/host.sh <libsmb2> <vfs.smb2> artifacts/smb2-host
bash kodi-smb2-build-gate/build.sh <libsmb2> <vfs.smb2> build/smb2-wiiu artifacts/smb2-native
```

Entrambi verificano HEAD e hash dei sorgenti. I test host puri sono passati
localmente (43 conversioni + modello seek). Build nativa da verificare.
