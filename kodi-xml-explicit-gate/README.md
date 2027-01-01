# Gate host e nativo Kodi CXBMCTinyXML::Parse esplicito

Copia diagnostica del ramo originale con encoding esplicito (129–139), del costruttore con charset suggerito (38–42) e dei veri helper ToUpper di StringUtils. Header originale, reale InternalParse e RegExp/TinyXML1/logger già verificati. Il solo guard diagnostico rifiuta UNKNOWN prima di qualsiasi mutazione; non rappresenta il comportamento del Parse(UNKNOWN) originale e non costituisce un parser completo o una modifica di produzione.

Test: charset suggerito normalizzato, UTF8 esplicito/legacy e pulizia dei campi, entità riparate, comportamento reale exact-end false/no-error con root presente e reale falso/errore XML malformato. Il guard UNKNOWN viene verificato sia su documento nuovo sia con stato preesistente. Nessun servizio lingua o fallback fittizio; SaveValuesToXml originale resta fuori perche' invoca Parse con encoding predefinito.

Dopo la verifica host, stesso fixture su Wii U C++17/WUT con OSReport reale; riuso dei prefix verificati PCRE, TinyXML e logger. Il file RPX e' una prova di sola compilazione finché il gate Cemu separato non verifica l'esecuzione.
