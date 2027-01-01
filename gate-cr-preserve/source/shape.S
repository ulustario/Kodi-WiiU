/* SPDX-License-Identifier: GPL-2.0-or-later
 * Explicit PPC32 control-flow microprobe, not a production patch.
 * Same CR0/CR7 save/restore and backward branch shape as observed PyList_New.
 */
.text
.align 2
.globl cr_preserve_shape
.type cr_preserve_shape,@function
cr_preserve_shape:
 stwu 1,-32(1)
 mflr 0
 stw 0,36(1)
 stw 30,24(1)
 stw 31,28(1)
 /* Seed prior CR0 from r5: EQ or GT, then replace with size result. */
 mtcrf 128,5
 or. 30,3,3
 blt .Lnegative
 cmpwi 7,4,0
 beq 7,.Lcold
.Lhot:
 mfcr 8
 stw 8,8(1)
 bl cr_clobber
 lwz 8,8(1)
 mtcrf 128,8
.Lchoose:
 bne .Lnonzero
 li 31,0
 b .Ldone
.Lnonzero:
 li 31,1
 b .Ldone
.Lcold:
 mfcr 9
 stw 9,8(1)
 bl cr_clobber
 cmpwi 7,3,0
 lwz 9,8(1)
 mtcrf 128,9
 bne 7,.Lchoose
 li 31,-2
 b .Ldone
.Lnegative:
 li 31,-1
.Ldone:
 mr 3,31
 lwz 0,36(1)
 lwz 30,24(1)
 lwz 31,28(1)
 mtlr 0
 addi 1,1,32
 blr
.size cr_preserve_shape,.-cr_preserve_shape

/* The compare after call and intervening store, backward bne skips overwrite. */
.globl cr_backward_shape
.type cr_backward_shape,@function
cr_backward_shape:
 stwu 1,-32(1)
 mflr 0
 stw 0,36(1)
 stw 30,24(1)
 stw 31,28(1)
 mr 30,3
 mr 31,4
 b .Lallocate
.Lzero:
 stw 30,0(31)
.Lreturn:
 lwz 3,0(31)
 lwz 0,36(1)
 lwz 30,24(1)
 lwz 31,28(1)
 mtlr 0
 addi 1,1,32
 blr
.Lallocate:
 bl cr_clobber
 /* Test input, not callee value; nonzero skips zero-store. */
 cmpwi 30,0
 stw 3,0(31)
 bne .Lreturn
 b .Lzero
.size cr_backward_shape,.-cr_backward_shape

.globl cr_clobber
.type cr_clobber,@function
cr_clobber:
 /* CMPWI prevents Cemu simple-function inlining. */
 li 3,77
 cmpwi 0,3,77
 cmpwi 7,3,0
 blr
.size cr_clobber,.-cr_clobber
/* WUT elf2rpl does not accept a GNU-stack note section. */
