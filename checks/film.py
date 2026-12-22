"""Capture one live keyboard performance. Requires FFmpeg with libx264."""
from live import PC,IMAGE,D,sleep,monotonic,hashlib,frames
from subprocess import run
import wave
(D/'film').mkdir(exist_ok=True)
commands={
  0.9:'l',1.4:'d',1.7:'w',1.97:'w',2.45:' ',
  4.6:'b',5.6:'2',6.15:'w',6.55:'t',6.9:'t',7.25:'t',
  8.45:'3',9.1:'m',10.1:'v',13.45:'r',16.05:' '
}
print('Image',hashlib.sha256(IMAGE.read_bytes()).hexdigest())
# The three-step CAPE phrase stays nonempty to keep the WAV stream running.
p=PC()
schedule=list(commands.items())
fps=15
length=18
start=monotonic()
try:
    for i in range(fps*length):
        sleep(max(0,start+i/fps-monotonic()))
        while schedule and i/fps>=schedule[0][0]:
            _,key=schedule.pop(0);p.key(key)
        p.shot('film/%04d'%i)
finally:p.close()
seq=''.join(frames(p.trace.read_bytes()))
print(repr(seq))
assert seq.replace('@','')==''.join(commands.values())
with wave.open('out/sound.wav') as w:
    duration=w.getnframes()/w.getframerate()
print('QEMU WAV seconds',duration)
assert abs(duration-13.6)<.5
run(['ffmpeg','-loglevel','error','-y','-framerate',str(fps),'-i','out/film/%04d.ppm',
     '-i','out/sound.wav','-af','volume=0.09,afade=t=in:d=0.025,afade=t=out:st=%.3f:d=0.05,adelay=2500:all=1,apad'%(duration-.05),
     '-vf','scale=1280:800:flags=neighbor,setsar=1','-c:v','libx264','-pix_fmt','yuv420p',
     '-crf','13','-c:a','aac','-b:a','160k','-movflags','+faststart','-t',str(length),'out/Breakwater.mp4'],check=True)
