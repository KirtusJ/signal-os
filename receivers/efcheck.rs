// EF01, System V only, eight states with the identity map.
#![forbid(unsafe_code)]
use emperor_fold::{check as typecheck, Abi as E};
use splendida::fold::{check as attest, Abi as S, Table};
use std::{env, fs::File, io::Read, path::Path, process::ExitCode};

const ID: &[u8; 14] = b"SF01\x01\x07\x00\x01\x02\x03\x04\x05\x06\x07";

fn file(path: &Path, limit: usize) -> Result<Vec<u8>, String> {
    let mut v = Vec::new();
    File::open(path).and_then(|f| f.take((limit + 1) as u64).read_to_end(&mut v))
        .map_err(|e| format!("{}: {e}", path.display()))?;
    if v.len() > limit { return Err(format!("{}: over {limit} bytes", path.display())); }
    Ok(v)
}

fn verify(policy: &[u8], image: &[u8]) -> Result<(), String> {
    let e = typecheck(E::SystemV, image);
    let s = attest(S::SystemV, image, policy, ID);
    let (Ok(typed), Ok(_receipt)) = (&e, &s) else {
        return Err(format!("Emperor={:?} Splendida={:?} (None means no error)", e.err(), s.err()));
    };
    let table = Table::parse(policy).map_err(|e| format!("{e:?}"))?;
    if table.states() != 8 { return Err("eight states required".to_owned()); }
    for q in 0u8..8 {
        for b in 0u8..=255 {
            let t = table.step(q, b).unwrap();
            if typed.step(q, b) != (t.next, t.event) {
                return Err(format!("model mismatch at state {q} byte {b}"));
            }
        }
    }
    Ok(())
}

fn run() -> Result<(), String> {
    let args: Vec<_> = env::args_os().skip(1).collect();
    let [policy_path, image_path] = args.as_slice() else {
        return Err("usage: efcheck POLICY.ft01 IMAGE.bin".into());
    };
    let policy = file(policy_path.as_ref(), 5 + 8 * 3 * 256)?;
    let image = file(image_path.as_ref(), emperor_fold::MAX_IMAGE)?;
    verify(&policy, &image)?;
    println!("EF01 SysV: Emperor + Splendida OK, 8 states, 2048 transitions, identity SF01");
    Ok(())
}

fn main() -> ExitCode {
    match run() {
        Ok(()) => ExitCode::SUCCESS,
        Err(e) => { eprintln!("{e}"); ExitCode::FAILURE }
    }
}

#[test]
fn controls() {
    // Preserve the input state and count bytes <= 127. Only state 0 is
    // reachable from the initial state, so the last row is a useful control.
    let mut image = [
        0x48,0x89,0xf9,0x44,0x0f,0xb6,0xd2,0x89,0xf2,
        0x31,0xc0,0x45,0x31,0xc9,0x41,0x39,0xd1,0x73,0x18,
        0x46,0x0f,0xb6,0x04,0x09,
        0x41,0x80,0xf8,0x7f,0x41,0x0f,0x96,0xc0,0x44,0x01,0xc0,
        0x41,0xff,0xc1,0x41,0x39,0xd1,0x72,0xe8,
        0x49,0xc1,0xe2,0x20,0x4c,0x09,0xd0,0xc3,
    ];
    let mut ft = b"FT01\x07".to_vec();
    for q in 0..8u8 { ft.extend([127, q, 1, 255, q, 0]); }
    verify(&ft, &image).unwrap();
    image[30] = 0x92; // SETBE to SETB
    assert_eq!(typecheck(E::SystemV, &image).unwrap().step(0, 127), (0, false));
    assert!(matches!(attest(S::SystemV, &image, &ft, ID),
                     Err(splendida::fold::Error::Step {state: 0, byte: 127, ..})));
    assert!(verify(&ft, &image).is_err());
    image[30] = 0x96;
    ft[51] = 6; // Different successor on the last run of state 7
    assert!(matches!(attest(S::SystemV, &image, &ft, ID),
                     Err(splendida::fold::Error::Step {state: 7, byte: 128, ..})));
    assert!(verify(&ft, &image).is_err());
    ft[51] = 7;
    image[18] ^= 1; // Misdirected forward branch
    assert!(typecheck(E::SystemV, &image).is_err());
    assert!(matches!(attest(S::SystemV, &image, &ft, ID),
                     Err(splendida::fold::Error::Code)));
    assert!(verify(&ft, &image).is_err());
}
