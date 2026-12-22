# Breakwater 01  •  Emperor signal OS

![Breakwater running on the emulated PC](evidence/score.png)

**Three lighthouses. One wire. A clock you can take back.**

Breakwater is an original bootable x86-64 instrument for Kirtus Justus. Cape,
Bell and Buoy are resident signal jobs. Each asks for the same PC speaker.
The operating system turns their competing requests into a melody. The lamp
shows a grant, the little bars show the independent loop positions, and the
white outline shows the note you can edit. The opening loops meet again
after 280 steps. That's the phase pattern, not a promise about the period
of the music.

[Watch the demo](Breakwater.mp4) · [Boot image](out/breakwater.img) · [Construction review](REVIEW.md) · [Machine model](MACHINE.md)

## Play in a minute

1. Extract the entire folder. Use [QEMU's full-system x86 emulator](https://www.qemu.org/download/).
   No compiler is needed to play. This is a legacy BIOS disk, **for a VM only**.
2. On Windows try **Play.cmd**. It looks in Program Files and on PATH,
   requests DirectSound and retries without explicit audio if that fails.
   On Linux run **AUDIO=pa ./run.sh** with a PulseAudio-compatible server,
   **AUDIO=alsa ./run.sh** with ALSA, or **./run.sh** for a visual run.
   For macOS try **AUDIO=coreaudio ./run.sh**. Backends depend on the QEMU build.
   Start with the volume low. Close the emulator window to power off.
3. Tap **Space**. Press **V** to see who won the last 32 beats. Press **V**
   again, then **B** to bookmark the whole logical station. Try **2**, **M**,
   **T**, **T** and **T**. **R** takes you back to the saved instant,
   including the fraction of a beat and who had first claim to the next note.

The tested host was Linux with QEMU TCG and SeaBIOS. The Windows and macOS
launch options are provided for convenience and were not exercised here.
From the extracted directory the visual shortcut is

```sh
qemu-system-x86_64 -machine pc -accel tcg -m 32 -drive file=out/breakwater.img,if=ide,format=raw -snapshot -serial none -nic none
```

For the audio options available locally use `qemu-system-x86_64 -audiodev help`.
The speaker is monophonic. Identical adjacent pitches sustain across grants.
**AUDIO=wav ./run.sh** records the QEMU speaker to `out/performance.wav`.
Some QEMU WAV backends omit idle time.

## Playbook

| Keys | Action |
|---|---|
| Space / N | Start or pause / take one step, even when paused |
| 1, 2, 3 / Tab | Choose Cape, Bell or Buoy / cycle |
| A / D | Move the edit cursor left / right, wrapping around |
| W / S | Raise / lower through rest, C4, D4, E4, G4, A4, C5, D5 |
| X | Erase the note |
| M | Suspend or wake this job. Its phase freezes while suspended. |
| L | Change the loop length, cycling from eight to three and back up. Restart that job's phase. |
| T | Cycle the shared beat interval. The number in ms is nominal. |
| B / R | Save to one RAM slot / restore it without consuming it |
| Q | Toggle global silence. Scheduling continues. |
| V | Switch between score and live grant history |

Dim trailing notes stay in memory as the loop shrinks. They can still be edited.
An edit, sleep or length change leaves the most recent grant latched until
the next decision. **OUT** shows this latch even on pause. The speaker stops
immediately on pause or global silence. The history, lamp notification timer,
physical sound and input queue are outside the saved state. The slot starts
at the boot state. All edits and the slot disappear on power-off.

![Grant inspector](evidence/scope.png)

**Try a three-against-seven phrase** from a fresh boot. Tap L D W W then
Space. Cape now plays C4 D4 E4. Bell has seven steps, Buoy has five.
Press B, improvise and press R any number of times. The included film uses
this opening. It contains the emulated display and PC speaker, with gain
reduced and audio aligned to playback. No host synthesizer plays the score.

## Inside the disk

This is a small single-address-space executive. It boots directly to a
dedicated operator console. There is no guest Linux, DOS, Python, filesystem,
dynamic application loader or user mode. The three jobs are periodic state
machines of the same kind, with a shared beat, separate phases, lengths,
scores and sleep states. No arbitrary task binaries run.

* **Emperor** supplies every next-state and speaker decision. There are eight
  variable-body EF01 programs and nine FT01 programs on a shared P64F reader.
  Their binary sources are under [score](score/). [compose.py](compose.py)
  documents how the bytes and the graph were authored. The linker builds from
  those binary sources and the explicit wiring without running compose.py.
* **The host binding** is [station.asm](machine/station.asm). It installs the
  interrupt gates, manages the PC, calls the fixed graph, copies the results,
  emits traces and drives the speaker. [boot.asm](machine/boot.asm) enters
  long mode. [display.inc](machine/display.inc) draws the console.
* **Verification** runs before release on the build host. The pinned
  [Emperor and Splendida receiver modules](receivers/README.md) check
  the exact disk slices against the policies. They do not check the entire
  boot path or prove the composition. See [REVIEW.md](REVIEW.md).
* [MACHINE.md](MACHINE.md) explains the program and hardware interfaces.
  [CONTRACT.md](CONTRACT.md) preserves the original logical test basis.

## Rebuild and challenge

Use a Linux x86-64 host, Python 3.10+, NASM 2.16, recent stable Rust, a
linker and standard shell tools. QEMU 10 with TCG, SeaBIOS and the WAV audio
backend was used for the guest tests. No crate downloads. The source subsets,
licenses and file digests travel with the project. Exact [tool versions](evidence/tools.txt)
and the [executed run](evidence/run.txt) are included.

```sh
sha256sum -c SHA256SUMS
./verify.sh
sha256sum out/breakwater.img
```

The full run rebuilds the disk and starts dozens of short-lived VMs.
`python3 build.py` alone just builds and checks the image. Set RUSTC or QEMU
to an absolute path if needed. Use a clean, trusted checkout. Run Python
without -O. To edit the design, change compose.py then run
`python3 compose.py` followed by `./verify.sh`. Regenerating overwrites
the corresponding files under score. Keep the independent oracle unchanged
unless you deliberately revise the behavioral contract.

The optional `python3 checks/film.py` records a new live performance,
requiring FFmpeg with libx264. Timing varies with host scheduling. The
boot image itself was rebuilt byte for byte. Its SHA-256 is
`1ad6f46d6b21af815d3f4315e329d2e9e9e28dcba632b3d9070029f12bf573b1`.

Designed and constructed by GPT for Kirtus Justus in December 2026.
Emperor, Splendida and Adversarial Claim Review were created by Kirtus Justus.
Upstream source notices are in receivers/Emperor/LICENSE and receivers/Splendida/LICENSE.
The boot path, voice design, binary programs, layout and pixel art were made
for this project. QEMU, NASM, Rust and the firmware are external tools.
