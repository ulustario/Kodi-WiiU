# Diagnostica separata elenco SD e selezione di due slot
Non è un file browser Kodi completo: i due pannelli grafici originali restano
icone diagnostiche, i nomi sono nei marker di prova, non renderizzati. Non
cambia il launcher embedded né il launcher SD originale. Nessun input esterno,
nessuna rete, nessun link o traversal, nessuna scrittura SD.
 
Il launcher Cemu deve montare esclusivamente il set sintetico già verificato
`sample.mp4`, `malformed.mp4`, `tiny.mp4`, `oversize.mp4`. La prova usa API WUT
reali FSAddClient, FSOpenDir, FSReadDir, FSCloseDir, FSDelClient su mount WHB
canonico. Verifica due enumerazioni complete e stabili, ordinamento bytewise,
rifiuto tipo/policy/limite/duplicati, no nomi nascosti o separatori, solo
estensione .mp4 ASCII e 32 byte–16 MiB. Il mapping è intenzionalmente limitato
a due nomi candidati; un contenuto inatteso causa stop diagnostico, non
tentativi di apertura. Dopo unmount la directory deve risultare NOT_FOUND.
 
Il controllo originale Kodi 51 (Play) è slot 0, il controllo 52 (Back)
è slot 1 esclusivamente in questa sonda. Il primo è selezionato con tocco
sintetico attraverso la route originale, il secondo via ACTION_MOVE_RIGHT e
ACTION_SELECT_ITEM reali. VPADRead viene chiamata ma non verifica hardware.
Il nome effettivo selezionato dall'elenco viene passato al decoder reale
`PlayMountedSdFile`: malformed rifiutato senza callback, sample otto frame
H.264 software con CRC/PTS/pixel originali, file chiusi e pool liberato.
Non afferma supporto generico media o CFile. Rimangono da realizzare
navigazione directory, nomi/font, gestione generalizzata formati e prova
fisica. Gli oracoli non sostituiscono le API; i test policy host verificano
solo pure funzioni di filtro e limite.
 
Il riferimento WUT è versione 1.9.2, header filesystem.h
SHA256 c053b5deeedea89df7be217bda1f24ecfb87df02e97531b88c1ac5138bda0617;
`FSDirectoryEntry` 256-byte name e `FS_STATUS_END`. L'interpretazione tipo
usa l'ordine link/directory/file o tipo assente con size>0 come la funzione
`__wut_fsa_translate_stat_mode` in WUT devoptab_fsa_utils.cpp,
oltre al rifiuto prudente encrypted/quota. Nessuna modifica a WUT o Cemu.
