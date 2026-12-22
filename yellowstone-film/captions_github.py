import sys,os,time,json,re,wave,difflib
sys.path.insert(0,'../voice-test/asr/pkgs')
import numpy as np
from scipy.signal import resample_poly
from faster_whisper import WhisperModel
m=WhisperModel('tiny.en',device='cpu',compute_type='int8',cpu_threads=3)
def norm(s):return re.sub('[^a-z0-9]','',s.lower())
def fmt(t):
 ms=round(max(0,t)*1000);h,ms=divmod(ms,3600000);mi,ms=divmod(ms,60000);s,ms=divmod(ms,1000)
 return f'{h:02}:{mi:02}:{s:02},{ms:03}'
def analyze(row):
 with wave.open(row['file'],'rb') as w:x=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype('float32')/32768;sr=w.getframerate()
 y=resample_poly(x,16000,sr).astype('float32')
 seg,_=m.transcribe(y,language='en',beam_size=2,word_timestamps=True,vad_filter=False)
 words=[(w.word.strip(),w.start,w.end) for s in seg for w in s.words if w.word.strip()]
 exp=row['text'].split();a=[norm(w) for w in exp];b=[norm(w[0]) for w in words]
 sm=difflib.SequenceMatcher(None,a,b,autojunk=False);match=sm.ratio()
 mapping={}
 for i,j,n in sm.get_matching_blocks():
  for k in range(n):mapping[i+k]=words[j+k][1:]
 # Interpolate unmatched around actual adjacent word timings; preserves intended names/technical terms.
 n=len(exp);T=row['duration']-.25
 for i in range(n):
  if i in mapping:continue
  prev=next((j for j in range(i-1,-1,-1) if j in mapping),None);nxt=next((j for j in range(i+1,n) if j in mapping),None)
  lo=mapping[prev][1] if prev is not None else .02;hi=mapping[nxt][0] if nxt is not None else T
  l=prev if prev is not None else -1;r=nxt if nxt is not None else n
  start=lo+max(0,hi-lo)*(i-l-1)/max(1,r-l-1);end=lo+max(0,hi-lo)*(i-l)/max(1,r-l-1);mapping[i]=(start,end)
 captions=[];i=0
 while i<n:
  j=min(i+10,n)
  for k in range(i+4,j):
   if exp[k].endswith(('.', '?', '!')):j=k+1;break
  # Long strings wrap at approx 42 chars
  txt=' '.join(exp[i:j]);start=max(0,mapping[i][0]);end=max(mapping[j-1][1],start+.65)
  captions.append([row['start']+start,row['start']+min(row['duration'],end+.12),txt]);i=j
 return {'i':row['i'],'similarity':match,'heard':' '.join(w[0] for w in words),'expected':row['text'],'captions':captions}
out=[]
if os.path.exists('caption-qa.json'):out=json.load(open('caption-qa.json'))
while True:
 try: rows=json.load(open('narration-timing.json'))
 except Exception:time.sleep(5);continue
 for row in rows[len(out):]:
  result=analyze(row);out.append(result);open('caption-qa.json','w').write(json.dumps(out,indent=2));print(row['i'],round(result['similarity'],3),result['heard'][:80],flush=True)
 if 'TOTAL seconds' in open('tts/render.log').read() and len(out)==len(rows):break
 time.sleep(5)
caps=[c for a in out for c in a['captions']]
for i in range(len(caps)-1):
 if caps[i][1]>caps[i+1][0]:caps[i][1]=max(caps[i][0]+.1,caps[i+1][0]-.03)
with open('Yellowstone.en.srt','w') as f:
 for i,(a,b,t) in enumerate(caps):
  f.write(f'{i+1}\n{fmt(a)} --> {fmt(b)}\n{t}\n\n')
print('CAPTIONS READY mean match',sum(a['similarity'] for a in out)/len(out),flush=True)
