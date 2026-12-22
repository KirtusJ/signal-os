"""Offline linker and structural checks for the fixed Breakwater machine."""
import hashlib, json, os, struct, subprocess, sys
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
if not __debug__: raise SystemExit('run without Python -O')
D=Path('out');D.mkdir(exist_ok=True)
S=Path('score')
base=0x14000
def run(*a):
    subprocess.run(a,check=True)
def digest(b):return hashlib.sha256(b).hexdigest()
def derive(raw):
    assert raw[:5]==b'FT01\x07'
    buf=bytearray(2048); q=x=0
    for i in range(5,len(raw),3):
        end,t,e=raw[i:i+3]
        assert q<8 and x<=end and t<8 and e<2
        for b in range(x,end+1): buf[b*8+q]=8*t+64*e
        if end==255: x=0;q+=1
        else:x=end+1
    assert q==8 and x==0
    return bytes(buf)
def link():
    config=json.loads((S/'network.json').read_text())
    assert config['version']==1
    program=bytearray(); layout={}
    def put(name,data):
        addr=base+len(program)
        layout[name]=[addr,len(data),digest(data)]
        program.extend(data)
        return addr
    loop=put('p64f',Path('receivers/p64f.bin').read_bytes())
    code={}; count=0;efcount=0
    for src in sorted(S.glob('*.ft01')):
        name=src.stem; ef=src.with_suffix('.ef01')
        if ef.exists():
            code[name]=(put(name,ef.read_bytes()),0)
        else:
            code[name]=(loop,put(name,derive(src.read_bytes())))
    values=config['initial']
    assert len(values)==43 and all(0<=x<8 for x in values)
    init=put('init',bytes(values*2))
    # Constants and live state are initialized prior to evaluation.
    legal=set(range(9))|set(range(16,102)); stream=bytearray(); used={'keyboard'}
    for op,q,x,out in config['nodes']:
        assert q!=0 and q in legal and x in legal
        assert out==128+2*count and out+1<4096
        legal.update([out,out+1]); used.add(op)
        addr,row=code[op];efcount+=int(row==0)
        stream+=struct.pack('<IIHHHH',addr,row,q,x,out,0);count+=1
    assert used==set(code)
    panel=put('network',stream)
    pins=config['outputs']
    assert len(pins)==87 and all(i in legal and i>=128 for i in pins)
    outputs=put('outputs',struct.pack('<87H',*pins))
    assert len(program)<=0x10000
    (D/'program.bin').write_bytes(program)
    (D/'layout.json').write_text(json.dumps(layout,indent=2)+'\n')
    (D/'panel.inc').write_text(f"""
%define INITIAL {init}
%define CALLS {panel}
%define PINS {outputs}
%define P64F {loop}
%define KEYS {code['keyboard'][1]}
%define NCALLS {count}
""")
    print(f'{count} calls / event ({efcount} EF01 and {count-efcount} P64F), plus keyboard admission')
    return layout
def audit(image,layout):
    assert len(image)==1048576 and image[510:512]==b'\x55\xaa'
    for name,(addr,n,sha) in layout.items():
        off=512+addr-0x10000
        data=image[off:off+n]
        assert digest(data)==sha,name
        (D/(name+'.disk')).write_bytes(data)
    for src in sorted(S.glob('*.ft01')):
        data=D/(src.stem+'.disk')
        print(src.stem,flush=True,end='  ')
        if src.with_suffix('.ef01').exists():run('receivers/efcheck',src,data)
        else:run('receivers/check',src,D/'p64f.disk',data)
if __name__=='__main__':
    run('receivers/build','--test')
    layout=link()
    run(sys.executable,'machine/art.py')
    for name in ['boot','station']:
        run('nasm','-Werror','-f','bin','machine/'+name+'.asm','-o',D/(name+'.bin'),'-l',D/(name+'.lst'))
    boot=(D/'boot.bin').read_bytes()
    kernel=(D/'station.bin').read_bytes()
    assert len(boot)==512 and len(kernel)<=196608
    image=(boot+kernel).ljust(1048576,b'\0')
    audit(image,layout)
    (D/'breakwater.img').write_bytes(image)
    print('payload',len(kernel),'bytes. Disk sha256',digest(image))
