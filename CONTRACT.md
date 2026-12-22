# Breakwater • initial contract

A single-address-space signal workstation for one emulated x86-64 PC, legacy BIOS.
Three periodic jobs compete for one speaker. The executive runs a static network
of Emperor P64F calls in topological order once per event. FT01 is the source
for each node. No preemption inside an event. Timer interrupts supply real time.
Interrupt entry, startup, port access, display layout and the fixed call loop
are ordinary x86. No new instructions are counted as Emperor.

## Logical contract, frozen for the independent test
One event at a time. Tick = '@' (internal only), commands are lowercase ASCII.
State vector, in order, all values are single bytes 0..7.

    focus cursor playing period elapsed next grant pitch quiet view
    for each of 3 jobs: awake lengthMinus1 phase p0 p1 p2 p3 p4 p5 p6 p7

Zero-based indices. grant 0 means no owner, 1..3 are the jobs. Start with
0 0 0 5 0 0 0 0 0 0. Jobs start awake (1), phase 0, length 8, 7 and 5.
Initial scores are 10305070, 05030602, 30201000 respectively (0 = rest).
A single rewind slot begins as a copy of this 43-byte vector.
Each event ends with the current vector available to the display.

* 1 2 3 focus a job. Tab cycles focus. a d wrap the cursor across all 8 slots.
  w s increment/decrement the focused slot mod 8. x sets it to rest.
  Editing outside the active length is allowed. m toggles awake on the focused job.
  l changes its length 8 -> 3 -> 4 -> ... -> 8 and resets that phase to zero.
* t changes period 7 -> 2 -> 3 -> ... -> 7 and resets elapsed. q flips
  master quiet without changing logical grants. v flips instrument / inspector.
* Space toggles playing and resets elapsed. Starting issues an immediate
  arbitration at current phases. Stopping retains the last grant & pitch.
* Each tick while playing advances elapsed. When it reaches period, reset it
  to 0 and take one step. n takes a step immediately even when paused and
  resets elapsed. A step first advances every awake phase modulo its own
  length then arbitrates. Sleeping jobs retain phase.
* Arbitration looks for awake jobs whose current note is nonzero, in circular
  order starting at next. Set grant and pitch to the winning job (1..3)
  and its note, and next to the index after the winner. Without a winner set
  both grant and pitch to 0, holding next. Grants are latched for one beat.
  Mid-beat edits and suspensions affect future decisions. Speaker enabled
  iff playing, pitch != 0 and quiet is off.
* b saves the entire current vector into the rewind slot. r restores the
  slot, preserving the slot. Time, external input queues and emitted sound are
  outside the snapshot. Unknown commands leave state unchanged.
