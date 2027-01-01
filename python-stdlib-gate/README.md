# CPython 3.11.7: sottoinsieme stdlib offline congelato

Checkpoint di sorgente/host separato dal core CPython già verificato in
Cemu interprete. Non modifica il suo eseguibile, il suo generatore o il
provider TSS qualificato. Non è un'implementazione delle API Kodi.

`build_host.sh <PYTHON3-VERSION> <build> <artefatti>` riutilizza il build host
originale, che verifica l'archivio CPython esatto. Il nuovo generatore congela
24 moduli originali (encodings, dipendenze pure di JSON e threading) e una
fixture sintetica, conservando hash sorgente e marshal. Il programma collega
la vera libpython statica e configura `sys.path` isolato senza site o estensioni
dinamiche. Prova la decodifica JSON Python pura, non il modulo C `_json`:
74 byte UTF-8 deterministici, due errori di sintassi rifiutati, un vero thread
CPython distinto (controllo `_thread` built-in), risultato JSON identico,
event, join, e finalizzazione originale con ritorno zero. Nessun uso di rete,
TLS, credenziali, sorgente casuale, materiale multimediale o API Kodi simulate.
Il seme hash fisso riguarda esclusivamente questo test isolato.

Host verificato con CPython 3.11.7 esatto. La parte Wii U resta da compilare
ed eseguire; include il vero provider TSS già qualificato, senza duplicarlo.
`threading.Thread.join` attende la fine del thread-state Python, non garantisce
il completamento del callback nativo. Perciò il gate osserva, con attesa
limitata di massimo un secondo, la pulizia reale del record worker **prima**
di `Py_FinalizeEx`, e dopo finalizzazione esige due cleanup effettivi,
zero key/record e shutdown. Nessun record o chiave worker viene cancellato
forzatamente dal test. Non si dichiara ancora supporto nativo threading,
XML/pyexpat, struct, zip/zlib, SQLite, Kodi add-on, SMB o accesso rete.

Il workflow dedicato `wiiu-python-stdlib-gate.yml` riutilizza lo script
originale, senza modificarlo, per ricostruire la stessa libreria statica
PPC32 big-endian. Collega un nuovo RPX, con il provider TSS originale e le
funzioni reali `pthread_create/detach`, `sem_init/wait/post`, `_thread`. I
manifest dei moduli e il C header generato sono fissati agli hash verificati
in due processi host indipendenti. Il precedente RPX core non è rimpiazzato;
non viene caricato di nuovo come artefatto. Il nuovo link rifiuta `_json`,
`_ssl`, `_socket` e gli altri moduli esclusi. La prova emulatore separata
potrà avvenire solo dopo il link e non è dichiarata da questa pipeline.
