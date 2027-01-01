# Kodi CFile: profilo locale diagnostico di lettura
Sorgente upstream Kodi `a3a448d26b8d560a65655dab2cd122994dc4e146`. Riusa il
profilo originale CFileFactory/CPosixFile del gate locale, non uno stub.
Il vero `CFile::Open(CURL, flags)` crea il file tramite factory originale,
apre l'implementazione IFile, la mantiene e usa il vero percorso Read,
Seek, Stat, Close, LoadFile e le relative classi. Le funzioni originali sono
estratte con verifica dei blob upstream e degli hash dei file prodotti.
`BitstreamStats`, clock POSIX, eccezioni e stream buffer sono codice
originale collegato per la closure, senza simboli fittizi.

**Profilo esplicito, non un port generale:** soltanto CURL strutturato
via SetFileName e fixture locali del gate precedente, senza credenziali,
URL remoti, parse di stringhe, cache, buffering, redirect, URI substitution
o servizi applicativi. Open rifiuta flag fuori da READ_TRUNCATED,
READ_NO_CACHE, READ_NO_BUFFER; imposta questi due ultimi e rifiuta file di
dimensione oltre 1 MiB. La logica di lettura originale opera su IFile
concreto CPosixFile. LoadFile conserva l'algoritmo originale con limite
diagnostico di allocazione 2 MiB. Gli open falliti rilasciano l'oggetto
per consentire un nuovo tentativo. OpenForWrite, metodi statici di file
remoti e altri servizi non sono implementati; truncate resta
esplicitamente non supportato del profilo precedente. Non è un'alternativa
alla vera inizializzazione delle dipendenze Kodi per una futura VFS.
La limitazione dei percorsi resta solo una convenzione per fixture di test
possedute, non una sandbox generale su filesystem non fidato.

Prova host indipendente: file locale sintetico di 137 byte, letture
parziali, EOF e null/zero, seek relativo/EOF e rifiuto a 64 bit, verifica
del byte reale dopo quattro errori, Read Truncated, LoadFile completo e
vuoto, retry dopo file mancante, rifiuto file troppo grande e flag/schemi
non supportati. Usa veri file temporanei esclusivi, distrugge CLog e
verifica cleanup. Il precedente gate nativo di factory/Posix ha passato
entrambi i backend di Cemu, questa prova host CFile non è prova nativa
né del runtime completo di Kodi.
