# Gate host Kodi CCharsetConverter statico

Prova diagnostica con Kodi `a3a448d26b8d560a65655dab2cd122994dc4e146`. Usa il vero header pubblico CCharsetConverter e i corpi originali esatti `ToUtf8`, `utf8To` (tre overload), `CInnerConverter::customConvert`/`convert`, adattatore iconv e costanti, con dichiarazione interna limitata ai due template utilizzati. Non crea istanze, singleton, GUI, servizi lingua o conversioni predefinite, e non modifica il source originale. Riuso il gate autentico GNU libiconv1.17 e il logger reale.

Il fixture esplicito testa CP1252, stringa vuota e NUL interno, conversione UTF16 BE/LE permissiva e comportamento strict originale su terminatore byte, output typed UTF16/UCS4 e NUL aggiuntivo originale nell'output byte, fast path UTF-8 originale non validato contro alias iconv strict/lenient. Sono divergenze diagnostiche, non garanzie di sicurezza; nessuna correzione silenziosa e nessuna pretesa di full ABI/charset detection. Host prima di qualsiasi port Wii U.
