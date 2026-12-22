"""Exercise the shipping image through QEMU monitor inputs. No COM1 devices."""
from pathlib import Path
from subprocess import Popen,PIPE
from time import monotonic,sleep
import json,wave,os,hashlib,re,struct
from oracle import Station
ROOT=Path(__file__).resolve().parents[1]
os.chdir(ROOT)
D=ROOT/'out'
IMAGE=D/'breakwater.img'
if not __debug__: raise SystemExit('tests require assertions')
class PC:
    def __init__(self,record=True):
        self.trace=D/'live.e9'
        self.trace.write_bytes(b'')
        audio=['-audiodev','wav,id=spk,path=out/sound.wav','-machine','pc,pcspk-audiodev=spk'] if record else ['-machine','pc']
        self.proc=Popen([os.environ.get('QEMU','qemu-system-x86_64'),*audio,
            '-drive',f'file={IMAGE},format=raw,if=ide','-snapshot','-display','none','-no-reboot',
            '-accel','tcg','-serial','none','-monitor','none','-qmp','stdio',
            '-debugcon','file:out/live.e9'],stdin=PIPE,stdout=PIPE)
        assert 'QMP' in json.loads(self.proc.stdout.readline())
        self.cmd('qmp_capabilities')
        start=monotonic()
        while self.trace.stat().st_size<90:
            if self.proc.poll() is not None or monotonic()-start>7:
                self.close()
                raise RuntimeError('no guest heartbeat')
            sleep(.01)
    def cmd(self,name,**args):
        self.proc.stdin.write((json.dumps(dict(execute=name,arguments=args))+'\n').encode())
        self.proc.stdin.flush()
        while True:
            data=json.loads(self.proc.stdout.readline())
            if 'error' in data: raise RuntimeError(data)
            if 'return' in data:return data['return']
    def key(self,k):
        self.cmd('send-key',keys=[dict(type='qcode',data={' ':'spc','\t':'tab'}.get(k,k))],**{'hold-time':35})
    def shot(self,name):
        self.cmd('screendump',filename=str(D/(name+'.ppm')))
    def close(self):
        if self.proc.poll() is None:
            try:self.cmd('quit')
            finally:self.proc.wait(timeout=4)

def frames(raw):
    assert raw[0]==252
    s=Station()
    for a in range(1,len(raw)-88,89):
        frame=raw[a:a+89]
        assert frame[0]==251
        char=chr(frame[1]);v=s.step(char)
        out=v[7] if v[2] and not v[8] else 0
        assert frame[2:]==v+s.slot+bytes([out]),(a,char,frame,v)
        yield char

def verify_sound():
    with wave.open(str(D/'sound.wav')) as f:
        rate=f.getframerate(); channels=f.getnchannels()
        assert f.getsampwidth()==2
        samples=[i[0] for i in struct.iter_unpack('<h',f.readframes(f.getnframes()))][::channels]
    # First two beat windows, avoiding the attack and release. Count rising edges.
    for t,hz in [(0.04,262),(0.25,440)]:
        v=samples[int(rate*t):int(rate*(t+.12))]
        assert len(v)>=rate*.11 and max(v)-min(v)>100
        rises=[i for i in range(1,len(v)) if v[i-1]<0<=v[i]]
        assert len(rises)>=10
        found=rate*(len(rises)-1)/(rises[-1]-rises[0])
        print(f'PC speaker target {hz} Hz, observed {found:.1f} Hz')
        assert abs(found-hz)<12

def main():
    blob=IMAGE.read_bytes()
    print('Disk',hashlib.sha256(blob).hexdigest())
    p=PC()
    keys=' 123\tadwsxmlntqvbr'
    try:
        p.shot('home');p.key(' ');sleep(1.7)
        p.shot('score')
        for k in keys[1:]:
            p.key(k);sleep(.14)
            if k=='v':p.shot('scope')
        sleep(.14)
        p.cmd('stop')
        regs=p.cmd('human-monitor-command',**{'command-line':'info registers'})
        (D/'registers.txt').write_text(regs)
        print(*[l for l in regs.splitlines() if l.startswith(('CS =','EFER','CR0'))],sep='\n')
        assert 'CS64' in regs
        for name,mask in [('EFER',0x500),('CR0',0x80010001),('CR4',32)]:
            assert int(re.search(name+r'=([0-9A-Fa-f]+)',regs)[1],16)&mask==mask
        p.cmd('pmemsave',val=65536,size=196608,filename=str(D/'resident.bin'))
        assert (D/'resident.bin').read_bytes()==blob[512:512+196608]
        print('All 196608 loaded bytes equal disk extent')
    finally:p.close()
    seq=''.join(frames(p.trace.read_bytes()))
    assert seq.replace('@','')==keys,repr(seq)
    assert seq.count('@')>50
    print('PS/2 commands and hardware timer wakeups matched reference:',repr(seq))
    verify_sound()
if __name__=='__main__':main()
