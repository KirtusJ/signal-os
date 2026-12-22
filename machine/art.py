"""Original 320 x 200 VGA ROM. Integer rasterizer, seven-row type, no fonts or assets required."""
from pathlib import Path
from random import Random
rng=Random(773)
pick=rng.randrange
colors='''0b1324 14223a 243652 445f79 91aec4 fff3d7 ff8565 60dfc4 f9ce6b
1c2a43 362b40 133b43 3a3640 101d32 486778 838ec4
192448 343969 52487a 745684 9b6287 be7189 da7d86 f08e84 ffa277 ffb673
ffd08a ffe99e fff6ca 785479 543f70 353661
2d4069 3c5078 506389 6c728f 987991 dd8784 f79d77 f8bb76 ffc682
1c2c52 1c365d 15223d 243056 101931 0d172a 362e4c d96253 c64f4c
fffaec fcd1b3 b77980 955577 587586 b8a5ac 243d57'''.split()
pal=bytes(int(c[i:i+2],16)//4 for c in colors for i in [0,2,4])
Path('out/pal.bin').write_bytes(pal.ljust(768,b'\0'))
glyphs={
'A':'0e11111f111111','B':'1e11111e11111e','C':'0f10101010100f','D':'1e11111111111e',
'E':'1f10101e10101f','F':'1f10101e101010','G':'0f10101711110f','H':'1111111f111111',
'I':'0e04040404040e','J':'0702020202120c','K':'11121418141211','L':'1010101010101f',
'M':'111b1515111111','N':'11191513111111','O':'0e11111111110e','P':'1e11111e101010',
'Q':'0e11111115120d','R':'1e11111e141211','S':'0f10100e01011e','T':'1f040404040404',
'U':'1111111111110e','V':'11111111110a04','W':'1111111515150a','X':'11110a040a1111',
'Y':'11110a04040404','Z':'1f01020408101f','0':'0e11131519110e','1':'040c040404040e',
'2':'0e11010204081f','3':'1e01010e01011e','4':'02060a121f0202','5':'1f10101e01011e',
'6':'0e10101e11110e','7':'1f010204080808','8':'0e11110e11110e','9':'0e11110f01010e',
'/':'01010204081010','-':'0000001f000000','.':'00000000000606',':':'00040400040400',
'>':'00100804081000','<':'00010204020100','+':'0004041f040400','[':'0e08080808080e',
']':'0e02020202020e','!':'04040404040004','*':'000a041f040a00','|':'04040404040404',
'=':'00001f001f0000','~':'00000815020000','?':'0e110102040004',
}
font=bytearray(1024)
for ch,s in glyphs.items():font[ord(ch)*8:ord(ch)*8+7]=bytes.fromhex(s)
Path('out/font.bin').write_bytes(font)
rom=bytearray(64000)
def box(x,y,w,h,c):
    a=max(x,0);b=min(320,x+w)
    if b<=a:return
    for j in range(max(0,y),min(200,y+h)):rom[320*j+a:320*j+b]=bytes([c])*(b-a)
def printat(x,y,s,c,scale=1,dx=6):
    for ch in s:
        for j,v in enumerate(font[8*ord(ch):8*ord(ch)+7]):
            for i in range(5):
                if v&(16>>i):box(x+i*scale,y+j*scale,scale,scale,c)
        x+=dx*scale
# Layered sunset. The left third stays dark enough to carry the masthead.
for y in range(49):
    for x in range(320):
        u=max(0,min(10*16, y*3+(x-125)//6-12))
        box(x,y,1,1,16+u//16+(u%16>(3,11,15,7)[x%2+2*(y%2)]))
for _ in range(70):
    x,y=pick(0,320),pick(0,30)
    if x>142 or y<6:box(x,y,1,1,pick(20,28))
for y in range(18,50):
    for x in range(175,211):
        if (x-192)**2+(y-35)**2<=15**2:box(x,y,1,1,28 if y<39 else 27)
for _ in range(23):
    x,y=pick(125,340),pick(5,43)
    for j in range(pick(1,4)):
        box(x+pick(-12,12),y+j,pick(6,46),1,min(26,19+y//6+j))
def coast(points,c,bottom):
    for (x,y),(a,b) in zip(points,points[1:]):
        for i in range(x,a):
            top=y+(b-y)*(i-x)//(a-x)+pick(2)
            box(i,top,1,bottom-top,c)
coast([(0,34),(54,39),(70,36),(102,44),(126,38),(156,46),(167,44),(180,49),(220,49),(275,35),(320,42)],29,50)
coast([(0,41),(28,36),(50,42),(75,41),(128,48),(152,47),(168,50),(260,46),(290,39),(320,41)],30,50)
for y in range(48,68):
    box(0,y,320,1,34-(y-48)//7)
    for i in range(42):
        x=pick(320)
        box(x,y,pick(1,10),1,pick(32,37) if abs(x-191)>23 else pick(36,40))
    for i in range(4):box(192+pick(-19,16),y,pick(2,13),1,pick(38,41))
def pine(x,y,h):
    box(x,y-h,1,h,45)
    for i in range(2,h):
        d=pick(max(1,i//4),max(2,i//3+1))
        box(x-d,y-h+i,2*d+1,1,45)
coast([(0,43),(22,45),(30,51),(52,53),(59,58),(72,59),(88,67),(125,68)],43,68)
coast([(0,49),(18,51),(28,57),(50,59),(60,65),(86,68)],46,68)
for x in range(1,36,4):pine(x,49+x//4,pick(6,14))
# Cliff, keeper's house, and striped light
coast([(210,68),(221,60),(232,59),(241,52),(249,53),(258,46),(271,45),(300,47),(320,39)],45,68)
coast([(228,68),(251,62),(266,54),(281,57),(300,52),(320,48)],46,68)
for x in range(296,321,4):pine(x,49-(x-296)//4,pick(9,25))
for x,y in [(224,60),(234,58),(243,52),(256,48),(267,45),(248,61)]:
    box(x,y,8,1,29);box(x-2,y+1,4,1,31)
for j in range(28):
    w=4+j//10
    box(262-w,18+j,w*2+1,1,45)
    box(262-w,18+j,w+2,1,[51,48,51,48][j//7])
    box(264,18+j,w-2,1,[52,49,52,49][j//7])
for y in (21,33,41):box(261,y,2,3,45)
box(255,16,15,2,45);box(257,10,11,6,45);box(258,11,9,4,27)
for x in [260,264]:box(x,10,1,6,47)
for i in range(5):box(262-i,5+i,2*i+1,1,45)
box(262,2,1,5,45);box(262,2,1,1,6)
box(271,38,19,9,47);box(272,38,6,8,51)
for i in range(5):box(274-i,34+i,13+2*i,1,45)
for x in (273,281,286):box(x,40,2,3,27)
# Sail and three distant terns
box(137,55,16,1,45);box(139,56,12,1,45);box(144,42,1,13,45)
for y in range(10):box(143-y//2,44+y,1+y//2,1,51);box(146,44+y,1+y//2,1,48)
for x,y in [(149,20),(158,17),(165,22)]:
    for k in range(-3,4):box(x+k,y+max(0,2-abs(k)),1,1,45)
printat(10,10,'BREAKWATER',16,2)
printat(10,9,'BREAKWATER',5,2)
box(8,27,119,11,16)
printat(11,29,'EMPEROR / SIGNAL OS',5)
box(0,68,320,16,1)
box(0,84,320,1,2)
box(0,154,320,1,2)
box(0,155,320,45,13)
for y,a,b,c,d,e,f in [(161,'1-3','VOICE','A/D','MOVE','W/S','PITCH'),(174,'X','REST','M','SLEEP','L','LENGTH'),(187,'B/R','SAVE/LOAD','N','STEP','V','SCOPE')]:
    for x,key,label in [(10,a,b),(121,c,d),(220,e,f)]:
        printat(x,y,key,7);printat(x+6*(len(key)+1),y,label,5)
Path('out/sky.bin').write_bytes(rom)
