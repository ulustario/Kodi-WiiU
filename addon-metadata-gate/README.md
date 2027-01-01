# Ricognizione sorgente: descrittori add-on e file VFS originali

Checkpoint di compilazione **host Linux** del Kodi fissato a
`a3a448d26b8d560a65655dab2cd122994dc4e146`. Non è il port dell'ABI Kodi,
non collega servizi fittizi, non esegue né registra add-on e non contiene
add-on di terzi o flussi multimediali. Non è compatibilità Wii U.

`compile_host.sh <checkout Kodi esatto> <archivi dipendenze> <output vuoto>`
verifica i blob sorgente e gli SHA512 delle dipendenze fissate da Kodi (fmt9.1.0,
spdlog1.10.0, PCRE8.45, libcdio0.80, TinyXML2.6.2_2). I nomi degli archivi
sono elencati nello script; provengono dai manifest ufficiali del commit
Kodi, repository upstream o mirror build-deps Kodi. Non si configurano
servizi di rete. Il configure PCRE genera gli header reali host.

Compila 11 unità di traduzione originali senza patch: `AddonInfoBuilder`,
`AddonInfo`, `AddonType`, `AddonVersion`, `XBMCTinyXML`, `PosixFile`, `IFile`,
`File`, `FileFactory`, `URL`, `AliasShortcutUtils`. Conserva per ciascuna
l'elenco dei simboli irrisolti. La compilazione non equivale a linking o
runtime: non si dichiara che `CFileFactory` o `CAddonInfoBuilder` siano
funzionanti nativamente.

La prima prova reale dei descrittori dovrà passare per
`CAddonInfoBuilder::Generate(path,true)`, `CSpecialProtocol::TranslatePath`,
`CXBMCTinyXML::LoadFile` e `XFILE::CFile::Exists/LoadFile`, mantenendo il
controllo piattaforma e i servizi reali. Lo step successivo dovrà verificare
id, versione e dipendenze di una fixture originale sintetica e casi negativi.
Il manager completo richiede inoltre i reali servizi, profili e database.
Una lettura TinyXML diretta non sostituisce questa catena Kodi.
