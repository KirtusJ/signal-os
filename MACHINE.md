# Operating model

## One reaction

The timer wakes the CPU. With maskable interrupts disabled, the foreground
executes one logical tick unless an external clock was requested. It drains
bounded input batches, renders a frame and returns to STI / HLT. The timer
IRQ acknowledges the master PIC and returns. No other IRQ is unmasked.
There is no catch-up scheduler. Long host stalls can stretch the music.
Each logical input completes before the next one starts.

[The original profile distinction](https://github.com/KirtusJ/Emperor/tree/50ef175521ceeeabffe3d08025fc4ced9caf1728/languages/x86-64/fold)
matters. EF01 uses native bytes as source. P64F uses FT01 as source together
with one fixed native reader and derived data. Breakwater adds **wiring**,
a host convention outside the two language profiles. It neither extends the
Emperor grammar nor treats arbitrary assembly as a checked program.

A wire holds a byte. A node calls a System V program with a one-byte slice,
an initial state and, for P64F only, an immutable row table. The low result
word is a pulse, since exactly one event can be counted. The high word is a
successor in 0..7. The pair becomes two new wires. The host ignores the
extra argument for EF01. There are no conditional jumps between nodes.
A node cannot modify another job's storage. The host is trusted to respect
the program and state boundaries.

| Component | Implementation | Responsibility |
|---|---|---|
| Physical input | keyboard.ft01 | Admit set-1 makes, discard releases and extended sequences |
| Console | focus, cursor, console, desk, pitch | Classify events, move selection, transform a note |
| Clock | deadline, advance, length, switch | Divide the tick stream, wrap phases, toggle states |
| IPC | pass, block, union, same, request | Carry selected bytes and one-bit requests |
| Speaker arbiter | grant, rotate | Select one requester, update next priority |
| Rewind | pass, block, union on two separate banks | Choose every saved and live byte, then commit |
| PC binding | NASM | Present input, copy pins, actuate pitch, trace and draw |

Wires 1..8 carry constants 0..7. Wire 0 alone holds an unrestricted event
byte and is never a seed. Wires 16..58 hold the 43 live states. Wires
59..101 hold the saved states. Wires 128 onward are fresh pairs. The linker
checks the producer of each source and checks that no output aliases a live
source. Initial values are checked below eight. Both receivers compare every
node with a table whose outputs lie below eight and whose events are bits.
Consequently, assuming correct native execution and binding, a topological
induction keeps all computed wires valid as subsequent seeds. No proof of
the x86 execution environment follows.

On an arbitration, form one ready bit per awake voice with a non-rest note.
For mask 101 binary and next = 0, Cape wins. Priority moves to Bell. With
the same mask again, Bell is silent so Buoy wins. If a job is continuously
ready, at most two other grants can precede it because priority moves one
past each winner. This concerns arbitration events, independent of elapsed
wall time. No starvation claim covers a suspended or intermittent requester.

## Files, addresses and signals

FT01 starts with the four ASCII bytes and the highest state index. For each
state in order, triples mean inclusive byte endpoint, successor, pulse.
Each row ends at 255. On disk a P64F transition occupies one byte at
8 × input + seed, with successor in bits 3..5 and pulse in bit 6. In EF01
the separate FT01 acts as the checker's requested behavior. The certificate
is the identity map, including states that a particular call site never uses.

Each 16-byte call descriptor is little-endian. It contains 32-bit entry and
table addresses, then 16-bit seed, input, output and reserved fields.
The 87 output indices are 16-bit little-endian. These records and their
memory offsets are independently inspectable in out/layout.json after a build.
The supervisor stack grows down from 0x80000. RAM is identity mapped.

| Address | Use |
|---|---|
| 0 | Unmapped first page |
| 0x1000..0x4fff | Four-level paging structures |
| 0x7c00 | Legacy BIOS boot sector |
| 0x10000..0x13fff | Executive, drivers, renderer and padding |
| 0x14000 onward | Emperor code, tables, graph, palette, font, backdrop |
| 0x40000 | Wire storage and observer state |
| 0x50000 | 64,000-byte off-screen frame |
| 0x60000 | 256 interrupt gates |
| 0xa0000 | VGA mode 13h display |

The BIOS reads six groups of 64 sectors, beginning at LBA 1. Pages from
0x10000 through 0x3ffff are read-only under supervisor write protection.
The guest makes no subsequent disk requests. It has no NX policy, process
isolation or secure boot. Run the reviewed image in a disposable VM.

At the serial input, lowercase commands mirror the keys. DC3 (0x13)
selects external ticks. In this mode @ injects one tick. DC1 (0x11)
returns to timer ticks. No command authenticates a controller, so only
attach a trusted local input. In normal launchers COM1 is disconnected.
Port E9 emits FC after startup, FD/FE on clock changes, then FB, event,
43 live, 43 saved and one audible pitch per reaction. These are binary bytes.
An external-clock pause can sustain the last physical pitch until a new
command arrives. The serial port can drop bytes under overload.

## External design references

* [Intel system programming manual, chapter 4](https://cdrdv2-public.intel.com/922486/325384-092-sdm-vol-3abcd.pdf)
  informed PAE, LME and paging setup. The local register capture checks actual entry.
* [UC Berkeley synchronous/reactive domain](https://ptolemy.berkeley.edu/ptolemyII/ptII11.0/ptII11.0.1/ptolemy/domains/sr/doc/main.htm)
  gives the logical-instant precedent. Breakwater's graph is static and acyclic within one reaction.
* [VGA](https://wiki.osdev.org/VGA_Hardware), [keyboard](https://wiki.osdev.org/PS/2_Keyboard),
  [8259 PIC](https://wiki.osdev.org/8259_PIC) and [PC speaker](https://wiki.osdev.org/PC_Speaker)
  informed the legacy device interfaces. This is an emulated PC target.
* [QEMU PC devices](https://www.qemu.org/docs/master/system/i386/pc.html)
  and [monitor protocol](https://www.qemu.org/docs/master/interop/qemu-qmp-ref.html)
  informed the audio backend, keyboard injection, display capture and physical RAM readback.
* [Receiver provenance](receivers/README.md) gives both pinned Git revisions and exact imported subsets.
