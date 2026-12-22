from pathlib import Path
import json,os,subprocess,wave,math,re,difflib
import numpy as np
from concurrent.futures import ThreadPoolExecutor
p=Path(__file__).resolve().parent;os.chdir(p)
script=json.loads(Path('script.json').read_text())
assets=json.loads(Path('assets.json').read_text())
assert all('duration' in assets[s['asset']] for s in script),[s['asset'] for s in script if 'duration' not in assets[s['asset']]]
assert all(Path(f'audio/{i:02d}.wav').exists() for i in range(len(script)))
# Native horizontal 720p without a false 4K claim; actual sources primarily 720/1080.
W,H=1280,720;sr=24000
audio=[];dur=[];offset=[0]
for i in range(len(script)):
 with wave.open(f'audio/{i:02d}.wav','rb') as w:
  assert w.getframerate()==sr
  a=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype(np.float32)/32768
 audio.append(a);dur.append(len(a)/sr);offset.append(offset[-1]+dur[-1])
total=offset[-1];print('Exact voice duration',total,flush=True)
with wave.open('narration.wav','wb') as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes((np.concatenate(audio)*32767).astype('<i2').tobytes())
# Cut text into concise phrase captions, retain exact script spelling.
def phrases(t,n=56):
 words=t.split();res=[];cur=[]
 for w in words:
  if cur and (len(' '.join(cur+[w]))>n or (len(cur)>=6 and cur[-1][-1:] in '.?!')):
   res.append(' '.join(cur));cur=[w]
  else:cur.append(w)
 if cur:res.append(' '.join(cur))
 return res
