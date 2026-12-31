# MINIX-002 — First x86 boot fixture

## User story

As an OS learner, I want to observe our own code running in QEMU so I can distinguish a successful build from a successful boot.

Who benefits — The learner building the OS and contributors changing its boot code.

Intended impact — A boot regression becomes visible even when the assembler succeeds.

Learning goal — Explain why a valid boot signature alone cannot prove the CPU ran our code.

## BDD

- Given a silent guest, when the serial deadline expires, then the harness reports the missing event.
- Given a guest that emits the expected event, when the same check runs, then it passes and saves the trace.

- Given either sector, when SeaBIOS hands off, then the memory at 0x7c00 matches the image and the CPU reaches the fixture halt. The silent case must have independent execution evidence.

Acceptance criteria — The same guest check detects silence and accepts the expected serial event. The debugger run independently confirms execution through HLT for both images.

## Success criteria

- Validate the sector size and BIOS signature.
- Demonstrate the expected failure and subsequent success with a bounded guest test.
- Preserve the image identity, serial trace and replay command for each run.

### Required proofs and evidence

2026-12-27 · Host assembly passed. The object is elf32-i386. Its .text section measures 0x200 bytes (512 decimal). The last two bytes at offsets 510 and 511 are 55 aa.

Replay from the repository root

`mkdir -p tmp/boot`

`clang -target i386-none-elf -Werror -c tickets/MINIX-002/experiments/start.S -o tmp/boot/start.o`

`objdump -h tmp/boot/start.o`

`objdump -s -j .text tmp/boot/start.o | tail -1`

2026-12-31 · Debian 13.7, GNU binutils and QEMU 10.0.13 (TCG, SeaBIOS). Before the COM1 change, `python3 tests/test_boot.py Boot.test_event` failed with a missing event after three seconds. Both sectors passed the 512-byte and 55 aa checks. Only the emitting sector proved execution by writing `MINIX-002 BOOT` followed by LF.

Run `python3 tests/test_boot.py -v` from the project root with GNU as, objcopy and qemu-system-i386 on PATH. The silent case expects a missing event. The other case requires the exact line. Invalid sectors must fail validation. QEMU uses disposable disk writes. Each case retains disk.img, serial.log, qemu.log and result.json under its own directory until replay.

- silent · `python3 tests/test_boot.py Boot.test_silent` · missing event · `tmp/boot/silent/serial.log` (0 bytes) · SHA-256 `6b8d652e6d1659fe1666a67a0a559bf5d8ef51638bb1c2255e4498ef77809e29`
- event · `python3 tests/test_boot.py Boot.test_event` · event · `tmp/boot/event/serial.log` (15 bytes) · SHA-256 `0ff96f18e936282387588d96c8d547eaf0d20b1c2a96987d3a2d790407fa0b98`

The guest test exercises a teaching fixture. It does not boot a kernel. Run the full suite with `python3 -m unittest discover -s tests` (29 tests passed on Debian).

2026-12-31 · Independent execution proof. Run `python3 tickets/MINIX-002/experiments/verify.py` on Linux with GNU binutils, GDB and qemu-system-i386. This rebuilds both images and repeats the ordinary guest tests before separate debugger runs. Tested with GDB 16.3 and QEMU 10.0.13. Use an isolated host because the debugger listens briefly on loopback.

- At reset the 512 bytes starting at physical 0x7c00 were zero. At a hardware breakpoint at 0000:7c00 they matched each disk image byte for byte. GDB stepped the instructions up to HLT. AX became zero and SP became 0x7c00.
- After GDB detached, the QEMU monitor reported HLT=1. The silent CPU advanced from 0x7c0a to 0x7c0b and the emitting CPU from 0x7c4b to 0x7c4c. Data writes to COM1 agreed with the debugger and ordinary serial captures (0 and 15 bytes). Inspect each case's debug/verified.txt, gdb.log, monitor.log and loaded.bin.
- In a disposable copy, replacing `.ifdef EMIT` with `.if 0` caused Boot.test_event to fail for the missing event. All 29 original tests passed unchanged.

### Before vs after states

Before: The assembler produced a valid sector. Guest behavior was unknown.

After: Independent debugger runs confirmed both CPUs reached the halt state. The silent control produced no serial data. The emitting version passes the same event check. Both results retain the exact image and serial trace locally.

### HTML artefact

[evidence.html](evidence.html)

Status: Complete · verified in QEMU on Debian

Next: Integrate the boot regression into the planned make check entry point.
