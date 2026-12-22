"""Change an arbitration *policy* in a disposable copy. Never change x86 code."""
import os,sys,json,shutil,subprocess,tempfile
from pathlib import Path
from guest import GuestError,run_case,ROOT
os.chdir(ROOT); sys.path.insert(0,str(ROOT))
from build import D,S,derive,digest
if not __debug__:raise SystemExit('require assertions')
raw=(D/'breakwater.img').read_bytes()
layout=json.loads((D/'layout.json').read_text())
def disk(name):
    a,n,h=layout[name];start=a-65536+512
    b=raw[start:start+n]
    assert digest(b)==h
    return b
def recode(data):
    raw=bytearray(b'FT01\x07')
    for q in range(8):
        for x in range(256):
            v=data[8*x+q]
            if x==255 or data[8*(x+1)+q]!=v:
                raw.extend((x,(v>>3)&7,v>>6))
    return raw
with tempfile.TemporaryDirectory() as temp:
    t=Path(temp)
    checker=ROOT/'receivers/check'
    assert bytes(recode(disk('grant')))==(S/'grant.ft01').read_bytes()
    code=t/'loop'
    code.write_bytes(disk('p64f'))
    rows=bytearray(disk('grant'))
    # At boot, Cape and Buoy both request. Give Buoy improper priority.
    assert rows[8*5]==72
    rows[8*5]=88
    rowfile=t/'rows';rowfile.write_bytes(rows)
    bad=subprocess.run([checker,S/'grant.ft01',code,rowfile],capture_output=True)
    print('Grant change against original policy:',bad.stderr.decode().strip())
    assert bad.returncode and b'Mismatch' in bad.stderr
    replacement=t/'grant.ft01'; replacement.write_bytes(recode(rows))
    assert derive(replacement.read_bytes())==rows
    print('Matching changed policy and rows:',flush=True)
    subprocess.run([checker,replacement,code,rowfile],check=True)
    start=layout['grant'][0]-65536+512
    mutant=raw[:start]+rows+raw[start+len(rows):]
    assert sum(a!=b for a,b in zip(mutant,raw))==1
    image=t/'challenge.img';image.write_bytes(mutant)
    print('Original',digest(raw),'\nVariant ',digest(mutant))
    try:
        run_case(os.environ.get('QEMU','qemu-system-x86_64'),image,' ')
    except GuestError as e:
        assert 'state.grant expected 1, got 3' in str(e),e
        print('Negative control caught by the unchanged oracle on Space:',e)
    else: raise AssertionError('misrouted first grant escaped')
