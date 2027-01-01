# Gate nativo FFmpeg6 AAC/PCM 48 kHz
Estensione separata del checkpoint host `kodi-ffaudio-host`; stesso
`finite_audio.cpp/.hpp` byte per byte, no riscrittura del decoder o patch
FFmpeg, usa API avformat/avcodec reali e custom AVIO locale. Nessun
collegamento al primo launcher video muto, nessuna musica/asset esterno.
Prerequisiti: devkitPro toolchain WiiU.cmake container già pin per digest,
FFmpeg6.0.1 tar SHA512 già verificato per gli altri gate, Python3/g++ host.
Target prefix dedicato, scalar C PPC32 BE, no asm, network, protocol,
swresample o codec/video aggiuntivi. Cache solo librerie/header/metadata
installati e verificati dopo build nativa (massimo64MiB), **non** fixture,
sorgente, toolchain intera o build temporanea. Validazione identity,
manifest completo e ogni membro archivio ELF32 BE PPC; distinta dalla
verifica di esecuzione guest.

`generate_native_fixture.py` ricostruisce sei container sintetici con
hash esatti a partire da PCM numerico (15360 stereo frame, silenzio con
due impulsi isolati a −28/−23 dBFS), piccoli header e AAC già generato
dalla stessa fixture FFmpeg CLI7.1.6; nessuna musica. Il riferimento
host AAC è sparse603 campioni nonzero, ricostruito e SHA verificato
sull'intera sequenza 30720 campioni. PCM LE/BE generati dalla formula,
non memorizzati come file pesanti. Null, lunghezza invalida, 44100,
mono, PTS start40ms e file troncato sono negativi.

L'RPX effettivo controlla **ogni** campione dopo ritorno dal vero decoder
(AVFrame/packet/context/AVIO rilasciati e input distrutto); PCM bit-esatto,
AAC massimo1 LSB predefinito per possibile differenza float PPC,
posizione impulsi e picchi stretti. 48k stereo native L/R e sample PTS
consecutivi da0 a15360, AAC16 packet→15 blocchi (priming eliminato
dall'API FFmpeg), PCM15; EOS e ownership. Qualunque formato/rate
diverso o errori non sono accettati. Non chiama il sink AX qui:
quello ha il proprio gate runtime verificato.

Comandi:
`bash kodi-ffaudio-gate/build.sh build/ffaudio-work build/ffaudio-prefix artifacts/ffaudio`.
La build compila esattamente lo stesso source in host mode con FFmpeg6
pinned ricompilato, poi in RPX con librerie native e WUT. Prova
host reale locale del source identico, flag del workflow, tutte le
sequenze passate da oracle: AAC zero differenze su 30720 campioni,
PCM LE/BE zero; sei negativi, stesso riferimento SHA. Sintassi
WUT/WHB effettivi header (host asserzioni ABI temporaneamente disattivate)
passata: non è target execution, native linker/arch prove restano CI.

Dopo il native PASS, pin immutabile RPX/artifact SHA/source/manifest
alla prova Cemu JIT e interprete con `verify_guest.py --native`,
richiedendo sei marker OSConsole e guest exit0/nessun trap. Niente
falso PASS da timeout/provider o decoder non presente.
**Non** è riproduzione fisica, accelerazione, sincronismo A/V,
codec generici, file audio reali o integrazione completa Kodi AE.
L'integrazione successiva deve demux una sola volta su AVFormatContext
per A/V, inviare PCM48k owning al sink AX, e usare offset reali.
