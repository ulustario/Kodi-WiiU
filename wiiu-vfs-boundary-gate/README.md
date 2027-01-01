# Diagnostica separata dei limiti VFS WUT

Il gate mount/read/write/truncate precedente rimane invariato. La prova
nativa ha raggiunto `ftruncate` su Cemu ma il provider host Linux ha generato
SIGTRAP in `FileStream::SetEndOfFile`; non si considera quindi verificata
l'operazione truncate. Questa diagnostica indipendente non la sostituisce.

Il sorgente WUT v1.9.2 `devoptab_fsa_utils.cpp:199` traduce `st_blocks`
con denominatore `st_size`, possibile divisione per zero. La sonda legge
stat/fstat di un file di fixture non vuoto, stat della propria directory,
fstat della directory soltanto se open la supporta, e stat/fstat di un file
vuoto di proprietà esclusiva del test. Registra prima/dopo e valori reali,
senza correggere o simulare l'implementazione. Per un file vuoto esige zero
blocchi; non deduce il numero di blocchi allocati degli altri file dal solo
size. Il test non scrive nella fixture.

`devoptab_fsa_seek.cpp` usa offset FSA massimo UINT32_MAX e `-pos` può
overflow su INT64_MIN. La sonda effettua soltanto seek in sola lettura,
ancorando il cursore a 123 prima di ciascuno, verifica rifiuto e posizione
immutata per INT64_MIN con SEEK_SET/CUR/END e oltre UINT32_MAX su WUT. Sul
filesystem host POSIX un seek oltre 4 GiB può riuscire: in quel caso prova EOF
senza scrivere o allocare file di grandi dimensioni. Non chiama ftruncate
con offset grandi, né in alcun caso in questa sonda.

Crea in esclusiva `wiiu-vfs-boundary.dir`, scrive solo 8 byte sintetici,
fsync/readback, rename, reopen, EOF, rifiuto scrittura sul proprio fd readonly,
unlink e rmdir. Non sovrascrive né rimuove directory preesistenti. I marker
`BEFORE` permettono di individuare il punto esatto anche se il provider
fallisce. Il gate è previsto inizialmente su SD sintetica emulata temporanea;
nessuna prova su SD o dati dell'utente senza preparazione esplicita.

Host reale verificato, inclusi i limiti e scrittura/cleanup di 8 byte.
Non ancora compilato/eseguito nativamente; nessun claim `CFile`, SMB o
supporto >4 GiB, né patch preventiva di WUT.

Il workflow di compilazione separato usa lo stesso devkitPro fissato e
verifica ELF32 PPC big-endian, simboli filesystem/WUT forti realmente
collegati e hash RPX/fixture. Non prova ancora l'esecuzione: un successivo
workflow dovrà fissare l'artefatto esatto e osservare i marker reali.
