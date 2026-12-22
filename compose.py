"""Authoring tool. Emit canonical FT01 source and a straight-line patch panel.
Only the emitted objects are needed to build a guest. No Python in the target."""
from pathlib import Path
import json
OUT=Path('score')
OUT.mkdir(exist_ok=True)
nodes=[]
def policy(name, fn, size=8):
    data=bytearray(b'FT01')+bytes([size-1])
    for q in range(size):
        prev=None
        for b in range(256):
            a=fn(q,b)
            n,e=a if isinstance(a,tuple) else (a,0)
            assert 0<=n<size and e in (0,1),(name,q,b,a)
            if (n,e)==prev: data[-3]=b
            else: data.extend([b,n,e])
            prev=n,e
    (OUT/(name+'.ft01')).write_bytes(data)

# A node receives a 3-bit seed and a byte. A single-byte traversal returns
# its new state and a one-bit pulse. Edges are addresses, never branches.
def node(op,seed,byte):
    dest=128+2*len(nodes)
    nodes.append([op,seed,byte,dest])
    return dest
def pulse(op,seed,byte): return node(op,seed,byte)+1
def c(n): return 1+n
key=0
bank=16
saved=bank+43
def choose(test,yes,no):
    return node('union',node('pass',yes,test),node('block',no,test))
def either(*a):
    x,*tail=a
    for y in tail: x=node('union',x,y)
    return x
def yes(a,b):return node('pass',a,b)
def eq(a,b):return pulse('same',a,b)

policy('union',lambda q,b:q|(b&7))
policy('pass',lambda q,b:q if b else 0)
policy('block',lambda q,b:0 if b else q)
policy('same',lambda q,b:(q,q==b))
policy('focus',lambda q,b:(q+1)%3 if b==9 else b-49 if b in range(49,52) else q)
policy('cursor',lambda q,b:(q+(b==100)-(b==97))%8)
policy('pitch',lambda q,b:0 if b==120 else (q+(b==119)-(b==115))%8)
policy('length',lambda q,b:2 if q==7 else q+1)
# One state per action. Count the matching command in the one-byte slice.
for name,letters in [('console',' nmblrt@'),('desk','qvwsxadb')]:
    policy(name,lambda q,b:(q,b==ord(letters[q])))
def cmd(x):
    for op,keys in [('console',' nmblrt@'),('desk','qvwsxadb')]:
        if x in keys:return pulse(op,c(keys.index(x)),key)
    raise ValueError(x)
policy('switch',lambda q,b:q^(b==1))
policy('advance',lambda q,b:0 if q>=b else (q+1)&7)
policy('deadline',lambda q,b:(0,1) if q+1>=b else (min(7,q+1),0))
policy('request',lambda q,b:(q,b!=0))
# Rotate the first eligible job after a grant. A silence keeps priority.
def winner(q,b):
    if b>7: return 0,0
    for k in range(3):
        i=(q+k)%3
        if b&(1<<i): return i+1,1
    return 0,0
policy('grant',winner)
policy('rotate',lambda q,b:b%3 if 1<=b<=3 else q)

focus,cursor,playing,period,elapsed,turn,grant,pitch,quiet,view=range(bank,bank+10)
toggle,manual,mute,store,length,restore,speed,tick=[cmd(k) for k in ' nmblrt@']
run=node('switch',playing,toggle)
clock=node('deadline',elapsed,period)
timed=yes(playing,tick)
step=either(manual,yes(timed,clock+1))
arb=either(step,yes(run,toggle))
dt=node('block',choose(timed,clock,elapsed),either(toggle,manual,speed))
result=[node('focus',focus,key), node('cursor',cursor,key),run,
        choose(speed,node('length',period,c(0)),period),dt]
