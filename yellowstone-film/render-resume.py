import os,sys,json,subprocess,re,math,time,glob,concurrent.futures
from PIL import Image
FPS=24; W,H=1280,720
font='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
reg='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
os.makedirs('cuts',exist_ok=True)
F={
 'over':'../voice-test/media/overlook.webm','grand':'hd/grand-prismatic-spring.mp4','lower':'../voice-test/media/lower.mp4','mud':'hd/fountain-paint-pot.mp4','saw':'hd/sawmill-geyser.mp4','castle':'hd/castle-geyser.mp4','fountain':'hd/fountain-geyser.mp4','clep':'hd/clepsydra-geyser.mp4','norris':'hd/norris-geyser-basin-telephoto-steam.mp4','fire':'hd/firehole-river-winter.mp4','gibbon':'hd/gibbon-river-winter.mp4','mountain':'hd/gallatin-range-winter.mp4','fall':'hd/grand-canyon-of-the-yellowstone-lower-falls-from-lookout-point.mp4','valley':'hd/bison-summer.mp4','trout':'hd/cutthroat-trout.mp4',
 'geo':'geology-motion.mp4','color':'color-motion.mp4','cell':'microbe-motion.mp4','time':'timeline-motion.mp4','dna':'dna-motion.mp4',
 'brock':'stills/brock-1967.jpg','pool':'stills/mushroom-pool.jpg','pool2':'stills/mushroom-nps.jpg','mat':'stills/bacterial-mat.jpg','mats':'stills/mats.jpg','thermo':'stills/thermophiles.jpg','labold':'stills/lab-1980.jpg','labstill':'stills/pcr-machine.jpg','lab2020':'stills/pcr-2020.jpg','lab':'more/stock-lab.webm','scope':'more/microscope.webm'
}
# Source ranges for each paragraph; no repeat of same raw interval; illustrative stills/graphics are explicitly labelled.
# tuple: key, source offset seconds, relative duration weight, optional editorial label
PLAN={
 0:[('saw',1,1,'YELLOWSTONE NATIONAL PARK | USA'),('norris',2,1,''),('over',3,1.2,'YELLOWSTONE: A DISCOVERY THAT CHANGED SCIENCE')],
 1:[('grand',1,1,'Grand Prismatic Spring'),('mat',0,1,'Microbial mat | NPS'),('over',15,1,'The hidden life behind the colours')],
 2:[('lower',2,1,'')],
 3:[('mountain',1,.7,'Rain and snowfall'),('fire',1,.7,''),('geo',0,1.8,'')],
 4:[('castle',4,1,'Castle Geyser'),('fountain',3,1,'Fountain Geyser'),('gibbon',5,1,'Open circulation')],
 5:[('mud',3,1,'Fountain Paint Pot'),('norris',13,1,'Steam vents'),('clep',2,1,'Clepsydra Geyser'),('fall',10,.65,'')],
 6:[('over',25,1.2,'Grand Prismatic Spring'),('mats',0,1.1,'Grand Prismatic runoff | USGS')],
 7:[('grand',11,.9,''),('color',0,1.6,''),('thermo',0,.8,'Heat-loving communities | NPS'),('mat',0,.6,'Microscopic life | NPS')],
 8:[('mats',0,1,'')],
 9:[('valley',1,.8,'Yellowstone landscape'),('brock',0,1,'Thomas Brock at Mushroom Pool | 1967'),('pool',0,1,'Mushroom Pool | USGS, 2018'),('pool2',0,.8,'Mushroom Pool | NPS'),('labold',0,.9,'Molecular biology laboratory | 1980'),('thermo',0,.8,'Thermophilic bacteria | NPS')],
 10:[('cell',0,1.8,''),('lower',11,.8,'')],
 11:[('lab',1,1,'Laboratory research | archival illustrative footage'),('labstill',0,1,'Genetic research instrument | USFWS')],
 12:[('dna',0,1.65,''),('lab',10,.8,'Laboratory research | illustrative')],
 13:[('pool',0,.7,'Mushroom Pool, Yellowstone'),('cell',6,1,'Conceptual illustration'),('time',0,.9,'')],
 14:[('scope',28,.9,'Microscopy | C3BC consortium (illustrative)'),('lab2020',0,1,'PCR testing equipment | 2020'),('labstill',0,1,'Genetics laboratory'),('scope',158,.9,'Microscopy | C3BC (illustrative)')],
 15:[('time',1,1.1,''),('labold',0,.8,'1980 molecular biology lab'),('pool2',0,.9,'Mushroom Pool'),('brock',0,.8,'Thomas Brock, 1967'),('fountain',19,1,'Yellowstone thermal features')],
 16:[('gibbon',12,1,'Gibbon River'),('fire',17,1,'Firehole River'),('norris',23,1,'Norris Geyser Basin')],
 17:[('over',7,1,'Grand Prismatic Spring'),('grand',20,.8,''),('mats',0,1,'Grand Prismatic runoff')],
 18:[('fall',26,1,'Yellowstone River'),('valley',11,1,'Yellowstone landscape'),('clep',14,1,'Clepsydra Geyser')],
 19:[('lower',3,1,'The 3000 Year Mind'),('grand',3,1,'SUBSCRIBE FOR MORE SCIENCE STORIES')]
}
for n,p in F.items():
 if not os.path.isfile(p):raise RuntimeError(f'missing {n}: {p}')
