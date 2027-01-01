# Cemu Linux: correzione sperimentale del troncamento file

**Solo sorgente e verifica host**, nessuna build del provider Cemu, nessuna
qualificazione guest, nessuna affermazione su console fisica. Sorgente
originale fissato: [Cemu a6fb0a48eb437a8a41c13b782ac8ae0433bf8f98](https://github.com/cemu-project/Cemu/tree/a6fb0a48eb437a8a41c13b782ac8ae0433bf8f98);
licenza originale MPL-2.0 inclusa.

Il gate VFS originale in emulazione ha raggiunto il troncamento dopo
montaggio, lettura, seek oltre 2 GiB e scrittura del file sintetico, quindi
è terminato con un segnale host. Il sorgente Unix di Cemu mostra ancora
un'asserzione nello stub `FileStream::SetEndOfFile`. La patch proposta:

- Sulla piattaforma Linux/libstdc++ usa il filebuf realmente proprietario
  del descrittore aperto con i normali modi del FileStream, senza riaprire
  il percorso o sostituire il file. Sincronizza lo stream e invoca
  `ftruncate` sul descrittore effettivo; errore = false. Altri Unix senza
  tale provider falliscono esplicitamente; il FileStream Windows resta
  invariato.
- Propaga il risultato effettivo dal file host attraverso FSC con il
  mutex originale fino al risultato FSA: non-file, file non scrivibile,
  errore reale e successo distinti. Non aggiorna la cache della dimensione
  dopo un errore, mantiene il cursore. Un cursore oltre la nuova fine
  produce EOF senza sottrazione unsigned errata.
- Nessun cambiamento a montaggio, nomi, ricerca percorsi, autorizzazioni,
  contenuti guest o casistica di apertura. Nessuna estensione oltre il
  limite FSA a 32 bit.

## Controllo host offline

Su Linux con GNU C++20/libstdc++, usando un checkout già disponibile
del commit indicato:

```sh
python3 host/run.py /path/to/cemu
```

Il test controlla gli otto file originali con SHA-256, applica una patch
in una cartella temporanea, verifica SHA-256 dei risultati, compila il
FileStream esatto e tre corpi FSC estratti senza modifiche. I tipi
d'integrazione non sono il runtime Cemu: solo un harness locale, e nessun
risultato emulatore viene simulato. Il test esegue reale I/O su un file
temporaneo proprio, sia GNU O2 sia UBSan. Verifica accorciamento,
estensione con zeri, dimensione zero, posizione e EOF, rifiuto in sola
lettura e propagazione di errore, identità del descrittore nonostante
sostituzione controllata del nome. Non usa supporti utente o rete. Non
produce pacchetti o run CI. La successiva qualificazione deve usare
l'eseguibile VFS originale immutato con entrambe le modalità Cemu, senza
indebolire il test di troncamento o di rimontaggio, e mantenere i gate
precedenti del provider.
