"""Portrait editorial cut. Audio lengths determine all cut points."""
import json, subprocess, textwrap, wave
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageEnhance
from math import ceil

def run(*a, **kw):
    return subprocess.run(a,check=True, **kw)

def ff(*a):
    run('ffmpeg','-v','error','-y',*a)

def stamp(seconds):
    m,ms=divmod(round(seconds*1000),60000)
    return f'00:{m:02}:{ms//1000:02},{ms%1000:03}'

def frame(src,label,cover=False):
    im=ImageOps.fit(src.convert('RGB'),(1080,1920),method=Image.Resampling.LANCZOS)
    im=ImageEnhance.Color(im).enhance(.73)
    d=ImageDraw.Draw(im,'RGBA')
    for y in range(1920):
        d.line((0,y,1080,y),fill=(10,12,16,int(195*max(0,1-abs(y-1280)/560))))
    def line(y,s,font,size,color):
        while True:
            ft=ImageFont.truetype(font+'.ttf',size)
            if d.textlength(s,font=ft)<875: break
            size-=2
        d.text((507,y),s,anchor='mm',fill=color,font=ft,stroke_width=2,stroke_fill='#131313')
    line(1100,'T H E   3 0 0 0   Y E A R   M I N D','DejaVuSans-Bold',28,'#f6c981')
    d.rectangle((444,1158,570,1162),fill='#f6c981')
    lines=textwrap.wrap(label,16 if cover else 21)
    for i,s in enumerate(lines):
        line(1240+i*(106 if cover else 88),s,'DejaVuSerif-Bold',92 if cover else 70,'#fff8e7')
    return im

def render(data,images,neural=True):
    out=Path('out')
    out.mkdir(exist_ok=True)
    frame(images[0],data['cover'],True).resize((720,1280)).save(out/'thumbnail.jpg',quality=94)
    clips=[]
    captions=[]
    offset=0
    for i,(words,img) in enumerate(zip(data['lines'],images,strict=True)):
        wav=f'{i}.wav'
        if neural:
            run('python','-m','piper','-m','en_US-ljspeech-medium','--length-scale','1.10','-f',wav,input=words+'\n',text=True)
        else:
            Path('spoken.txt').write_text(words)
            ff('-f','lavfi','-i','flite=textfile=spoken.txt:voice=slt',wav)
        with wave.open(wav) as w:
            n=ceil(w.getnframes()/w.getframerate()*30)+3
        target=max(90,min(120,n))
        if neural and n!=target:
            # Modest tempo adjustment. Reject extreme edits.
            speed=max(.88,(n-3)/(target-3))
            if speed>1.32:
                raise ValueError('Narration needs a rewrite')
            ff('-i',wav,'-af',f'atempo={speed}',f'paced{i}.wav')
            wav=f'paced{i}.wav'
            n=target
        end=offset+n/30
        captions.append(f'{i+1}\n{stamp(offset)} --> {stamp(end)}\n{words}\n\n')
        offset=end
        frame(img,words).save('shot.png')
        z=f'1.05-on*0.05/{n}' if i%2 else f'1+on*0.05/{n}'
        clip=f'cut{i}.mkv'
        ff('-i','shot.png','-i',wav,'-vf',
           f"scale=2160:3840,zoompan=z='{z}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d={n}:s=720x1280:fps=30,format=yuv420p",
           '-af','apad','-t',str(n/30),'-c:a','pcm_s16le','-c:v','libx264','-preset','veryfast','-crf','17',clip)
        clips.append(f"file '{clip}'\n")
    Path('cuts.txt').write_text(''.join(clips))
    (out/'captions.srt').write_text(''.join(captions))
    (out/'episode.json').write_text(json.dumps(data,indent=2))
    ff('-f','concat','-i','cuts.txt','-c:v','copy','-af','loudnorm=I=-16:TP=-1.5:LRA=8','-ar','48000','-c:a','aac','-movflags','+faststart','out/short.mp4')
    stats=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json','out/short.mp4']))
    v,a=stats['streams']
    if (v['width'],v['height'],a['codec_name'])!=(720,1280,'aac') or abs(float(a['duration'])-offset)>.2 or abs(float(v['duration'])-offset)>.2:
        raise ValueError('A/V validation failed')
    print('Verified vertical video and audio',round(offset,2),'seconds',len(clips),'cuts')
    return offset
