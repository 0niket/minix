"""From project root: python3 tickets/MINIX-002/experiments/verify.py"""
import hashlib
from pathlib import Path
import re
import socket
import subprocess as sp
import sys
import time

HERE = Path(__file__).resolve().parent
EXPECTED = b"MINIX-002 BOOT\n"


def require(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def trace(case):
    folder = Path("tmp/boot") / case
    disk = (folder / "disk.img").read_bytes()
    out = folder / "debug"
    out.mkdir(exist_ok=True)
    for name in ("serial.bin", "reset.bin", "loaded.bin", "verified.txt"):
        (out / name).unlink(missing_ok=True)
    listing = sp.check_output(["objdump", "-D", "-b", "binary", "-mi8086",
                               "--adjust-vma=0x7c00", "../disk.img"], cwd=out)
    (out / "disassembly.txt").write_bytes(listing)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = str(sock.getsockname()[1])
    script = (HERE / "trace.gdb").read_text().replace("PORT", port)
    (out / "commands.gdb").write_text(script)
    command = ["qemu-system-i386", "-machine", "pc,accel=tcg", "-nodefaults",
               "-display", "none", "-monitor", "stdio", "-serial", "file:serial.bin",
               "-no-reboot", "-drive", "format=raw,file=../disk.img,snapshot=on",
               "-boot", "c", "-S", "-gdb", "tcp:127.0.0.1:" + port]
    with (out / "qemu.log").open("wb") as err, sp.Popen(
            command, cwd=out, stdin=sp.PIPE, stdout=sp.PIPE, stderr=err) as guest:
        try:
            with (out / "gdb.log").open("wb") as log:
                sp.run(["gdb", "-nx", "-batch", "-x", "commands.gdb"], cwd=out,
                       stdout=log, stderr=sp.STDOUT, timeout=20, check=True)
            # GDB detached immediately before HLT. Observe the CPU independently.
            time.sleep(0.25)
            monitor, _ = guest.communicate(b"info registers\nquit\n", timeout=5)
            (out / "monitor.log").write_bytes(monitor)
            require(guest.returncode == 0, "QEMU failed")
        finally:
            if guest.poll() is None:
                guest.kill()
                guest.wait()

    require((out / "reset.bin").read_bytes() == bytes(512), "unexpected reset RAM")
    require((out / "loaded.bin").read_bytes() == disk, "RAM differs from image")
    steps = re.findall(r"^STEP 0000:([0-9a-f]+) op=(..) ax=(....) ss=(....) sp=(....) dx=(....) IF=(.)",
                       (out / "gdb.log").read_text(), re.M)
    require([s[0] for s in steps[:5]] == ["7c00","7c01","7c03","7c05","7c08"], "entry path")
    require(steps[4][2:5] == ("0000","0000","7c00"), "stack setup")
    for pc, op, *_ in steps:
        offset = int(pc, 16) - 0x7c00
        require(0 <= offset < 510 and disk[offset] == int(op, 16), "opcode mismatch")
    halt = int(steps[-1][0], 16)
    require(steps[-1][1] == "f4" and steps[-1][-1] == "0", "expected HLT with IF clear")
    require(re.search(rb"EIP=%08x .*HLT=1" % (halt + 1), monitor), "CPU did not halt")
    # At 0x3f8 the divisor latch and transmit register share an address.
    latch = False
    sent = bytearray()
    for _, op, ax, _, _, dx, _ in steps:
        if op == "ee":
            value = int(ax, 16) & 255
            if dx == "03fb":
                latch = bool(value & 128)
            elif dx == "03f8" and not latch:
                sent.append(value)
    expected = EXPECTED if case == "event" else b""
    require(sent == expected == (out / "serial.bin").read_bytes()
            == (folder / "serial.log").read_bytes(), "serial mismatch")
    result = (f"{case}: SHA256 {hashlib.sha256(disk).hexdigest()}\n"
              f"RAM at 0x7c00: zero at reset, matches all 512 bytes at entry\n"
              f"HLT at {halt:#x}, EIP={halt+1:#x}, HLT=1, COM1={bytes(sent)!r}\n")
    (out / "verified.txt").write_text(result)
    print(result)


if __name__ == "__main__":
    sp.run([sys.executable, "tests/test_boot.py", "-v"], check=True, timeout=20)
    for variant in ("silent", "event"):
        trace(variant)
