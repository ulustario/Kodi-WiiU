# Differenziale diagnostico FFmpegExtraData padding

Mantiene il gate originale intatto. Due binari distinti con lo stesso allocator FFmpeg6.0.1: corpo originale con SHA fissato e copia diagnostica corretta inserendo un solo memset di AV_INPUT_BUFFER_PADDING_SIZE dopo la copia sul ramo che riusa un buffer. La capacità originale è almeno size precedente + padding; nuova size <= precedente, quindi la scrittura resta nella stessa allocazione. Nessuna modifica di produzione.

Matrice completa 96x96 di coppie (9216), di cui 4560 shrink: verifica indipendente payload, decisione di riuso e padding. L'originale deve mostrare 4560 padding non azzerati dopo shrink, la variante corretta zero. Sequenza 95 shrink consecutivi e crescita successiva verifica ripetibilità. Nessuna garanzia di sicurezza completa, nessuna modifica a altri percorsi o sorgenti.

Dopo la verifica host, stessi due binari distinti su Wii U C++17/WUT usando lo stesso prefisso FFmpeg-filter già verificato e la sola libavutil. Due RPX immutabili, nessuna sostituzione del gate originale. La prova d'esecuzione Cemu è separata.
