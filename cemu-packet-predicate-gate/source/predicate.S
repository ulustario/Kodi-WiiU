/* SPDX-License-Identifier: GPL-2.0-or-later
 * Sequenza diagnostica equivalente ai controlli PPC reali del gate SD
 * (RPX 1fca6a86..., 0200a820..0200a884, 0200aa94..0200aab4).
 * Nessun accesso a file o AVPacket: layout diagnostico a parole verificato.
 */
    .text
    .align 2
    .globl KodiPacketPredicateExact
    .type KodiPacketPredicateExact,@function
KodiPacketPredicateExact:
    /* Il loop originale non supera 601: il compilatore ha emesso ==601. */
    cmplwi 4,601
    bc 12,2,.Lpacket_invalid
    lwz 9,32(3)
    cmpwi 9,0
    bc 4,2,.Lpacket_invalid
    lwz 9,28(3)
    addi 9,9,-1
    lis 10,0x000f
    ori 10,10,0xffff
    cmplw 9,10
    bc 12,1,.Lpacket_invalid
    lwz 9,24(3)
    cmpwi 9,0
    bc 12,2,.Lpacket_invalid
    lwz 9,8(3)
    lis 10,-32768
    cmpw 9,10
    bc 12,2,.Lpts_low
.Ldts_check:
    lwz 9,16(3)
    lis 10,-32768
    cmpw 9,10
    bc 12,2,.Ldts_low
.Lduration_check:
    lwz 9,48(3)
    cmpwi 9,0
    bc 4,1,.Lduration_low
.Lpacket_valid:
    li 3,0
    blr
.Lpts_low:
    lwz 9,12(3)
    cmpwi 9,0
    bc 4,2,.Ldts_check
.Lpacket_invalid:
    li 3,1
    blr
.Lduration_low:
    /* BO5 = stesso test !EQ, solo hint; CR0 deve restare valido. */
    bc 5,2,.Lpacket_invalid
    lwz 9,52(3)
    cmpwi 9,0
    bc 4,2,.Lpacket_valid
    b .Lpacket_invalid
.Ldts_low:
    lwz 9,20(3)
    cmpwi 9,0
    bc 4,2,.Lduration_check
    b .Lpacket_invalid
    .size KodiPacketPredicateExact,.-KodiPacketPredicateExact

    .globl KodiDurationPredicateExact
    .type KodiDurationPredicateExact,@function
KodiDurationPredicateExact:
    cmpwi 3,0
    bc 4,1,.Ldur_low
.Ldur_valid:
    li 3,0
    blr
.Ldur_invalid:
    li 3,1
    blr
.Ldur_low:
    bc 5,2,.Ldur_invalid
    cmpwi 4,0
    bc 4,2,.Ldur_valid
    b .Ldur_invalid
    .size KodiDurationPredicateExact,.-KodiDurationPredicateExact

    /* Differenziale: mfcr materializza CR0 esplicitamente senza modificarlo. */
    .globl KodiDurationPredicateWithCR
    .type KodiDurationPredicateWithCR,@function
KodiDurationPredicateWithCR:
    cmpwi 3,0
    mfcr 9
    stw 9,0(5)
    stw 9,4(5)
    bc 4,1,.Lcr_low
.Lcr_valid:
    li 3,0
    blr
.Lcr_invalid:
    li 3,1
    blr
.Lcr_low:
    mfcr 9
    stw 9,4(5)
    bc 5,2,.Lcr_invalid
    cmpwi 4,0
    bc 4,2,.Lcr_valid
    b .Lcr_invalid
    .size KodiDurationPredicateWithCR,.-KodiDurationPredicateWithCR

    /* Controprova sorgente: uscita dinamica LR legge EQ dopo branch !GT.
     * Il successore incerto BCLR non autorizza a scartare CR0.EQ.
     */
    .globl KodiDurationPredicateUncertain
    .type KodiDurationPredicateUncertain,@function
KodiDurationPredicateUncertain:
    mr 9,3
    li 3,1
    cmpwi 9,0
    bc 4,1,.Luncertain_low
    li 3,0
    blr
.Luncertain_invalid:
    li 3,1
    blr
.Luncertain_low:
    bclr 5,2,0
    cmpwi 4,0
    bc 12,2,.Luncertain_invalid
    li 3,0
    blr
    .size KodiDurationPredicateUncertain,.-KodiDurationPredicateUncertain

    .globl KodiDurationPredicateUncertainWithCR
    .type KodiDurationPredicateUncertainWithCR,@function
KodiDurationPredicateUncertainWithCR:
    mr 9,3
    li 3,1
    cmpwi 9,0
    mfcr 10
    stw 10,0(5)
    stw 10,4(5)
    bc 4,1,.Luncertain_cr_low
    li 3,0
    blr
.Luncertain_cr_invalid:
    li 3,1
    blr
.Luncertain_cr_low:
    mfcr 10
    stw 10,4(5)
    bclr 5,2,0
    cmpwi 4,0
    bc 12,2,.Luncertain_cr_invalid
    li 3,0
    blr
    .size KodiDurationPredicateUncertainWithCR,.-KodiDurationPredicateUncertainWithCR
