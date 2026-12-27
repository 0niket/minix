# The BIOS loads this sector at physical address 0x7c00 in real mode.
.code16
.global start
start:
    cli
    xorw %ax, %ax
    movw %ax, %ss
    movw $0x7c00, %sp
    sti
stop:
    cli
    hlt
    jmp stop

.org 510
.word 0xaa55
