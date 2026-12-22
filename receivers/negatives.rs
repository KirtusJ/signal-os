// Structural, semantic and malformed-policy negative controls, no code execution.
#![forbid(unsafe_code)]
use emperor_fold::{packed::{check_fenced as typecheck, Layout as E}, Abi as EA};
use splendida::{packed::{check_fenced as attest, Layout as S, Error}, fold::Abi as SA};
const IMAGE: &[u8] = include_bytes!("p64f.bin");

fn main() {
    // A maximal table with every state and byte represented by its own FT01 run.
    let mut ft = b"FT01\x07".to_vec();
    let mut rows = [0u8; 2048];
    for state in 0..8u8 {
        for byte in 0..=255u8 {
            let q = state.wrapping_add(byte) & 7;
            let e = u8::from(state ^ byte == 10);
            ft.extend([byte, q, e]);
            rows[8 * usize::from(byte) + usize::from(state)] = (q << 3) | (e << 6);
        }
    }
    typecheck(E::P64, EA::SystemV, IMAGE, &rows).unwrap();
    attest(S::P64, SA::SystemV, &ft, IMAGE, &rows).unwrap();
    let mut changed = IMAGE.to_vec();
    for bit in 0..8 * IMAGE.len() {
        changed[bit / 8] ^= 1 << (bit % 8);
        assert!(typecheck(E::P64, EA::SystemV, &changed, &rows).is_err());
        assert!(matches!(attest(S::P64, SA::SystemV, &ft, &changed, &rows), Err(Error::Code)));
        changed[bit / 8] ^= 1 << (bit % 8);
    }
    let (mut reserved, mut meaning) = (0, 0);
    for bit in 0..8 * rows.len() {
        rows[bit / 8] ^= 1 << (bit % 8);
        let typed = typecheck(E::P64, EA::SystemV, IMAGE, &rows);
        let result = attest(S::P64, SA::SystemV, &ft, IMAGE, &rows);
        if (3..=6).contains(&(bit % 8)) {
            assert!(typed.is_ok());
            assert!(matches!(result, Err(Error::Mismatch { .. })));
            meaning += 1;
        } else {
            assert!(typed.is_err());
            assert!(matches!(result, Err(Error::Reserved { .. })));
            reserved += 1;
        }
        rows[bit / 8] ^= 1 << (bit % 8);
    }
    println!("{} code and {reserved} reserved-bit flips rejected by both", 8 * IMAGE.len());
    println!("{meaning} meaning changes remained typed and failed Splendida");
    let mut zero = [0u8; 2048];
    let one = b"FT01\0\xff\0\0";
    attest(S::P64, SA::SystemV, one, IMAGE, &zero).unwrap();
    let invalid: &[&[u8]] = &[
        b"XT01\0\xff\0\0", b"FT01\0\xff\0", b"FT01\0\xff\0\0\0",
        b"FT01\0\xff\x01\0", b"FT01\0\xff\0\x02", b"FT01\0\x01\0\0\xff\0\0",
        b"FT01\0\xfe\0\0", b"FT01\x08\xff\0\0",
    ];
    for bad in invalid {
        assert!(matches!(attest(S::P64, SA::SystemV, bad, IMAGE, &zero),
                         Err(Error::Policy | Error::TooManyStates)));
    }
    zero[7] = 64;
    assert!(matches!(attest(S::P64, SA::SystemV, one, IMAGE, &zero), Err(Error::Unused { .. })));
    println!("{} malformed / oversized policies and one nonzero unused lane rejected", invalid.len());
    // A coordinated specification change must pass. Review application intent separately.
    let changed_ft = b"FT01\0\xff\0\x01";
    zero.fill(0);
    for row in zero.chunks_exact_mut(8) { row[0] = 64; }
    assert!(attest(S::P64, SA::SystemV, one, IMAGE, &zero).is_err());
    attest(S::P64, SA::SystemV, changed_ft, IMAGE, &zero).unwrap();
    println!("Matched replacement of policy and rows accepted as expected");
}
