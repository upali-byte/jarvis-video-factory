from build import *
import shutil
def stamp(t):
    n=round(t*1000)
    return f'{n//3600000:02}:{n//60000%60:02}:{n//1000%60:02},{n%1000:03}'
def finish():
    source=scenes()
    target=Path('export')
    target.mkdir(exist_ok=True)
    title='The-Roads-Beneath-the-Amazon'
    names=[f'chapter{i:02}' for i in range(13)]
    Path('list.txt').write_text(''.join(f"file '{x}.mp4'\n" for x in names))
    cursor=0
    chapters=[]
    captions=[]
    with open('master.raw','wb') as stream:
        for name in names:
            meta=json.loads(Path(name+'.json').read_text())
            assert len(meta)==8
            size=Path(name+'.pcm').stat().st_size
            assert size==sum(m['frames'] for m in meta)*SPF*2
            with open(name+'.pcm','rb') as f:shutil.copyfileobj(f,stream)
            t=cursor//FPS
            chapters.append(f"{t//60:02}:{t%60:02}  "+source[meta[0]['index']]['title'])
            for m in meta:
                sc=source[m['index']]
                words=sc['text']
                chunks=textwrap.wrap(words,68,break_long_words=False)
                begin=cursor/FPS+m['start']
                elapsed=0
                for k,chunk in enumerate(chunks):
                    start=begin+m['duration']*elapsed/len(words)
                    elapsed+=len(chunk)+1
                    end=begin+m['duration']*min(1,elapsed/len(words))
                    wrapped='\n'.join(textwrap.wrap(chunk,36))
                    captions.append(f'{len(captions)+1}\n{stamp(start)} --> {stamp(end)}\n{wrapped}\n\n')
                cursor+=m['frames']
    seconds=cursor/FPS
    print('Assembly',seconds,'seconds',cursor*2,'frames',len(captions),'captions',flush=True)
    (target/'Amazon-Notes.txt').write_text(Path('sources.txt').read_text().replace('{chapters}','\n'.join(chapters)))
    subs=target/'Amazon-English.srt'
    subs.write_text(''.join(captions))
    mp4=target/(title+'.mp4')
    run('ffmpeg','-v','error','-y','-f','concat','-safe','0','-i','list.txt',
        '-f','s16le','-ar','24000','-ac','1','-i','master.raw','-i',str(subs),
        '-map','0:v','-map','1:a','-map','2:s','-c:v','copy','-c:s','mov_text',
        '-metadata:s:s:0','language=eng','-metadata','title=The Roads Beneath the Amazon',
        '-metadata','artist=The 3000 Year Mind','-c:a','aac','-b:a','128k',
        '-af',f'loudnorm=I=-16:TP=-1.8:LRA=9,aresample=48000,apad,atrim=end_sample={cursor*4000},asetpts=N/SR/TB',
        '-movflags','+faststart',str(mp4))
    probe=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(mp4)]))
    v,a,s=probe['streams']
    assert (v['width'],v['height'],v['codec_name'],a['codec_name'],s['codec_name'])==(1280,720,'h264','aac','mov_text')
    assert abs(float(v['duration'])-seconds)<.08 and abs(float(a['duration'])-seconds)<.08
    assert int(v['nb_frames'])==cursor*2 and 900<seconds<1800
    run('ffmpeg','-v','error','-y','-ss','52','-i',str(mp4),'-frames:v','1','-q:v','2',str(target/'Amazon-Thumbnail.jpg'))
    print('QA streams and duration verified',mp4.stat().st_size,flush=True)
if __name__=='__main__':finish()
