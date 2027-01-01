# Diagnostica H.264 OS API 1280×720p30 separata
Non modifica il decoder FFCodec 96×48 già verificato, l'app o il renderer.
Prima prova della geometria 720p e del level31 tramite API WUT reali.
La fixture è originale silenziosa CC0: 8 AU all-IDR Constrained Baseline,
SPS VUI num_units_in_tick=1/time_scale=60/fixed_frame_rate=1, no crop,
frame progressivi, 26.880 byte SHA256
e7a06f3e1c053f4fcb806041ee0567f7767d61856dbedd683398f552511a8311.
Generatore originale `generate_fixture.py` (FFmpeg7.1.6/libx264 locale).
Il bitstream congelato base64 evita dipendenza dall'encoder; host FFmpeg
indipendente deve decodificare gli 8 frame e confrontare CRC Y/U/V e
SHA256 YUV e9a11494e11356d5e4c90d6d53eb58e9d1972fc98510aca83b96f5dbff391ee0.
L'elementary stream non ha PTS container: prova usa token 90 kHz a 30 fps.
 
WUT 1.9.2 `include/h264/decode.h`, `stream.h` hash verificati nella build.
Cemu a6fb0a48 [H264Dec.cpp](https://github.com/cemu-project/Cemu/blob/a6fb0a48eb437a8a41c13b782ac8ae0433bf8f98/src/Cafe/OS/libs/h264_avc/H264Dec.cpp)
blob82db039b e [H264DecBackendAVC.cpp](https://github.com/cemu-project/Cemu/blob/a6fb0a48eb437a8a41c13b782ac8ae0433bf8f98/src/Cafe/OS/libs/h264_avc/H264DecBackendAVC.cpp)
blob228f65a5: HLE usa ih264d host, pitch arrotondato a256, UV dopo
pitch×height, due modalità di output, work level31 18.433.095B;
CheckMemSegmentation è sempre successo nel provider emulato, quindi
non verifica segmentazione fisica. Niente Flush/CheckSkipableFrame
non esportati. Questi riferimenti non danno prestazioni del silicio.
 
Riferimenti tecnici senza importare codice:
- [CaféMP](https://github.com/whateveritwas/cafemp/blob/8ccb08a2b15801a6ffc04d5d8b176d9273df5823/src/player/media_player.cpp)
  blob106b04b9 seleziona h264_wiiu esplicito, usa NV12/YUV420P, pitch dei piani.
- [FFmpeg-wiiu storico](https://github.com/GaryOderNichts/FFmpeg-wiiu/blob/24997bdb3e5a3bc666f05e1497b0c102390f9ae0/libavcodec/h264_wiiu.c)
  blobbd41335a usa frame allineato1024, stride256, NV12; API FFmpeg legacy.
- [Moonlight](https://github.com/GaryOderNichts/moonlight-wiiu/blob/760e776193f942b7d407028a8389a4f30a9331f2/src/wiiu/decode.c)
  blobc64a8bb4 GPLv3 reference only: check memoria reale, superfici e callback.
- [Chiaki-ng Wii U](https://github.com/MysticFlipFlop/chiaki-ng-wii-u/blob/2f8ef5cd5bada379aaa4ca551413f7c2c7f56c90/wiiu/src/video.cpp)
  blob378d35d1 AGPL/OpenSSL reference only: backing NV12 condiviso e proprietari.
Nessun sorgente incompatibile incorporato.
 
Nuova sonda user memory con work max32MiB, allineamento1024, otto superfici
esclusive NV12 con guardie prima/dopo, input AU limitato4096, flush/invalidate,
callback verificato con mutex e token/ordine/dimensioni/pitch/CRC.
Immediate e buffered in due sessioni realmente chiuse, guardie work memoria;
Close fallito non libera memoria potenzialmente posseduta. La build salva
RPX/WUHB nativi separati, non una release Kodi completa. Il guest Cemu deve
verificare 16 frame e due drain con oracolo specifico provider.
Nessun benchmark, B frame, crop, cambio risoluzione, input arbitrario, rendering
o hardware ASIC verificato. Il WUHB costituisce solo candidato per eventuale
collaudo reale del sottosistema; il risultato Cemu non lo sostituisce.
