"""Assemble a 16:9 pilot from 104 locally recorded lines and an original score."""
from atlas import *
from look import scenes
import os, subprocess as sp, wave, re
RATE=24000
FPS=12
SPF=RATE//FPS

def run(*args):
    sp.run(args,check=True)
def sound(a,cut,n,i):
    # Sustained low strings, soft fifths and decaying glass notes.
    t=np.arange(n)/RATE
    f=[73.416,87.307,65.406,98.0,73.416,55.0,65.406,73.416][i//4%8]
    env=np.minimum(1,np.minimum(t,t[-1]-t)*1.4).clip(0,1)
    tau=2*np.pi*t
    pad=np.sin(tau*f)+.45*np.sin(tau*f*1.5+.1*np.sin(tau*.18))+.25*np.sin(tau*f*3.003)
    mix=.009*pad*env
    for j in range(3):
        u=t-(.08+j*3.35)
        k=[4,6,8,9,12][(i+j)%5]
        mix+=.016*np.sin(2*pi*u*f*k)*np.exp(-np.maximum(u,0)*1.4)*np.clip(30*u,0,1)*env
    if i%8==0:
        mix+=.035*np.sin(tau*(47+13*np.exp(-t)))*np.exp(-t)*env
    if a is not None:
        gain=min(.119/(np.mean(a*a)**.5+.00001),.89/max(.01,np.max(abs(a))))
        mix[cut:cut+len(a)]+=gain*a
    return (np.clip(mix,-.98,.98)*32767).astype('<i2').tobytes()

def waveform(i):
    with wave.open(f'line{i}.wav') as w:
        assert w.getframerate()==RATE and w.getnchannels()==1 and w.getsampwidth()==2
        return np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype(float)/32768

def imagery(name,start,frames):
    proc=sp.Popen(['ffmpeg','-v','error','-threads','2','-ss',str(start),'-i',name+'.mp4','-vf',
                   'fps=12,scale=1280:720','-frames:v',str(frames),'-pix_fmt','rgb24','-f','rawvideo','-'],stdout=sp.PIPE)
    for _ in range(frames):
        buf=proc.stdout.read(W*H*3)
        if len(buf)!=W*H*3: raise ValueError('Footage ended early')
        yield Image.frombytes('RGB',(W,H),buf)
    if proc.wait(): raise RuntimeError('Cannot read source')

def intro(img,sc,p):
    img.paste(shade(),mask=shade().getchannel('A'))
    d=ImageDraw.Draw(img)
    tx(d,66,68,'T H E   3 0 0 0   Y E A R   M I N D',15,white)
    tx(d,66,250,"CHAPTER  "+sc['chapter'],19,gold)
    box(d,66,291,60+int(180*ease(p)),4,gold)
    for j,line in enumerate(textwrap.wrap(sc['title'],22)):
        tx(d,64,370+82*j,line,66,white,True)
    tx(d,66,658,'NASA SVS    /    BRAZILIAN FOREST LIDAR    •    REGIONAL CONTEXT',14,white)
    return img

def build(first,last):
    data=scenes()
    assert len(data)==104
    for part in range(4):
        lines=json.loads(Path(f'script{part}.json').read_text())
        for i in range(part,len(data),4):
            if lines[i]['text']!=data[i]['text']:raise ValueError('Mismatched recording')
            data[i]['samples']=lines[i]['samples']
    base=sum(x['samples'] for x in data)/RATE
    gap=max(.46,(912-base-13*3.5)/104)
    if gap>2: raise ValueError('Check speaking rate')
    print('Voice seconds',round(base),'gap',gap,flush=True)
    for ch in range(first,last):
        proc=sp.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720',
            '-framerate','12','-i','-','-an','-vf','fps=24,format=yuv420p','-c:v','libx264','-preset','veryfast',
            '-crf','21','-threads','3','-g','48',f'chapter{ch:02}.mp4'],stdin=sp.PIPE)
        meta=[]
        with open(f'chapter{ch:02}.pcm','wb') as audio:
            for i in range(ch*8,ch*8+8):
                sc=data[i]
                a=waveform(i)
                assert len(a)==sc['samples']
                pre=42 if i%8==0 else 0
                nf=math.ceil((len(a)/RATE+gap)*FPS)
                audio.write(sound(a,pre*SPF+2400,(pre+nf)*SPF,i))
                meta.append(dict(index=i,frames=nf+pre,start=pre/FPS+.1,duration=len(a)/RATE))
                if pre:
                    for j,img in enumerate(imagery('canopy',25+ch*38,pre)):
                        proc.stdin.write(intro(img,sc,j/pre).tobytes())
                key=sc['visual']
                feed=None
                if key=='canopy':feed=imagery('canopy',60+i*4,nf)
                if key=='river':feed=imagery('river',{65:2,67:20,69:37}[i],nf)
                for n in range(nf):
                    t=(n+.01)/nf
                    frame=scene_frame(sc,i,t,next(feed) if feed else None)
                    if i==0 and n==nf//2:frame.save('frame.jpg')
                    proc.stdin.write(frame.tobytes())
                if feed:next(feed,None)
        proc.stdin.close()
        if proc.wait():raise RuntimeError('Encoder failure')
        Path(f'chapter{ch:02}.json').write_text(json.dumps(meta))
        print('Encoded chapter',ch+1,flush=True)

if __name__=='__main__':
    import sys
    build(*map(int,sys.argv[1:3]))
