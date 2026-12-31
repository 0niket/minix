# MINIX-002 — First x86 boot fixture

## Scope

Boot a single sector in QEMU and observe its serial output.

[Ticket and acceptance criteria](ticket.md) · [Development evidence](evidence.html)

## Status and next step

Complete. Run `python3 tests/test_boot.py -v` on Linux with GNU binutils and qemu-system-i386. The silent control hit the three-second deadline. The emitting fixture sent `MINIX-002 BOOT`. Next, connect the regression to the planned make check target.
