# Gate host e nativo Kodi CXBMCTinyXML::TryParse

Solo il metodo protetto originale TryParse (range sorgente 204–232 e header originale), reso accessibile dal fixture tramite una normale classe derivata, senza riscrivere il parser. Unica adattazione esplicita nella copia diagnostica e' qualificare il metodo statico CCharsetConverter::ToUtf8 senza il getter globale. Riuso effettivo di InternalParse, CRegExp, libiconv, TinyXML1 e logger già verificati. Non include Parse(UNKNOWN), servizi lingua o fallback automatico.

Test: conversione esplicita UTF8/CP1252 e riparazione entità, charset usato, comportamento originale del documento a fine esatta, ramo legacy ASCII esplicito, rifiuto conversione strict UTF16 bytes/alias UTF8 malformato/non supportato con conservazione del precedente albero, vero errore XML e svuotamento albero con campo charset precedente invariato, recupero. Nessuna garanzia di sicurezza o copertura completa.

Dopo la verifica host, stesso fixture su Wii U C++17/WUT con OSReport reale; riuso dei prefix verificati libiconv, PCRE, TinyXML e logger. Il file RPX e' una prova di sola compilazione finché il gate Cemu separato non verifica l'esecuzione.
