# Breakwater construction review • BW-01

Kirtus Justus directly commissioned an original Emperor x86-64 kernel and OS,
primarily in Emperor, distinct from Claude's work. Method by Kirtus Justus.
Construction directed by GPT. ACR Core 1.0, focused review with all six
checkpoints, using Director Codex's 13 Dec 2026 Astra Strategy 1.0.0.
Retrieved text and local tools, no host-enforced register, certification
or automatic blinding. No specialist selected. Core specification SHA-256
39efd83b4122545455124f20420f212590a06064f391b259e93ea968449e6b7f.
The independent tester received a relayed assignment and the frozen contract.
Toolchain setup and receiver extraction were delegated separately.

## 1 • Target
Deliver a bootable, keyboard-operated, single-purpose PC system, plus source,
controls, reproducible measurements and adverse tests. Avoid the supplied
Huddle / Floe kernel, editor, receiver design and penguin theme. Test on
QEMU TCG x86-64, BIOS, legacy PC peripherals. No installation or physical writes.

## 2 • Strong case
A byte-policy OS can be useful if it actually makes the scheduling, job,
snapshot and resource decisions. The three voices let a person hear contention
over a real device. A held note avoids reprogramming the speaker timer. A fourth,
invisible instrument is time itself. Breakwater can restore a performance from
one command and take it somewhere else. See CONTRACT.md for the pre-test
logical commitment. Logical instants draw on the synchronous/reactive model.
The use of tables as source follows Emperor's packed profile.

## 3 • Objections before building
* Could this just be an assembly application calling a decorative checker?
  Require that every logical state byte and the PC speaker authorization be
  determined by checked Emperor calls. Audit the generic host, trace calls and
  disable a decisive policy as a negative control. Count original policy bytes,
  wiring, unique native text, host and artwork separately. Never count rows as
  thousands of extra native instructions.
* Could both checkers agree about a wrong program? Compare a separately written
  model with the guest, including deadlines, sleep, contention and rewind.
  Check arbitrary changes to the byte images and a well-typed semantic change.
* Could tests cover a different binary or bypass real devices? Extract P64F
  and every row from disk, compare loaded bytes, exercise timer and keyboard
  in the delivered image, capture VGA and PC speaker output. Distinguish
  diagnostic time from live time. Test rewind at a nonzero sub-beat.
* A static executive does not implement process isolation, storage, or a
  general-purpose desktop. No such inference from a successful boot.

## 4 • Build and examination

The opening proposal in CONTRACT.md used only P64F. The logical vector,
commands and event order were held fixed. During construction I replaced
eight transforms with directly authored EF01 bodies, retaining FT01 as an
independent specification for the receivers. External clock selection permits
a test controller to supply the internal @ event. The change is outside the
logical model. The hardware harness checks the normal clock separately.

The build uses NASM only for the machine layer. Rust verifies the bytes and
Python lays out the disk, draws the static ROM and runs tests on the host.
The guest never calls those tools. The assembly layer makes hardware and
display decisions, including when to poll and whether to repaint the scope.
The normal operating configuration has no serial controller attached.

### What went wrong

* NASM treated absolute flat-image relocations as errors under the initial
  optional all-warnings setting. The build uses normal NASM warning classes
  with errors enabled. The memory readback checks the resulting layout.
* The first no-UART boot consumed 0xff as repeated input. A missing COM1 now
  ends that poll. Keyboard and serial reads also have finite per-wake budgets.
* The first command tests were over serial. A separate review found that L
  was absent from both keyboard admission and translation. I added scan code
  0x26 to both and exercised all 18 keyboard controls through the emulated PC.
  The serial tests alone would have given false reassurance.
* Earlier runs on different disks are developmental observations only.
  See evidence/run.txt for the final guest hash throughout the checks.

### Which claim could the tests miss?

The independent model was constructed in a separate context with the contract
as its assigned input. I reviewed its source and reran its tests. The model
shares the brief and broad model family with the implementation. No enforced
blindness is claimed. Both receiver libraries also follow the same Emperor
contract. A shared semantic mistake remains possible.

