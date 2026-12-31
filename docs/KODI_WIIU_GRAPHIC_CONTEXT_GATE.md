# GraphicContext originale: gate autonomo di clipping GUI

Questo gate non è l'intero `CGraphicContext` (windowing, camera e Services sono ancora dipendenze aperte). Non implementa o simula `CServiceBroker`, renderer virtuale, log, Settings o Application.

Kodi 21.3 GPL-2.0-or-later, commit `a3a448d26b8d560a65655dab2cd122994dc4e146`:
- [GraphicContext.cpp](https://github.com/xbmc/xbmc/blob/a3a448d26b8d560a65655dab2cd122994dc4e146/xbmc/windowing/GraphicContext.cpp) righe 32–164 (costruttore/distruttore, origine, clipping, due UV e stack delle trasformazioni), 758–781 (scale/inverse), 881–924 (angolo, matrice/scale, colore e dimensione). Corpi copiati byte per byte dal blob `e3300e925c5390e317bca9151c30551a3530379b`. Il resto del TU non è compilato dal gate e resta da integrare.
- [Resolution.cpp](https://github.com/xbmc/xbmc/blob/a3a448d26b8d560a65655dab2cd122994dc4e146/xbmc/windowing/Resolution.cpp) righe 33–69 per i valori reali del membro Resolution. Nessuna risoluzione inventata: default originale 720×576 del contesto.
- Header GraphicContext originale (stessa classe e membri; omit solo i due include indicati come richiesti dai client); Geometry, TransformMatrix, RenderSystemTypes, Resolution, CriticalSection e CountingLockable originali. I blob originali e SHA256 originali/staged sono verificati e pubblicati negli artifact. Le licenze Kodi restano associate al build.
- La sola guardia nel TU POSIX RecursiveMutex replica quella già confermata nel gate VideoBuffer: `#if !defined(TARGET_ANDROID) && !defined(__WIIU__)` attorno al protocollo PTHREAD_PRIO_INHERIT non esposto dal newlib Wii U. Nessuna finta priorità; pthread ricorsivo, lock/try/unlock e join veri.

## Oracle

14 prove indipendenti: clipping default, no-op senza regione, origine composta, intersezione annidata, due UV riscalati, rifiuto regione vuota senza push, coordinate trasformate, restore regione/origine, scala,inversa, mutex ricorsivo e contesa da secondo thread reale con join. Un'altra prova verifica geometria e UV ottenuti da `ClipRect` per il draw. Host GCC17 con originale POSIX `-fsanitize=undefined -fno-sanitize-recover=all -Wall -Wextra -Werror -pthread`: 14/14 e geometria PASS.

In GPU, shader originale modo5 e texture BGRA originale del gate: la geometria e gli UV provengono dal risultato originale `ClipRect`, con scissor disabilitato. Quattro pixel indipendenti: (12,16) texel sinistro (31,13,7,255), (20,16) texel destro (96,160,224,192), (8,16) e (26,16) background (26,51,77,102), tolleranza 3. Marker `KODI_CLIP_ORIGINAL_PASS checks=14 failure=0`, quattro `KODI_CLIP_PIXEL ... PASS`, `KODI_CLIP_GPU_PASS samples=4`. Non sostituiscono le 12 prove MatrixGL, 14 varianti, 45 pixel, RGBA16, 120 present e reale uscita guest precedenti. Il quad e FBO precedenti sono ripristinati prima del draw RGBA16 e present.

Controllo cross e runtime ancora da eseguire. Il confronto Cemu precedente sul medesimo RPX provava guasto del ricompilatore CPU, non del compilatore shader: per collaudo del nuovo RPX usare la modalità CLI `--force-interpreter` con marker effettivo `Recompiler disabled. Command line --force-interpreter was passed`, oracle originale e i nuovi marker clip. Non è un workaround da applicare alla produzione; hardware reale non verificato.
