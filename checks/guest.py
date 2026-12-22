"""Boot a fresh x86 PC per trace and compare its E9 log with the Python model.

Run python3 checks/guest.py or select named cases with --trace NAME.
QEMU may point to a qemu-system-x86_64 binary or executable wrapper.
"""

import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

if __package__:
    from .oracle import Station, traces
else:
    from oracle import Station, traces


ROOT = Path(__file__).resolve().parents[1]
FRAME_SIZE = 89
FIELDS = "focus cursor playing period elapsed next grant pitch quiet view".split()
for job in range(1, 4):
    FIELDS.extend(f"job{job}.{field}" for field in
                  "awake lengthMinus1 phase p0 p1 p2 p3 p4 p5 p6 p7".split())
FRAME_FIELDS = (["marker", "input"] + ["state." + f for f in FIELDS]
                + ["slot." + f for f in FIELDS] + ["audible_pitch"])


class GuestError(Exception):
    pass


def read_exact(log, proc, count, deadline, phase):
    """Follow a regular file that QEMU is still appending to."""
    received = bytearray()
    while len(received) < count:
        block = log.read(count - len(received))
        if block:
            received.extend(block)
            continue
        if proc.poll() is not None:
            raise GuestError(f"QEMU exited with code {proc.returncode} during {phase}")
        if time.monotonic() >= deadline:
            raise GuestError(f"timeout during {phase}, read {len(received)}/{count} bytes")
        time.sleep(0.005)
    return bytes(received)


def freeze(log, proc):
    deadline = time.monotonic() + 10
    if read_exact(log, proc, 1, deadline, "boot") != b"\xfc":
        raise GuestError("expected boot marker 0xfc")
    proc.stdin.write(b"\x13")
    proc.stdin.flush()
    while True:
        marker = read_exact(log, proc, 1, deadline, "freeze")
        if marker == b"\xfd":
            return
        if (marker != b"\xfb" or
                read_exact(log, proc, FRAME_SIZE - 1, deadline, "initial tick")[0] != ord("@")):
            raise GuestError("expected a hardware tick or freeze marker 0xfd")


def compare(log, proc, events):
    station = Station()
    proc.stdin.write(events.encode("ascii"))
    proc.stdin.flush()
    deadline = time.monotonic() + 10 + len(events) / 100
    for index, char in enumerate(events, 1):
        phase = f"event {index}/{len(events)} {char!r}"
        actual = read_exact(log, proc, FRAME_SIZE, deadline, phase)
        state = station.step(char)
        audible = state[7] if state[2] and not state[8] else 0
        expected = bytes([0xfb, ord(char)]) + state + station.slot + bytes([audible])
        if actual != expected:
            differences = [
                f"{field} expected {want}, got {got}"
                for field, want, got in zip(FRAME_FIELDS, expected, actual)
                if want != got
            ]
            recent = events[max(0, index - 40):index]
            raise GuestError(f"{phase}, recent events {recent!r}\n  " + "\n  ".join(differences))
    # Leave at least one more service interval for a spurious event.
    time.sleep(0.05)
    if log.read(1):
        raise GuestError("extra data after final frame")
    if proc.poll() is not None:
        raise GuestError(f"unexpected QEMU exit with code {proc.returncode}")


def run_case(qemu, image, events):
    debug = image.with_suffix(".e9")
    command = [
        qemu, "-machine", "pc", "-accel", "tcg", "-smp", "1",
        "-drive", f"file={image},format=raw,if=ide", "-snapshot", "-boot", "c",
        "-display", "none", "-monitor", "none", "-serial", "stdio",
        "-debugcon", f"file:{debug}", "-no-reboot",
    ]
    with debug.open("w+b") as log, tempfile.TemporaryFile() as errors:
        proc = subprocess.Popen(command, stdin=subprocess.PIPE,
                                stdout=subprocess.DEVNULL, stderr=errors)
        try:
            freeze(log, proc)
            compare(log, proc, events)
        except (GuestError, BrokenPipeError) as exc:
            errors.seek(0)
            detail = errors.read().decode(errors="replace").strip()
            raise GuestError(f"{exc}\n{detail}" if detail else str(exc)) from exc
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
            proc.stdin.close()


def main():
    cases = dict(traces())
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", type=Path, default=ROOT / "out" / "breakwater.img")
    parser.add_argument("--qemu", default=os.environ.get("QEMU"))
    parser.add_argument("--trace", action="append", choices=cases)
    args = parser.parse_args()
    qemu = args.qemu or shutil.which("qemu-system-x86_64") or ROOT.parent / "kit" / "qemu"
    if not shutil.which(str(qemu)):
        parser.error("set QEMU or install qemu-system-x86_64 on PATH")
    selected = args.trace or list(cases)
    count = 0
    with tempfile.TemporaryDirectory(prefix="breakwater-") as tmp:
        image = Path(tmp) / "guest.img"
        shutil.copyfile(args.image, image)
        digest = hashlib.sha256(image.read_bytes()).hexdigest()
        print(f"Guest SHA-256 {digest}", flush=True)
        for name in selected:
            try:
                run_case(qemu, image, cases[name])
            except (GuestError, OSError) as exc:
                print(f"FAIL {name} — {exc}", file=sys.stderr)
                return 1
            count += len(cases[name])
        print(f"PASS {len(selected)} independent QEMU boots, {count} events, "
              f"{count * FRAME_SIZE} frame bytes matched (state, slot, audible pitch and framing)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
