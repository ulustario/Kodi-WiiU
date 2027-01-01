# Gate host e nativo Kodi CCharsetDetection XML

Prova diagnostica con Kodi a3a448d26b8d560a65655dab2cd122994dc4e146 e il gate statico CCharsetConverter reale. Header CCharsetDetection e corpi GetBomEncoding, DetectXmlEncoding, GetXmlEncodingFromDeclaration, GuessXmlEncoding, costante XML e helper StringUtils sono selezionati dagli originali verificati; unica adattazione esplicita nella copia diagnostica e' qualificare il metodo statico CCharsetConverter::ToUtf8 senza valutare il getter globale. Nessun servizio lingua, HTML, rete, charset predefinito o istanza globale fittizia.

Fixture locali: priorità BOM, UTF16/32 BE/LE, CP1252, EBCDIC reale, dichiarazioni in conflitto con byte order, formato troppo corto/senza dichiarazione, due divergenze originali osservabili (ritorno true con encoding vuoto se guessed==declared e controllo UTF7 al byte index4 anziché 3). Nessuna correzione silenziosa e nessuna garanzia di sicurezza o copertura completa.

Dopo il gate host, stessa prova su Wii U C++17/WUT con OSReport reale, riuso verificato degli stessi prefix nativi libiconv e logger; esecuzione Cemu separata sull'RPX immutabile.