jobs=[]
notes=[]
requests=[]
for i in range(3):
    ptr=bank+10+11*i
    awake,limit,phase=range(ptr,ptr+3)
    selected=eq(c(i),focus)
    resize=yes(selected,length)
    advance=yes(awake,step)
    pos=node('block',choose(advance,node('advance',phase,limit),phase),resize)
    jobs.extend([node('switch',awake,yes(mute,selected)),
                 choose(resize,node('length',limit,c(0)),limit),pos])
    cells=[]
    for j in range(8):
        old=ptr+3+j
        edit=yes(selected,eq(c(j),cursor))
        jobs.append(choose(edit,node('pitch',old,key),old))
        cells.append(yes(old,eq(c(j),pos)))
    note=either(*cells)
    notes.append(note)
    requests.append(yes(c(1<<i),yes(awake,pulse('request',c(0),note))))
ready=either(*requests)
new=node('grant',turn,ready)
note=either(*(yes(n,eq(new,c(i+1))) for i,n in enumerate(notes)))
result.extend([choose(arb,node('rotate',turn,new),turn),
               choose(arb,new,grant),choose(arb,note,pitch),
               node('switch',quiet,cmd('q')),node('switch',view,cmd('v'))])
result.extend(jobs)
assert len(result)==43
# Simultaneous commit via separate destination vector. Slot never aliases live.
live=[choose(restore,saved+i,v) for i,v in enumerate(result)]
slot=[choose(store,bank+i,saved+i) for i in range(43)]
speaker=node('block',yes(live[7],live[2]),live[8])
state=[0,0,0,5,0,0,0,0,0,0]
for j,s in enumerate(['10305070','05030602','30201000']):
    state += [1,[7,6,4][j],0,*map(int,s)]
panel=dict(version=1,initial=state,nodes=nodes,outputs=live+slot+[speaker])
(OUT/'network.json').write_text(json.dumps(panel,indent=1)+'\n')
print(len(nodes),'native calls per logical instant')

# EF01 System V source. Each literal group is one Emperor rule. x = r8,
# q = r10, z = r11. Scratch must be initialized before SET. Zero pulses
# in a transform use XOR and ADD. Do not assemble these from another ISA.
def ef(name,body):
    body=bytes.fromhex(body)
    disp=13+len(body)
    assert disp<=127
    image=(bytes.fromhex('4889f9 440fb6d2 89f2 31c0 4531c9 4139d1 73')+
           bytes([disp])+bytes.fromhex('460fb60409')+body+
           bytes.fromhex('41ffc1 4139d1 72')+bytes([256-disp])+
           bytes.fromhex('49c1e220 4c09d0 c3'))
    (OUT/(name+'.ef01')).write_bytes(image)
zero=' 4531c0 4401c0'
# clamp input then union with q
ef('union','4180e007 4509c2'+zero)
# compare x,0, make a mask by negation of SETNE or SETE, AND q
ef('pass', '4180f800 410f95c0 41f6d8 4521c2'+zero)
ef('block','4180f800 410f94c0 41f6d8 4521c2'+zero)
# Preserve q, report predicate through the event counter
ef('same','4539c2 410f94c0 4401c0')
ef('request','4180f800 410f95c0 4401c0')
ef('switch','4180f801 410f94c0 4531c2'+zero)
# q' = (q+1)&7 if q<x. -(~q) is the modular successor.
ef('advance','4539c2 410f92c0 41f6d8 4180f2ff 41f6da 4180e207 4521c2'+zero)
# Successor on the ring, except that wrapping selects 2.
ef('length','4180fa07 410f94c0 41f6d8 4180e002 4180f2ff 41f6da 4180e207 4509c2'+zero)
# Device admission. Drain E0 plus its payload, or E1 plus five bytes.
# State counts remaining discarded bytes. Break codes never post an event.
def keyboard(q,b):
    if q: return q-1,0
    if b in (224,225): return (1 if b==224 else 5),0
    return 0,b in (2,3,4,15,16,17,19,20,30,31,32,38,45,47,48,49,50,57)
policy('keyboard',keyboard)