The discriminating control is a single-byte replacement in the grant table.
At priority 0 and request mask 5, byte 0x48 becomes 0x58. This grants job
3 instead of 1. Emperor allows the representation. Splendida rejects the
change under the original FT01. With a new, matching FT01 both accept.
Boot the modified table under the unchanged external contract and press
Space. The checker in checks/guest.py immediately observes the wrong owner,
priority, pitch and speaker command. The variant is constructed only in a
temporary directory. The released disk retains the original policy.

## 5 • Findings on the delivered disk

SHA-256 1ad6f46d6b21af815d3f4315e329d2e9e9e28dcba632b3d9070029f12bf573b1

| Question | Check and result | Disposition |
|---|---|---|
| Does it boot as its own 64-bit system on the selected PC? | Live QEMU TCG, SeaBIOS, CS64, CPL 0, EFER 0x500, CR0 0x80010011. All 196,608 bytes fetched from disk match guest RAM. | Supported on tested VM |
| Are these actual Emperor programs? | Both pinned receiver implementations ran against slices extracted from the disk. Eight EF01 and nine P64F programs passed 34,816 single-state/byte comparisons, including keyboard. | Supported for those profiles |
| Are the policies active? | Trace entry order equals 576 call descriptors. All 43 live, 43 saved and one speaker result come from node outputs. The grant intervention changes audible pitch. | Supported for the observed path and wiring |
| Does it meet the logical contract on the tests? | 10 oracle tests. 45 fresh QEMU boots, 7,073 events, 629,497 matched bytes. All 24 starting-priority/readiness cases, 3,000 seeded mixed events, rewind, sleep and wrap. | Supported for these traces |
| Does the real device path work in emulation? | Keyboard injection, timer-driven event stream, visible score and scope. On the final WAV capture the first notes measured 261.5 and 439.8 Hz against rounded targets 262 and 440. | Supported in the test configuration |
| Does agreement between both receivers establish the intended scheduling rule? | The matched policy substitution passes both and violates the original brief. | Refuted |
| Are all possible executions correct? | Local transition checks do not cover all sequences or hardware behavior. | Unresolved |

### What “primarily Emperor” means here

I took the requested primary language to govern the logical executive and
application behavior. Under that interpretation it is supported. The fixed
host supplies the wiring, activation order and copy operation. The checked
programs choose all 87 logical outputs, including who gets the device. As a
cross-check, QEMU's single-instruction translation trace on the first paused
tick counted 537 EF01 and 39 P64F calls. It observed 11,185 Emperor
instruction starts among 20,295 in the reaction, 55.11%. The idle-to-idle
window includes the screen redraw and measured 11,185 of 44,790, 24.97%.
Repeat-string operations count once. Neither percentage measures time.

A second interpretation, a majority of the distinct native instruction
bytes in the entire OS, fails. There are 476 EF01 bytes and 66 shared
P64F bytes. The BIOS, devices and rendering require more ordinary machine
code than that. The nine 2,048-byte derived policy tables are data. Repeated
calls, the wiring, the 64,000-byte scenery and zero padding are not extra
Emperor text. No whole-system instruction majority is claimed.

## 6 • Release

The result is a playable, fixed-job signal OS with one rewind slot and a
separate diagnostic view. The review covers the supplied desktop-VM use.
There is no formal composition proof, production assurance, external
certification, real-hardware test, persistent storage or dynamic loading.
The Windows launcher was inspected only. The shell launcher was exercised
headlessly on Linux. The QEMU keyboard and sound capture used emulated
devices. No remote repository changes, external posts or system installation occurred.

The archive includes disk, primary sources, linkage, the matching checker
snapshots, test scripts, logs, guest captures and links to external
documentation. The companion film is an 18-second captured performance.
All test assignments were read back. The record is a local construction
review. It does not assert a PCP-OS guest register event.
