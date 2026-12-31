# The BIOS loads this sector at physical address 0x7c00 in real mode.
.code16
.global start
start:
    cli
    xorw %ax, %ax
    movw %ax, %ss
    movw $0x7c00, %sp
    sti
.ifdef EMIT
    # Set COM1 to 115200 baud, 8 data bits, no parity, one stop bit.
    movw $0x3fb, %dx
    movb $0x80, %al
    outb %al, %dx
    movw $0x3f8, %dx
    movb $1, %al
    outb %al, %dx
    incw %dx
    xorb %al, %al
    outb %al, %dx
    movw $0x3fb, %dx
    movb $3, %al
    outb %al, %dx

    # The binary is a flat sector loaded at physical address 0x7c00.
    xorw %ax, %ax
    movw %ax, %ds
    movw $(0x7c00 + message - start), %si
    cld
send:
    movw $0x3fd, %dx
    inb %dx, %al
    testb $0x20, %al
    jz send
    lodsb
    testb %al, %al
    jz stop
    movw $0x3f8, %dx
    outb %al, %dx
    jmp send
message:
    .asciz "MINIX-002 BOOT\n"
.endif
stop:
    cli
    hlt
    jmp stop

.org 510
.word 0xaa55
