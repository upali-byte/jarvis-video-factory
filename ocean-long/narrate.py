import json,sys,wave,os,re
from pathlib import Path
import numpy as np,onnxruntime as rt
from kokoro_onnx import Kokoro
p=Path(__file__).resolve().parent
engine=p.parent/'volcano-short'/'engine'
opts=rt.SessionOptions();opts.intra_op_num_threads=2;opts.inter_op_num_threads=1
k=Kokoro.from_session(rt.InferenceSession(str(engine/'model.onnx'),sess_options=opts,providers=['CPUExecutionProvider']),str(engine/'voices.bin'))
s=json.loads((p/'script.json').read_text())
index=int(sys.argv[1]);total=int(sys.argv[2])
for i in range(index,len(s),total):
 dest=p/'audio'/f'{i:02d}.wav'
 if dest.exists() and dest.stat().st_size>1000:continue
 text=s[i]['voice']
 for old,new in [('Marianas','Mari-annas'),('Moytirra','Moy-tirra'),('NOAA','Noah'),('photophores','photo-fores'),('chemosynthesis','kee-mo-synthesis'),('crinoids','cry-noids'),('limpets','limpets')]:
  text=text.replace(old,new)
 parts=re.split(r'(?<=[.!?])\s+',text)
 chunks=[]
 for part in parts:
  if not part.strip():continue
  a,sr=k.create(part,voice='bm_george',speed=1.06,lang='en-gb')
  ix=np.where(np.abs(a)>.002)[0]
  if len(ix):a=a[max(0,ix[0]-int(.035*sr)):min(len(a),ix[-1]+int(.075*sr))]
  chunks.append(a)
  chunks.append(np.zeros(int(.19*sr),np.float32))
 audio=np.concatenate(chunks[:-1])
 idx=np.where(np.abs(audio)>.002)[0]
 if len(idx):audio=audio[max(0,idx[0]-int(.045*sr)):min(len(audio),idx[-1]+int(.1*sr))]
 # natural short pause between narrative scenes, round to 24 fps exactly
 dur=round((len(audio)/sr+.56)*24)/24
 b=np.zeros(round(dur*sr),np.float32);n=min(len(audio),len(b)-int(.15*sr));b[int(.15*sr):int(.15*sr)+n]=audio[:n]
 tmp=dest.with_suffix('.tmp')
 with wave.open(str(tmp),'wb') as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes((np.clip(b,-1,1)*32767).astype('<i2').tobytes())
 tmp.rename(dest)
 print(i,round(dur,2),flush=True)
