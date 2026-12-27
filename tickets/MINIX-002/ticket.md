# MINIX-002 — First x86 boot fixture

## User story

As an OS learner, I want to observe our own code running in QEMU so I can distinguish a successful build from a successful boot.

Who benefits — The learner building the OS and contributors changing its boot code.

Intended impact — A boot regression becomes visible even when the assembler succeeds.

Learning goal — Explain why a valid boot signature alone cannot prove the CPU ran our code.

## BDD

- Given a silent guest, when the serial deadline expires, then the harness reports the missing event.
- Given a guest that emits the expected event, when the same check runs, then it passes and saves the trace.

Acceptance criteria — The same guest check detects silence and accepts the expected serial event.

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

Guest proof remains open. QEMU was unavailable locally. No raw disk image, boot trace or deadline result has been verified.

### Before vs after states

Before: The silent assembly source had no recorded build result.

After: The assembled section has the expected size and signature. The code halts without emitting serial output. Boot behavior remains untested.

### HTML artefact

[evidence.html](evidence.html)

Status: Paused · host check passed

Next: Build the raw image and verify the silent guest times out in QEMU before adding serial output.
