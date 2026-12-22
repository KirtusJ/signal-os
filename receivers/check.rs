// A host-side adapter only. Neither checker receives executable memory.
#![forbid(unsafe_code)]
use emperor_fold::packed::{check_fenced as typecheck, Layout as E, State};
use splendida::packed::{check_fenced as attest, Layout as S};
use std::{env, fs::File, io::Read, path::Path, process::ExitCode};

fn file(path: &Path, limit: usize) -> Result<Vec<u8>,String> {
    let mut v = Vec::new();
    File::open(path).and_then(|f| f.take((limit + 1) as u64).read_to_end(&mut v))
        .map_err(|e| format!("{}: {e}",path.display()))?;
    if v.len() > limit { return Err(format!("{}: over {limit} bytes",path.display())); }
    Ok(v)
}

fn verify() -> Result<(),String> {
    let args: Vec<_> = env::args_os().skip(1).collect();
    let [policy_path, image_path, rows_path] = args.as_slice() else {
        return Err("usage: check POLICY.ft01 IMAGE.bin ROWS.bin".into());
    };
    let policy = file(policy_path.as_ref(), splendida::packed::MAX_POLICY)?;
    let image = file(image_path.as_ref(), emperor_fold::packed::MAX_FENCED)?;
    let rows = file(rows_path.as_ref(), E::P64.bytes())?;
    // Obtain both dispositions even if the first refuses.
    let e = typecheck(E::P64, emperor_fold::Abi::SystemV, &image, &rows);
    let s = attest(S::P64, splendida::fold::Abi::SystemV, &policy, &image, &rows);
    let (Ok(typed), Ok(_receipt)) = (&e, &s) else {
        return Err(format!("Emperor={:?} Splendida={:?} (None means no error)", e.err(), s.err()));
    };
    let table = splendida::fold::Table::parse(&policy).map_err(|e|format!("{e:?}"))?;
    for q in 0..table.states() as u8 {
        for b in 0u8..=255 {
            let (next,emit) = typed.step(State::new(q).unwrap(), b);
            let t = table.step(q,b).unwrap();
            if (next.value(),emit) != (t.next,t.event) {
                return Err(format!("model mismatch at state {q} byte {b}"));
            }
        }
    }
    println!("P64F SysV: Emperor + Splendida OK, {} states, {} transitions",table.states(),table.states()*256);
    Ok(())
}

fn main() -> ExitCode {
    match verify() {
        Ok(()) => ExitCode::SUCCESS,
        Err(e) => {eprintln!("{e}"); ExitCode::FAILURE}
    }
}
