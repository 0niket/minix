"""Run from the repository root with GNU binutils and qemu-system-i386."""
import hashlib
import json
from pathlib import Path
import subprocess
import time
import unittest

SOURCE = Path("tickets/MINIX-002/experiments/start.S")
EVENT = b"MINIX-002 BOOT\n"
DEADLINE = 3


def validate(image):
    if len(image) != 512 or image[510:] != b"\x55\xaa":
        raise ValueError("expected a 512-byte sector ending in 55 aa")


def check_guest(case):
    out = Path("tmp/boot") / case
    out.mkdir(parents=True, exist_ok=True)
    obj, disk = out / "start.o", out / "disk.img"
    trace, log = out / "serial.log", out / "qemu.log"
    flags = ["--defsym", "EMIT=1"] if case == "event" else []
    subprocess.run(["as", "--32", "--fatal-warnings", *flags, SOURCE, "-o", obj], check=True)
    subprocess.run(["objcopy", "-O", "binary", "-j", ".text", obj, disk], check=True)
    image = disk.read_bytes()
    validate(image)
    info = dict(sha256=hashlib.sha256(image).hexdigest(), timeout_seconds=DEADLINE,
                serial=str(trace), replay=f"python3 tests/test_boot.py Boot.test_{case}")
    trace.write_bytes(b"")
    cmd = ["qemu-system-i386", "-machine", "pc,accel=tcg", "-nodefaults",
           "-display", "none", "-serial", "file:" + str(trace), "-no-reboot",
           "-drive", f"format=raw,file={disk},snapshot=on", "-boot", "c"]
    result = "launch error"
    try:
        with log.open("wb") as err, subprocess.Popen(cmd, stderr=err) as guest:
            try:
                end = time.monotonic() + DEADLINE
                while True:
                    if guest.poll() is not None:
                        result = "early exit"
                        raise RuntimeError(f"QEMU exited ({guest.returncode}): {log.read_text()}")
                    data = trace.read_bytes()
                    if data == EVENT:
                        result = "event"
                        return result
                    if not EVENT.startswith(data):
                        result = "unexpected serial data"
                        raise AssertionError(f"unexpected serial data: {data!r}")
                    if time.monotonic() >= end:
                        result = "missing event" if not data else "partial event"
                        return result
                    time.sleep(0.01)
            finally:
                guest.kill()
                guest.wait()
    finally:
        info["result"] = result
        (out / "result.json").write_text(json.dumps(info, indent=2) + "\n")
        print(case, result, info["sha256"], flush=True)


class Boot(unittest.TestCase):
    def test_invalid_sector(self):
        for bad in (bytes(512), bytes(509) + b"\x55\xaa", bytes(511) + b"\x55\xaa"):
            with self.assertRaises(ValueError):
                validate(bad)

    def test_silent(self):
        self.assertEqual(check_guest("silent"), "missing event")

    def test_event(self):
        self.assertEqual(check_guest("event"), "event")


if __name__ == "__main__":
    unittest.main()
