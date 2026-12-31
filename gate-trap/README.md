# Diagnostica PowerPC TW/TWI in Cemu 2.6

**Scopo:** isolare il blocco prima della prima copia strong di `std::shared_ptr` e non alterare Kodi o libstdc++. Gli opcode derivano dal disassembly RPX del [run 52960391600](https://github.com/ulustario/Kodi-WiiU/actions/runs/52960391600) e dall'ultimo marker effettivo del [run 52960603683](https://github.com/ulustario/Kodi-WiiU/actions/runs/52960603683). Lo stack RMW e la creazione del control block funzionano prima della copia.

## Evidenza sorgente, tag Cemu v2.6 commit a6fb0a48eb437a8a41c13b782ac8ae0433bf8f98

- [Interpreter OPC](https://github.com/cemu-project/Cemu/blob/a6fb0a48eb437a8a41c13b782ac8ae0433bf8f98/src/Cafe/HW/Espresso/Interpreter/PPCInterpreterOPC.hpp#L64) tratta TW come breakpoint interno TO=0, senza avanzare il PC per TO=4.
- [Interpreter dispatch](https://github.com/cemu-project/Cemu/blob/a6fb0a48eb437a8a41c13b782ac8ae0433bf8f98/src/Cafe/HW/Espresso/Interpreter/PPCInterpreterImpl.cpp#L454) non include primary opcode3 TWI.
- [IML TW](https://github.com/cemu-project/Cemu/blob/a6fb0a48eb437a8a41c13b782ac8ae0433bf8f98/src/Cafe/HW/Espresso/Recompiler/PPCRecompilerImlGen.cpp#L416) emette LEAVE con il PC corrente; il decoder IML non implementa TWI opcode3.
- [CPUState](https://github.com/cemu-project/Cemu/blob/a6fb0a48eb437a8a41c13b782ac8ae0433bf8f98/src/Cafe/HW/Espresso/PPCState.h#L174) non espone un vettore program exception; l'interprete Slim documenta HLE user mode senza interrupt. Occorre distinguere supporto all'istruzione e consegna dell'eccezione CafeOS. Non promettere equivalenza completa di un'eccezione non ancora implementata.

## Criterio

Toolchain immutabile già usata e RPX ELF32BE FE01. `control` è il controllo positivo del solo harness. `tw` esegue letteralmente word `7c8a4808` (`tw 4,r10,r9`) con 1, INT32_MAX. `twi` word `0c890000` (`twi 4,r9,0`) con 1. In entrambi i casi la condizione è falsa: devono avanzare all'istruzione successiva e uscire con 0. Objdump verifica l'opcode nella funzione di prova. Stesso RPX nelle due modalità, hash e commit build verificati. La cache ufficiale Cemu viene riusata dopo hash. Nessun MLC/firmware, account o media.

Modalità JIT e interprete si provano con il vero log "Recompiler initialized" oppure "Recompiler disabled. Command line --force-interpreter was passed" prima del guest; "CPU-Mode: 3" non è prova backend effettivo su RPX standalone. Richiesti quattro marker OSConsole ordinati e actual coreinit.exit(0) dopo PASS. Timeout, crash, mode non verificata o marker assenti restano fallimenti, non prove di eccezione. I due RPX supplementari `tw_taken` e `twi_taken` hanno operand uguali e quindi devono generare un'eccezione program. Sono costruiti e disassemblati ma non inclusi nella matrice stock: non si dichiara PASS per un timeout né per un crash host. Servono per test futuro di un'implementazione eccezione reale (nessun ritorno al marker ERROR_TAKEN_CONTINUED).

## Prossimo passo

Prima confermare il risultato indipendente sul pacchetto ufficiale; poi patch Cemu source-pinned di valutazione mask TO (signed LT/GT, EQ, unsigned LT/GT) e sign extension immediate, con PC avanzato solo se condizione falsa; preservare esclusivamente gli opcode esatti interni debugger e GDB. Per trap presa, consegnare genuina eccezione program, non avanzare, non saltare controllo. In modalità HLE senza percorso eccezione, riportare esplicitamente limite e terminazione fail-closed, non un PASS. Prima di riusare l'emulatore modificato per VideoBuffer, dimostrare la differenza su RPX immutato e verificare test negativi. Nessun cambiamento del codice produzione della Wii U, nessuna prova hardware.
