# WUT v1.9.2: correzione ristretta della stima `st_blocks`

Sorgente upstream devkitPro/wut `0e216c360a305f2fa9ff7eca948132204bfc13ae`,
licenza originale preservata. La prova reale del gate VFS boundary non
modificato su entrambi i backend di Cemu ha mostrato `st_size=0` ma
`st_blocks=511` su stat/fstat del file vuoto, 1 per fixture 10061 byte e 64
per file 8 byte. Seek negativi e oltre UINT32_MAX hanno correttamente
rifiutato il movimento, con posizione immutata; scrittura piccola, cleanup
ed unmount riusciti. Non è un errore del test o del decoder.

La causa WUT `libraries/wutdevoptab/devoptab_fsa_utils.cpp` è esatta:
divide per `st_size`, anche quando zero. La correzione conserva tutti gli
altri byte e usa `size / 512 + (size % 512 != 0)`: stima arrotondata della
lunghezza logica in unità da 512 byte, **non** conteggio fisico allocato.
`FSStat.allocSize` esiste ma la validità/unità non sono documentate nella
versione fissata; il provider Cemu azzera tale campo e imposta solo size,
flag e permessi. Non inventiamo una misura dell'allocazione reale, né
modifichiamo Cemu, seek o truncate. Restano da verificare i metadati fisici.

`prepare_source.py` verifica sette file originali e produce un diff di una
sola assegnazione (licenza inclusa). `host_proof.py` compila le assegnazioni
esatte su `struct stat` host con UBSan: l'originale riproduce 1/64 e divide
per zero; la correzione prova otto casi, incluso zero e UINT32_MAX, con
risultati 0,1,1,1,1,2,20,8388608. Non usa servizi FSA simulati.

La pipeline nativa verifica il pacchetto WUT v1.9.2-1, header ABI identici,
layout FSStat, `st_size`64 e range `st_blocks`. Collega direttamente l'intera
vera unità WUT con la singola correzione alla stessa prova boundary
originale, senza riscrivere l'archivio WUT condiviso. Il map deve provare
l'oggetto corretto selezionato e l'oggetto originale dell'archivio non
selezionato, con simboli forti e univoci. Il nuovo RPX è separato; la prova
nativa di runtime resta necessaria e non è dichiarata da questa pipeline.
