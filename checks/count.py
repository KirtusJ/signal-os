"""Trace the first timer reaction in a copy of a built Breakwater disk.

QEMU TCG must support one-insn-per-tb, exec,nochain and -dfilter. Each
Trace record names a guest PC before execution. Count a REP string operation
once even if QEMU splits iterations into adjacent identical PCs. Counts are
neither processor cycles nor host instructions. Report two nested windows in
the 0x10000..0x1ffff code range. Observe the first idle-to-idle interval,
then isolate the timer reaction inside it, from routine entry through RET.
"""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
BASE = 0x10000
TRACE = re.compile(rb'Trace 0: \S+ \[[0-9a-fA-F]+/([0-9a-fA-F]+)/')


def require(test, msg):
    if not test:
        raise ValueError(msg)


def run(qemu, tmp):
    cmd = [qemu, '-machine', 'pc', '-accel', 'tcg,one-insn-per-tb=on',
           '-smp', '1', '-drive', 'file=test.img,format=raw,if=ide',
           '-snapshot', '-boot', 'c', '-display', 'none', '-serial', 'none',
           '-qmp', 'stdio', '-debugcon', 'file:e9', '-no-reboot',
           '-d', 'exec,nochain', '-D', 'pcs', '-dfilter', '0x10000..0x1ffff']
    # Wait until the second frame, so the first reaction has fully returned.
    with subprocess.Popen(cmd, cwd=tmp, stdin=subprocess.PIPE,
                          stdout=subprocess.DEVNULL) as proc:
        try:
            deadline = time.monotonic() + 30
            while not (tmp/'e9').exists() or (tmp/'e9').stat().st_size < 179:
                require(proc.poll() is None, 'QEMU stopped before two timer frames')
                require(time.monotonic() < deadline, 'timer frame timeout')
                time.sleep(0.005)
            proc.stdin.write(b'{"execute":"qmp_capabilities"}\n{"execute":"quit"}\n')
            proc.stdin.flush()
            require(proc.wait(timeout=3) == 0, 'QEMU shutdown failed')
        finally:
            if proc.poll() is None:
                proc.kill()
    e9 = (tmp/'e9').read_bytes()
    require(e9[:3] == b'\xfc\xfb@' and e9[90:92] == b'\xfb@', 'expected timer frames')


def sample(path, binary):
    # Find the timer-only mov al,'@' / call rel32 site in station, before data.
    positions = [m.start() for m in re.finditer(b'\xb0\x40\xe8', binary[:0x4000])]
    require(len(positions) == 1, 'ambiguous timer call site')
    call = BASE + positions[0] + 2
    end = call + 5
    entry = end + struct.unpack_from('<i', binary, call - BASE + 1)[0]
    idle = BASE + binary[:0x4000].index(b'\xfb\xf4\xfa')  # sti / hlt / cli
    cycle = []
    with path.open('rb') as f:
        for line in f:
            match = TRACE.match(line)
            if not match:
                require(not line.startswith(b'Trace '), 'unrecognized QEMU trace format')
                continue
            pc = int(match[1], 16)
            if not cycle and pc != idle:
                continue
            if cycle and pc == idle:
                break
            if cycle and cycle[-1] == pc:
                require(binary.startswith((b'\xf3\x6e', b'\xf3\xa4', b'\xf3\xaa',
                                           b'\xf3\x48\xa5'), pc - BASE),
                        'unexpected consecutive duplicate guest PC')
            else:
                cycle.append(pc)
        else:
            raise ValueError('incomplete idle-to-idle trace')
    require(cycle.count(call) == cycle.count(end) == 1, 'expected one timer dispatch')
    pcs = cycle[cycle.index(call) + 1:cycle.index(end)]
    require(pcs and pcs[0] == entry and binary[pcs[-1] - BASE] == 0xc3,
            'bad entry or exit')
    return pcs, cycle


def audit(binary, layout, pcs, cycle):
    def data(name):
        pc, size, digest = layout[name]
        b = binary[pc - BASE:pc - BASE + size]
        require(len(b) == size and hashlib.sha256(b).hexdigest() == digest,
                f'disk and layout disagree on {name}')
        return b

    names = ['p64f'] + sorted(p.stem for p in (ROOT/'score').glob('*.ef01'))
    by_pc = {}
    entries = {}
    for name in names:
        addr = layout[name][0]
        source = ROOT/'receivers/p64f.bin' if name == 'p64f' else ROOT/f'score/{name}.ef01'
        code = data(name)
        require(code == source.read_bytes(), f'disk and source disagree on {name}')
        entries[addr] = name
        for pc in range(addr, addr + len(code)):
            require(pc not in by_pc, 'overlapping code')
            by_pc[pc] = name
    expected = [addr for addr, *_ in struct.iter_unpack('<IIHHHH', data('network'))]
    actual = [pc for pc in pcs if pc in entries]
    require(actual == expected, 'traced entry PCs disagree with network order')
    require(all(pc < 0x14000 or pc in by_pc for pc in cycle), 'unexpected PC in data')
    for i, pc in enumerate(pcs):
        if pc in entries:
            prev = pcs[i-1] - BASE
            require(binary[prev:prev+2] == b'\xff\xd0', 'expected indirect call')
    calls = Counter(entries[pc] for pc in actual)
    starts = Counter(by_pc[pc] for pc in pcs if pc in by_pc)
    for profile, group in [('EF01', names[1:]), ('P64F', names[:1])]:
        nc = sum(calls[name] for name in group)
        ns = sum(starts[name] for name in group)
        print(f'{profile}: {nc} calls, {ns} instruction starts')
    total = sum(starts.values())
    require(sum(pc in by_pc for pc in cycle) == total, 'extra Emperor code outside reaction')
    print('First paused hardware tick, guest instruction starts, REP counted once per operation')
    for label, window in [('Reaction (entry through RET)', pcs), ('Idle to idle', cycle)]:
        print(f'{label}: Emperor {total}/{len(window)} ({total/len(window):.2%}), '
              f'other x86 {len(window)-total}')
    print('Reaction includes speaker and trace. Idle to idle adds IRQ, dispatch, polling')
    print('and drawing. Both exclude boot. Counts are not cycles or elapsed time.')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--qemu', default=os.environ.get('QEMU', 'qemu-system-x86_64'))
    args = ap.parse_args()
    qemu = shutil.which(args.qemu)
    if not qemu:
        ap.error('set QEMU or install qemu-system-x86_64')
    qemu = Path(qemu).absolute()
    print(subprocess.check_output([qemu, '--version'], text=True).splitlines()[0])
    with tempfile.TemporaryDirectory(prefix='breakwater-count-') as folder:
        tmp = Path(folder)
        raw = (ROOT/'out/breakwater.img').read_bytes()
        (tmp/'test.img').write_bytes(raw)
        print('Guest SHA-256', hashlib.sha256(raw).hexdigest())
        layout = json.loads((ROOT/'out/layout.json').read_text())
        run(qemu, tmp)
        binary = raw[512:]
        audit(binary, layout, *sample(tmp/'pcs', binary))


if __name__ == '__main__':
    main()
