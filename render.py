"""Portrait editorial cut. Audio lengths determine all cut points."""
import json, subprocess, textwrap, wave
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter
from math import ceil
from array import array
from quality import inspect_cut

def run(*a, **kw):
    return subprocess.run(a,check=True, **kw)

def ff(*a):
    run('ffmpeg','-v','error','-y',*a)

def stamp(seconds):
    m,ms=divmod(round(seconds*1000),60000)
    return f'00:{m:02}:{ms//1000:02},{ms%1000:03}'

def phrases(sentence):
    words=sentence.split()
    if len(words)<=5:
        return [sentence]
    if len(words)>10:
        raise ValueError('Line too long')
    cuts=range(max(2,len(words)-5),min(5,len(words)-2)+1)
    def score(i):
        return abs(len(' '.join(words[:i]))-len(' '.join(words[i:]))) - (9 if words[i-1].endswith((',', '.', '?')) else 0)
    i=min(cuts,key=score)
    return [' '.join(words[:i]),' '.join(words[i:])]

def split_frame(wav,parts,n):
    # Approximate phrase boundary using a low-energy window near the word split.
    with wave.open(wav) as w:
        rate=w.getframerate()
        samples=array('h', w.readframes(w.getnframes()))
    center=round(30*len(samples)/rate*len(parts[0])/sum(map(len,parts)))
    center=max(18,min(n-18,center))
    def cost(i):
        window=samples[(i-1)*rate//30:(i+1)*rate//30]
        return sum(abs(x) for x in window)/max(1,len(window))+28*abs(i-center)
    return min(range(max(16,center-6),min(n-16,center+6)+1),key=cost)

def background(src, scene=0):
    src=ImageOps.exif_transpose(src).convert('RGB')
    frame=ImageOps.fit(src,(1080,1920),method=Image.Resampling.LANCZOS)
    if .51 <= src.width/src.height <= .65:
        return frame
    # Preserve the edges of wide artworks and keep them above subtitles.
    bg=frame.filter(ImageFilter.GaussianBlur(55))
    bg=Image.blend(bg,Image.new('RGB',bg.size,'#0b1016'),.59)
    art=ImageOps.contain(src,(1040,1320 if scene%3!=1 else 1150),method=Image.Resampling.LANCZOS)
    bg.paste(art,((1080-art.width)//2,720-art.height//2))
    return bg

def pace(durations):
    # One tempo across the story preserves the speaker's relative phrasing.
    total=sum(durations)
    target=min(23.0,max(15.9,total))
    speed=total/target
    if not .93<=speed<=1.08:
        raise ValueError('Rewrite narration to fit without distorting speech')
    return speed

def overlay(label,cover=False):
    im=Image.new('RGBA',(1080,1920))
    d=ImageDraw.Draw(im)
    for y in range(1920):
        d.line((0,y,1080,y),fill=(10,12,16,int(195*max(0,1-abs(y-(1280 if cover else 1480))/480))))
    def line(y,s,font,size,color):
        while True:
            ft=ImageFont.truetype(font+'.ttf',size)
            if d.textlength(s,font=ft)<875: break
            size-=2
        d.text((507,y),s,anchor='mm',fill=color,font=ft,stroke_width=2,stroke_fill='#131313')
    if cover:
        line(1100,'T H E   3 0 0 0   Y E A R   M I N D','DejaVuSans-Bold',28,'#f6c981')
    if cover:
        d.rectangle((444,1158,570,1162),fill='#f6c981')
    lines=textwrap.wrap(label,16 if cover else 21,break_long_words=False,break_on_hyphens=False)
    for i,s in enumerate(lines):
        line((1240 if cover else 1430)+i*(106 if cover else 88),s,'DejaVuSerif-Bold',92 if cover else 70,'#fff8e7')
    return im

def render(data,images,neural=True):
    out=Path('out')
    out.mkdir(exist_ok=True)
    Image.alpha_composite(background(images[0]).convert('RGBA'),overlay(data['cover'],True)).convert('RGB').save(out/'thumbnail.jpg',quality=94)
    clips=[]
    audio=bytearray()
    captions=[]
    cues=[]
    offset=0
    scale=1.05
    for attempt in range(2):
        durations=[]
        for i,words in enumerate(data['lines']):
            wav=f'{i}.wav'
            if neural:
                run('python','-m','piper','-m','en_US-ljspeech-medium','--length-scale',str(scale),'-f',wav,input=words+'\n',text=True)
            else:
                Path('spoken.txt').write_text(words)
                ff('-f','lavfi','-i','flite=textfile=spoken.txt:voice=slt',wav)
            with wave.open(wav) as w:
                durations.append(w.getnframes()/w.getframerate())
        total=sum(durations)
        print('Speech seconds',round(total,2),'length scale',scale)
        if not neural or 18<=total<=23 or attempt:
            break
        # Re-synthesize at a measured speaking rate before time stretching.
        scale=round(max(.91,min(1.25,scale*20/total)),3)
    speed=pace(durations) if neural else 1
    for i,(words,img) in enumerate(zip(data['lines'],images,strict=True)):
        wav=f'{i}.wav'
        if speed!=1:
            ff('-i',wav,'-af',f'atempo={speed}',f'paced{i}.wav')
            wav=f'paced{i}.wav'
        # Each frame spans exactly 1600 mono samples at 48 kHz. Avoid MKV
        # timestamp rounding and cumulative padding between successive clips.
        raw=subprocess.check_output(['ffmpeg','-v','error','-i',wav,'-ac','1',
                                     '-ar','48000','-f','s16le','pipe:1'])
        # Allow a short breath after each sentence before slowing speech.
        pause=max(3,min(13,ceil((18.3-total/speed)*30/len(durations)))) if neural else 3
        n=ceil(len(raw)/3200)+pause
        if neural and not 54<=n<=156:
            raise ValueError('Rewrite unusually short or long shot')
        size=n*1600*2
        audio.extend(raw.ljust(size,b'\0'))
        end=offset+n/30
        parts=phrases(words)
        bounds=[0,n] if len(parts)==1 else [0,split_frame(wav,parts,n),n]
        background(img,i).save('shot.png')
        # Camera motion belongs to the photograph only. Keep lettering stationary.
        z=f'1.08-0.08*(1-cos(PI*on/{n}))/2' if i%2 else f'1+0.08*(1-cos(PI*on/{n}))/2'
        x='(iw-iw/zoom)/2'
        if i%3==1:
            z='1.06'
            x=f'(iw-iw/zoom)*on/{n}' if i==1 else f'(iw-iw/zoom)*(1-on/{n})'
        graph=f"[0:v]scale=2160:3840,zoompan=z='{z}':x='{x}':y='ih/2-ih/zoom/2':d={n}:s=1080x1920:fps=30[base];"
        inputs=[]
        prev='base'
        for k,part in enumerate(parts):
            start,stop=offset+bounds[k]/30,offset+bounds[k+1]/30
            cues.append((start,stop,part))
            captions.append(f'{len(cues)}\n{stamp(start)} --> {stamp(stop)}\n{part}\n\n')
            filename=f'type{k}.png'
            overlay(part).save(filename)
            inputs.extend(['-i',filename])
            graph+=f"[{prev}][{1+k}:v]overlay=enable='between(n,{bounds[k]},{bounds[k+1]-1})'[text{k}];"
            prev=f'text{k}'
        graph+=f'[{prev}]format=yuv420p[v]'
        offset=end
        clip=f'cut{i}.mkv'
        ff('-i','shot.png',*inputs,'-filter_complex',graph,'-map','[v]',
           '-frames:v',str(n),'-c:v','libx264','-preset','veryfast','-crf','17',clip)
        clips.append(f"file '{clip}'\nduration {n/30:.9f}\n")
    Path('cuts.txt').write_text(''.join(clips))
    (out/'captions.srt').write_text(''.join(captions))
    (out/'episode.json').write_text(json.dumps(data,indent=2))
    Path('narration.pcm').write_bytes(audio)
    ff('-f','concat','-i','cuts.txt','-f','s16le','-ar','48000','-ac','1','-i','narration.pcm',
       '-map','0:v','-map','1:a','-c:v','copy','-af',f'loudnorm=I=-16:TP=-1.5:LRA=8,aresample=48000,apad,atrim=end_sample={len(audio)//2},asetpts=N/SR/TB','-ar','48000','-c:a','aac','-b:a','160k','-movflags','+faststart','out/short.mp4')
    inspect_cut(out/'short.mp4',offset,cues,len(clips),neural)
    return round(offset,3)