def ass_t(t):
 h=int(t//3600);m=int(t//60%60);return f'{h}:{m:02}:{t%60:05.2f}'
def clean(s):return s.replace('{','').replace('}','').replace('\n',r'\N')
def event(a,b,style,t,layer=0):return f'Dialogue: {layer},{ass_t(a)},{ass_t(b)},{style},,0,0,0,,{clean(t)}\n'
header='''[Script Info]
ScriptType: v4.00+
PlayResX: 1280
PlayResY: 720
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Brand,DejaVu Sans,17,&H00FFFFFF,&H000000FF,&H00121212,&H40000000,1,0,0,0,100,100,1,0,1,1,1,7,42,42,28,1
Style: Credit,DejaVu Sans,19,&H00FFFFFF,&H000000FF,&H00101010,&H50000000,0,0,0,0,100,100,0,0,1,2,0,9,40,40,28,1
Style: Chapter,DejaVu Sans,22,&H00D8E7D8,&H000000FF,&H00101010,&H50000000,1,0,0,0,100,100,1,0,1,2,1,7,42,40,74,1
Style: Head,DejaVu Sans,38,&H00FFFFFF,&H000000FF,&H00101010,&H60000000,1,0,0,0,100,100,0,0,1,3,1,7,42,52,107,1
Style: Caption,DejaVu Sans,32,&H00FFFFFF,&H000000FF,&H00090909,&H80000000,1,0,0,0,100,100,0,0,1,2,1,2,100,100,47,1
Style: Finish,DejaVu Sans,42,&H00FFFFFF,&H000000FF,&H00101010,&H80000000,1,0,0,0,100,100,0,0,1,3,2,8,40,40,120,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
'''
# Segment choices use non-overlapping source intervals wherever possible. If a clip is
# too short, switch to another relevant source rather than freeze or loop.
assign=[
 ['dragonfish','midwater'],['moytirra','vents'],['robot','midwater'],['midwater','dumbo2'],['dumbo2','robot'],['dumbo','octopus'],['octopus','dumbo'],['snow','midwater'],['midwater','snow'],['cucumber2','seafloor'],['cucumber','cucumber2'],['seafloor','diversity'],['dragonfish','midwater'],['dragonfish','midwater'],['midwater','diversity'],['moytirra','vents'],['vents','moytirra'],['vents','seep'],['moytirra','vents'],['seep','vents'],['robot','seafloor'],['octopus','robot'],['diversity','seafloor'],['seafloor','vents'],['dumbo','diversity']]
# Choose two shots per spoken passage: if longer than 18 s use three. Avoid sources' first/last 2s.
used={k:2. for k,v in assets.items() if 'duration' in v}
jobs=[];cutlog=[];srt=[];capno=0
for i,scene in enumerate(script):
 d=dur[i]; names=assign[i]; chunks=max(2,math.ceil(d/9.0),3 if i in (7,8) else 2); span=d/chunks
 # caption timeline in scene-local time, aligned to speech intervals, no black/empty pauses.
 caps=phrases(scene['voice']);a=.15; weights=[len(t.split()) for t in caps]
 events=[]
 for j,t in enumerate(caps):
  b=d-.2 if j==len(caps)-1 else a+(d-.35)*weights[j]/sum(weights)
  events.append((a,b,t));capno+=1
  start=offset[i]+a;end=offset[i]+b
  srtt=lambda z: f'{int(z//3600):02}:{int(z//60%60):02}:{int(z%60):02},{int(z%1*1000):03}'
  srt.append(f'{capno}\n{srtt(start)} --> {srtt(end)}\n{t}\n')
  a=b
 for j in range(chunks):
  # Exact frame counts per scene ensure no drift.
  first=round(j*d*24/chunks)/24;last=round((j+1)*d*24/chunks)/24;length=last-first
  candidates=[names[j%len(names)],names[(j+1)%len(names)]]
  selected=next((k for k in candidates if k in used and used[k]+length<assets[k]['duration']-1.5),None)
  if selected is None:
   selected=max((k for k in candidates if k in used),key=lambda k:assets[k]['duration'])
   # choose a different window from earlier part; 1–2s offset based on scene.
   cutstart=max(1, min(assets[selected]['duration']-length-1, (i*3.17+j*7.13)%max(2,assets[selected]['duration']-length-3)))
  else:
   cutstart=used[selected];used[selected]+=length+1
  if assets[selected]['duration']<length+1:raise RuntimeError(f'Clip too short for {selected}')
  # Attribution stays attached to every shot. Keep technical label only on first shot.
  content=header+event(0,length,'Brand','THE 3000 YEAR MIND  /  EARTH FILES')+event(0,length,'Credit',assets[selected]['credit'].replace('NOAA Ocean Exploration, ','NOAA / '))
  if j==0:
   content+=event(0,min(length,3.4),'Chapter',scene['chapter'])
   label=scene['label'].replace('2,947 METRES • MOYTIRRA VENT FIELD','MOYTIRRA VENT FIELD')
   if i==11:label='WHALE FALL • ILLUSTRATIVE SEAFLOOR'
   content+=event(0,min(length,3.4),'Head',label)
  for a,b,t in events:
   start=max(0,a-first);end=min(length,b-first)
   if end>start:content+=event(start,end,'Caption',t)
  if i==len(script)-1:content+=event(0,length,'Finish','SUBSCRIBE & FOLLOW')
  name=f'cut{i:02d}-{j}'
  Path(name+'.ass').write_text(content)
  cutlog.append({'scene':i,'shot':j,'asset':selected,'start':cutstart,'duration':length,'credit':assets[selected]['credit']})
  jobs.append((name,selected,cutstart,length))
Path('cuts.json').write_text(json.dumps(cutlog,indent=2))
Path('English.srt').write_text('\n'.join(srt))
Path('chapters.txt').write_text('\n'.join(f'{offset[i]:.1f} {s["chapter"]} • {s["label"]}' for i,s in enumerate(script) if i==0 or s['chapter']!=script[i-1]['chapter']))
def cut(job):
 name,selected,start,length=job
 dest=Path(name+'.mp4')
 if dest.exists():
  try:
   if abs(float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',str(dest)]))-length)<.1:return str(dest)
  except:pass
 vf=f'scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720,fps=24,setsar=1,eq=contrast=1.025:saturation=1.02,ass={name}.ass'
 tmp=Path(name+'.tmp.mp4')
 args=['ffmpeg','-v','error','-y','-ss',str(start),'-i',f'assets/{selected}.mp4','-t',str(length),'-vf',vf,'-an','-c:v','libx264','-threads','2','-filter_threads','1','-preset','veryfast','-crf','22','-maxrate','2500k','-bufsize','5000k','-pix_fmt','yuv420p',str(tmp)]
 subprocess.run(args,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE);tmp.rename(dest)
 print('Cut',name,'from',selected,flush=True);return str(dest)
with ThreadPoolExecutor(max_workers=2) as pool:files=list(pool.map(cut,jobs))
Path('concat.txt').write_text(''.join("file '"+f+"'\n" for f in files))
# Deliberate original, slowly evolving underwater music with subtle chord changes.
music_sr=48000;n=math.ceil(total*music_sr);t=np.arange(n,dtype=np.float32)/music_sr
music=np.zeros(n,dtype=np.float32)
for f,g in [(55,.04),(82.41,.025),(110,.02),(130.81,.018),(164.81,.014),(196,.01)]:
 music+=g*np.sin(2*np.pi*f*t+.16*np.sin(2*np.pi*.12*t))*(.55+.45*np.sin(2*np.pi*.035*t+.8))
for onset in np.arange(0,total,3.0):
 begin=round(onset*music_sr);end=min(n,begin+round(1.9*music_sr));z=np.arange(end-begin,dtype=np.float32)/music_sr
 music[begin:end]+=.035*np.sin(2*np.pi*55*z)*np.exp(-z*3)*(1-np.exp(-z*12))
fade=np.minimum(1,t/2)*np.minimum(1,(total-t)/3);music*=fade
with wave.open('score.wav','wb') as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(music_sr);w.writeframes((np.clip(music,-1,1)*32767).astype('<i2').tobytes())
# Voice remains intelligible; score is independently controlled and intentionally low.
out='Deep-Ocean-Life-Without-Sunlight.mp4'
subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i','concat.txt','-i','narration.wav','-i','score.wav','-filter_complex','[1:a]highpass=f=65,acompressor=threshold=0.12:ratio=2.2,volume=1.5[v];[2:a]volume=0.40[m];[v][m]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.75[out]','-map','0:v','-map','[out]','-c:v','copy','-c:a','aac','-b:a','192k','-movflags','+faststart','-t',str(total),out],check=True)
print('FINAL',out,total,flush=True)
