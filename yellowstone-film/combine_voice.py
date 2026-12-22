import glob,json,wave
rows=[]
for p in glob.glob('shard-*.json'):rows+=json.load(open(p))
rows.sort(key=lambda r:r['i'])
assert [r['i'] for r in rows]==list(range(len(rows))),[r['i'] for r in rows]
assert len(rows)>25
t=0
for r in rows:
 with wave.open(r['file'],'rb') as w:dur=w.getnframes()/w.getframerate()
 r['start']=t;r['duration']=dur;t+=dur
open('narration-timing.json','w').write(json.dumps(rows,indent=2))
import os;os.makedirs('tts',exist_ok=True)
open('tts/render.log','w').write(f'TOTAL seconds {t} blocks {len(rows)}\n')
print(t,len(rows))
