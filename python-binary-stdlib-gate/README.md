# CPython 3.11.7: moduli binari statici originali `_struct` e `_json`

Gate separato. Non modifica il core o il gate JSON puro/threading già
verificato in emulazione. Il configuratore CPython rileva effettivamente
`py_cv_module__struct=yes` e `py_cv_module__json=yes`; la nuova libreria
statica aggiunge esclusivamente i due sorgenti originali `_struct.c` e
`_json.c` in `Modules/Setup.local` della directory di build isolata. La
regola first-rule-wins di `Modules/makesetup` li registra come built-in,
senza librerie inventate e senza modificare i sorgenti CPython. Le esclusioni
socket/TLS/hashlib/ctypes/processi restano immutate.

La prova host usa la vera libpython statica e bytecode congelato dal
compilatore host esatto (l'hash di build non è fornito al guest). Il primo
link con l'archivio core precedente deve fallire realmente per `_struct`
mancante; il secondo collega i due simboli forti e prova `struct` big/little
endian, pack_into/unpack_from con offset, tre errori binari, dimensione del
puntatore/endianness confrontati a C, poi il vero acceleratore `_json` con
scanstring, scanner ed encoder originali, JSON UTF-8 74 byte e due errori.
Il percorso Python è isolato, nessuna estensione dinamica o modulo Kodi finto.
`Py_FinalizeEx` e TSS nativo sono verificati dal programma. Il seme fisso è
solo per la fixture offline, non per produzione o sicurezza.

Host positivo e negativo verificati con CPython 3.11.7 originale; il workflow
nativo ricostruisce la stessa libreria core in scratch, aggiunge due oggetti
PPC32 big-endian (attesi 147), verifica registrazione e link reale e produce
un nuovo RPX. L'esecuzione nativa resta da verificare separatamente. Nessuna
compatibilità add-on Kodi, TLS/rete, entropia sicura, XML/pyexpat, zlib, SQLite
oppure hardware fisico è dichiarata da questo gate.
