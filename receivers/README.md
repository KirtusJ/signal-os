# Independent P64F and EF01 receivers

The two Rust receivers run on the build host. They treat the submitted files as data. They never install or execute a submitted program.

## Offline use

Use Linux with a recent stable Rust toolchain (1.88 or newer for `slice::as_chunks`), a linker, POSIX shell, sed, and GNU coreutils. This run used rustc 1.100.1. No Cargo registry or network is needed.

```sh
./receivers/build --test
./receivers/check POLICY.ft01 IMAGE.bin ROWS.bin
./receivers/efcheck POLICY.ft01 IMAGE.bin
```

Run these from the project root with actual file paths. The build validates the bundled upstream snapshots and fixed image against the local digest list. Both commands build if needed and otherwise reuse executables in `.build/`. Rebuild explicitly after source changes. Set `RUSTC` to an absolute compiler path if necessary.

## Packed traversal

The `check` command selects **P64F, System V** unconditionally. Emperor verifies the exact code, row size and reserved fields. Splendida checks its own image grammar, parses the canonical FT01 policy, checks all transitions and requires zero padding. Both receivers examine the same byte buffers. The adapter additionally compares Emperor's `step` with Splendida's table for each state and input. Every reported failure has a nonzero exit status.

The policy has one through eight states. Each input byte selects one eight-byte row. Lane q holds `(next << 3) | (event << 6)`. The caller must supply an initial state within the policy. The fixed instruction image takes a pointer in RDI, a u32 length in ESI, the state in DL and the rows pointer in RCX. RAX contains the final state in the upper 32 bits and event count in the lower 32 bits.

## Variable instruction sequences

The `efcheck` command selects **EF01, System V** and supplies the identity certificate `53 46 30 31 01 07 00 01 02 03 04 05 06 07`. This adapter requires eight states. The input pointer, length and state use the same registers as the packed traversal. EF01 has no row pointer. Emperor checks the envelope, body typing, control flow and single bit emission. Splendida independently decodes the image, parses the policy, checks the certificate and compares every successor and event with the specified transitions. The adapter also compares all 2,048 Emperor model steps with the policy, including all unreachable states. It rejects any mismatch.

## Provenance

The following files are exact upstream snapshots. They retain Kirtus Justus's MIT notices in the two subdirectories. Git blob identities were compared when fetched. The digest list is suitable for detecting accidental changes and does not authenticate a replacement bundle.

| Local file | Original path under pinned revision |
| --- | --- |
| [Emperor](https://github.com/KirtusJ/Emperor/tree/50ef175521ceeeabffe3d08025fc4ced9caf1728) | `50ef175521ceeeabffe3d08025fc4ced9caf1728` |
| Emperor/packed.rs | languages/x86-64/fold/src/packed.rs |
| Emperor/lib.rs | languages/x86-64/fold/src/lib.rs |
| Emperor/body.rs | languages/x86-64/fold/src/body.rs |
| Emperor/envelope.rs | languages/x86-64/fold/src/envelope.rs |
| [Splendida](https://github.com/KirtusJ/Splendida/tree/bb5a3b0bcb70692c9f97ce25a8a306aa4b28ff4b) | `bb5a3b0bcb70692c9f97ce25a8a306aa4b28ff4b` |
| Splendida/packed.rs | src/packed.rs |
| Splendida/mod.rs | src/fold/mod.rs |
| Splendida/table.rs | src/fold/table.rs |
| Splendida/native.rs | src/fold/native.rs |
| Splendida/er.rs | src/fold/native/er.rs |

The build uses the complete packed modules, EF01 decoders and Splendida table parser. It omits unrelated module declarations in Emperor's lib.rs and unrelated module declarations and search exports in Splendida's mod.rs (lines 7–13 and 16). Splendida's native.rs requires er.rs at build time. The EF01 adapter never selects ER01. The two adapters and negative controls are local. Neither upstream repository's full test suite is included.

The 66-byte `p64f.bin` was constructed from Emperor's SYS, OCTETS and PACK constants in packed.rs using the insertions and relative branch adjustments specified by its `check_fenced` function. LFENCE precedes the input load on both first entry and loop continuation.

## What the negative controls establish

For P64F the `--test` option tests a separate eight-state, 256-runs-per-state fixture. It flips each code bit and each row bit individually. Both checkers must reject all 528 code changes and 8,192 reserved-bit changes. The other 8,192 row changes are structurally valid but must fail Splendida's policy comparison. The controls also cover malformed policies, too many states and nonzero unused lanes.

For EF01 a control counts bytes ≤127 while leaving the state unchanged. Replacing SETBE with SETB is type-correct, but Splendida locates the wrong event at state 0, byte 127. Changing a policy successor in state 7 fails at byte 128 even though that state is unreachable from state 0. Flipping a loop-boundary displacement bit fails both checks.

A coordinated replacement of policy and rows passes. The receiver establishes agreement with a selected specification. It cannot decide whether the specification meets the operator's intent. The tests do not establish correct linking, pointer validity, caller behavior, processor correspondence, speculative isolation or any general property of the rest of the operating system.
