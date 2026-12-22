import json, os, subprocess, math
from pathlib import Path
from PIL import Image, ImageDraw
from faster_whisper import WhisperModel
import difflib,re
p=Path('Deep-Ocean-Life-Without-Sunlight.mp4')
meta=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(p)]));Path('probe.json').write_text(json.dumps(meta,indent=2))
duration=float(meta['format']['duration']); print('duration',duration,flush=True)
assert 300 <= duration <= 600, duration
subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(p),'-f','null','-'],check=True)
res=subprocess.run(['ffmpeg','-hide_banner','-i',str(p),'-vf','blackdetect=d=0.21:pix_th=0.05','-af','volumedetect','-f','null','-'],capture_output=True,text=True,check=True)
Path('black-and-audio.txt').write_text('\n'.join(x for x in res.stderr.splitlines() if 'black_start' in x or 'mean_volume' in x or 'max_volume' in x))
cut=json.loads(Path('cuts.json').read_text());starts=[];t=0
for x in cut:
 starts.append(t+min(1.25,x['duration']/2));t+=x['duration']
for j in range(0,len(starts),16):
 canvas=Image.new('RGB',(1280,4*204),'#111111');draw=ImageDraw.Draw(canvas)
 for k,stamp in enumerate(starts[j:j+16]):
  frame=subprocess.check_output(['ffmpeg','-v','error','-ss',str(stamp),'-i',str(p),'-frames:v','1','-vf','scale=320:180','-f','image2pipe','-vcodec','png','-'])
  from io import BytesIO
  img=Image.open(BytesIO(frame));x=(k%4)*320;y=(k//4)*204
  canvas.paste(img,(x,y));draw.text((x+5,y+184),f'{j+k+1} | {stamp:.1f}s | {cut[j+k]["asset"]}',fill='white')
 canvas.save(f'contact-{j//16+1}.jpg',quality=90)
model=WhisperModel('tiny.en',device='cpu',compute_type='int8',cpu_threads=4)
segments,info=model.transcribe(str(p),beam_size=3,word_timestamps=True)
words=[];captions=[]
for seg in segments:
 captions.append({'start':seg.start,'end':seg.end,'text':seg.text})
 for w in seg.words or []:words.append({'start':w.start,'end':w.end,'word':w.word,'probability':w.probability})
script=json.loads(Path('script.json').read_text())
expected=' '.join(s['voice'] for s in script)
actual=' '.join(s['text'] for s in captions)
norm=lambda s:re.findall('[a-z0-9]+',s.lower())
ratio=difflib.SequenceMatcher(None,norm(expected),norm(actual),autojunk=False).ratio()
Path('transcript.json').write_text(json.dumps({'expected':expected,'actual':actual,'ratio':ratio,'segments':captions,'words':words},indent=2))
print('ASR word-match ratio',ratio,flush=True)
