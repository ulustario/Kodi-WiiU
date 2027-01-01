# Qualificazione provider Cemu: troncamento VFS e conservazione CR

Test sperimentale, non una release e non una prova su hardware Wii U.
Una sola build del Cemu upstream fissato a6fb0a48; le correzioni
precedenti trap, clear, readback e SD restano identiche alla build
53145239211. Due correzioni aggiuntive, entrambe con prove host sorgente
e licenza MPL-2.0:

- `../cemu-fsa-truncate-source/`: troncamento su descrittore Linux
  realmente aperto, EOF, cursore e propagazione FSC/FSA. Il gate VFS
  immutato aveva raggiunto lo stub Cemu nel percorso di troncamento.
- `../cemu-cr-livein-source/`: liveness CR conservativa quando il
  successore è incerto. Il riproduttore immutato ha già passato
  l'interprete, mentre il JIT ha evidenziato divergenza; questa
  modifica deve ancora essere collaudata nel provider ricompilato.

La build verifica i 14 percorsi modificati esatti, riproduce le prove
host, conserva il manifesto e verifica i diff prodotti rispetto ai
sorgenti originali e ai risultati fissati. La cache è distinta e viene
salvata solo se tutte le 17 attività hanno successo: build, controlli
trap (due modalità), Screen, applicazione (due), rimontaggio SD (due),
playback SD (due), VFS (due), riproduttore CR originale (due), CPython
originale con TSS (due), cache finale. Gli artefatti PPC sono immutati,
non ricompilati né alterati; gli oracoli storici rimangono esatti.

Provider e manifesto provengono dalla stessa esecuzione. Nessuna
abilitazione di rete, credenziali, firmware o media esterni; non è il
port completo di Kodi né una garanzia delle prestazioni.