duration={};audio={}
for n,p in F.items():
 if p.endswith('.jpg'):continue
 j=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration:stream=codec_type','-of','json',p]))
 duration[n]=float(j['format']['duration']);audio[n]=any(s['codec_type']=='audio' for s in j['streams'])
# asset usage durations known, retry if clip missing; no looping photos or timelines as if live.
def escape(s): return s.replace('\\','\\\\').replace(':','\\:').replace("'","\\'").replace('%','\\%')
def video_filter(typ,frames,label):
 if typ=='still':
  base=f"scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,zoompan=z='1+0.045*on/{max(1,frames-1)}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d={frames}:s={W}x{H}:fps={FPS},setsar=1"
 else:base=f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS},setsar=1"
 if label:
  title=escape(label)
  size=34 if len(label)<36 else 27
  base+=f",drawtext=fontfile={font}:text='{title}':fontsize={size}:fontcolor=white:x=46:y=h-92:box=1:boxcolor=0x102030@0.75:boxborderw=13"
 return base
def allocate(total_frames, specs):
 w=sum(v[2] for v in specs);result=[];prev=0;acc=0
 for spec in specs:
  acc+=spec[2];n=round(total_frames*acc/w)-prev;prev+=n;result.append(n)
 return result
def render_shot(pidx,j,key,start,frames,label):
 dest=f'cuts/p{pidx:02}-{j:02}.mp4';dur=frames/FPS
 if os.path.exists(dest) and os.path.getsize(dest)>1000:
  try:
   existing=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',dest]))
   if abs(existing-dur)<.12:return dest
  except Exception:pass
 path=F[key];still=path.endswith('.jpg')
 if still:
  args=['-i',path,'-f','lavfi','-i','anullsrc=r=48000:cl=stereo']
  af='[1:a]atrim=duration='+str(dur)
 else:
  # Keep actual motion, trim within source. If animation short, slow its motion slightly rather than static hold.
  available=duration[key]-0.15
  start=min(float(start),max(0,available-dur))
  if dur>available:
   if key in ['geo','color','cell','time','dna']:
    speed=dur/available;start=0
   else:
    speed=1.0;start=0
  else:speed=1.0
  if speed==1.0 and dur>available: raise RuntimeError(f'not enough footage {key} {dur:.2f}/{available:.2f}')
  args=['-ss',str(start),'-i',path,'-f','lavfi','-i','anullsrc=r=48000:cl=stereo']
  # Use natural location sound only for footage with applicable ambience, attenuated; avoid lab speeches.
  natural=audio[key] and key in ['grand','mud','saw','castle','fountain','clep','norris','fire','gibbon','fall','valley','mountain','lower']
  if natural:
   af=f'[0:a]aresample=48000,highpass=f=100,lowpass=f=4800,volume=0.18,afade=t=in:st=0:d=0.14,afade=t=out:st={max(0,dur-.18):.3f}:d=0.18,apad,atrim=duration={dur:.6f}'
  else:af=f'[1:a]atrim=duration={dur:.6f}'
 vf=video_filter('still' if still else 'video',frames,label)
 if not still and speed!=1:vf=f'setpts={speed:.6f}*PTS,'+vf
 cmd=['ffmpeg','-hide_banner','-loglevel','error','-y','-threads','2',*args,'-filter_complex_threads','2','-filter_complex',f'[0:v]{vf}[v];{af}[a]','-map','[v]','-map','[a]','-frames:v',str(frames),'-c:v','libx264','-threads','2','-preset','veryfast','-crf','21','-pix_fmt','yuv420p','-r',str(FPS),'-c:a','aac','-ar','48000','-ac','2','-b:a','128k','-t',str(dur),dest]
 subprocess.run(cmd,check=True);print('shot',pidx,j,key,start,round(dur,2),flush=True)
 return dest
# Narration process produces rows progressively; only render completed paragraph with next paragraph present, or final paragraphs after render log complete.
all_paras=[p.strip() for p in open('narration.txt').read().split('\n\n') if p.strip()]
N=len(all_paras);results=[];shot_manifest=[];p_done=0
while p_done<N:
 try:r=json.load(open('narration-timing.json'))
 except Exception:time.sleep(3);continue
 rows=[x for x in r if x['paragraph']==p_done]
 complete=bool(rows) and (any(x['paragraph']>p_done for x in r) or ('TOTAL seconds' in open('tts/render.log').read() and p_done==N-1))
 if not complete:time.sleep(5);continue
 # Round cumulative time to avoid drift.
 start=rows[0]['start'];end=rows[-1]['start']+rows[-1]['duration'];frames=round(end*FPS)-round(start*FPS)
 specs=PLAN[p_done];sizes=allocate(frames,specs)
 # If a shot exceeds source, split by another source only if separately listed; animations may be retimed.
 manifest=[dict(paragraph=p_done,source=spec[0],offset=spec[1],seconds=n/FPS,label=spec[3]) for spec,n in zip(specs,sizes)]
 done=[]
 for j,(spec,n) in enumerate(zip(specs,sizes)):
  key,at,_,label=spec;done.append(render_shot(p_done,j,key,at,n,label))
 results.extend(done);shot_manifest.extend(manifest)
 open('cut-manifest.json','w').write(json.dumps(shot_manifest,indent=2))
 open('cuts.txt','w').write('\n'.join("file '"+os.path.abspath(x)+"'" for x in results))
 print('PARAGRAPH',p_done,'ready',round(end,2),flush=True);p_done+=1
print('ALL CUTS READY',len(results),flush=True)
