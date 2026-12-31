# CCriticalSection / OSMutex Wii U

Gate limitato al contratto ricorsivo effettivamente richiesto dal manager
XBT. Kodi commit a3a448d26b8d560a65655dab2cd122994dc4e146, blocchi
originali `CountingLockable` e `CRecursiveMutex` POSIX verificati.
Il ramo `__WIIU__` di CriticalSection seleziona un vero provider nativo
WUT [OSMutex](https://github.com/devkitPro/wut/blob/master/include/coreinit/mutex.h):
inizializzazione, lock, try_lock, unlock. Nessuna finta implementazione
pthread né attribuzione di ereditarietà delle priorità.

I 16 controlli verificano ricorsione, exit(leave), restore, rilascio
bilanciato, RAII, due thread realmente concorrenti, negazione di
try_lock a due e una ricorsione, acquisizione bloccante quando l'owner
rilascia, riacquisizione e stato finale. Il test host usa il vero mutex
Kodi POSIX; il RPX usa la piattaforma Wii U.

Non prova condition variable, native_handle pthread, priorità, callback,
equivalenza delle tempistiche o funzionamento su console fisica.
Un successivo gate Cemu deve avviare esattamente il RPX compilato.
