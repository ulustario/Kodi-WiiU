# Gate PCM AX finito (diagnostica Wii U)
Pipeline nativa stereo signed PCM16 a 48 kHz, senza resampling e senza musica.
La fixture originale è silenzio con due soli impulsi numerici isolati:
L frame4800 +1234, R frame12000 -2345; FNV1a **BE** left3aa3a69b,
rightc9fd11aa. La memoria sorgente viene distrutta dopo la copia.
Nessun asset esterno, nessun codec/passthrough o addon.

## Sorgenti e proprietà
- WUT v1.9.2 [voice.h](https://github.com/devkitPro/wut/blob/0e216c360a305f2fa9ff7eca948132204bfc13ae/include/sndcore2/voice.h)
e [core.h](https://github.com/devkitPro/wut/blob/0e216c360a305f2fa9ff7eca948132204bfc13ae/include/sndcore2/core.h).
- [Cemu2.6 ax_voice](https://github.com/cemu-project/Cemu/blob/a6fb0a48eb437a8a41c13b782ac8ae0433bf8f98/src/Cafe/OS/libs/snd_core/ax_voice.cpp)
e [ax_mix](https://github.com/cemu-project/Cemu/blob/a6fb0a48eb437a8a41c13b782ac8ae0433bf8f98/src/Cafe/OS/libs/snd_core/ax_mix.cpp)
confermano offset LPCM16 in campioni e termine inclusivo: quando il mixer
non-loop raggiunge endOffset, mantiene indice e passa a STOPPED. AX_SRC_NONE
legge int16 BE senza interpolazione. Nessuna modifica dell'emulatore.
- Il gate0 verificato forniva solo callback AX 48000/144; non dimostrava
voci o dati PCM. Qui due voci analoghe a due canali mono, mix master
0x8000 per TV/DRC esplicito, non 5.1. Dati propri planari allineati64,
DCFlushRange, nessuna scrittura mentre leggibili dal mixer.
Affinità del thread corrente temporaneamente CPU1 e ripristino a close.
AX proprietario esclusivo: se già inizializzato rifiuta, senza cambiare
un mixer altrui. Niente callback voice rubata perché mixer esclusivo e
nessun altro client. Callback frame solo contatore atomico; mai clock finto.
Stop/deregister (stabilità callback)/free voci/AXQuit prima di free PCM;
se AX resta attivo, conserva memoria e segnala errore. Foreground loss
causa abort, non dichiarato resume o drain. Tempo OS usato solo per timeout.

## Uso futuro dal launcher
link source/ax_pcm.cpp e include source/ax_pcm.hpp, stesso main thread:
audio_start(interleaved,frames,48000,2), audio_poll(), audio_abort(),
audio_close(). Ogni snapshot espone stato, offset delle due voci,
consumed=min(offset), delay_frames, clock_us e diagnostica callback.
Clock 0 finché nessun offset avanza; drain solo entrambi STOPPED a
frames-1 dopo stato attivo e avanzamento. Il conteggio completo a drain
è un fatto dell'offset finale e della transizione, non del tempo trascorso.
Due quanta AX massimi di differenza tra letture stereo asincrone; offset
non monotoni, fuori range o stop anticipato rifiutati. Nessun fallback
a orologio OS, nessuna compensazione latenza DAC.
Il video sintetico 8x25fps è 320ms; 15360 campioni/canale a 48k
per un eventuale gate A/V distinto, non dichiarato in questo test.
Prima integrare il solo video muto già previsto, poi misurare drift
su actual PTS a ogni presentazione. Un player a durata arbitraria
richiederà un ring sicuro e un vero IAESink, FFmpeg decode audio e
resampler solo quando sample rate non nativo. Nessuna musica.

## Prove
```sh
g++ -std=c++17 -Wall -Wextra -Werror -fsanitize=undefined kodi-ax-pcm-gate/tests/pcm_clock.cpp -o /tmp/pcm-clock
/tmp/pcm-clock
python3 kodi-ax-pcm-gate/verify_guest.py --selftest
bash kodi-ax-pcm-gate/build.sh build/ax artifacts/ax
```
Host puro UBSan passato, conserva campioni e prova clock320000us,
negative rate/shape/offset/skew/early stop. Sintassi effettivi header
WUT/WHB da commit sopra verificata su x64 con sole asserzioni ABI
disattivate nella copia temporanea; non è cross-compilazione.
Workflow standard nativo in container pin esistente, niente cache nuova.
Richiede ancora RPX PPC32BE/actual imports e prova guest Cemu reale
con log OSConsole/exit0; verificare log con verify_guest.py. Non è prova
audio fisica, fedeltà mixer, latenze/performance, sincronismo A/V,
FFmpeg audio o Kodi AE.
