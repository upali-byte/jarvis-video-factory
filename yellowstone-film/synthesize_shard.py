import sys,os,time,json,re,wave,math
sys.path.insert(0,'tts/pkgs')
import numpy as np,onnxruntime as rt
from kokoro_onnx import Kokoro
opt=rt.SessionOptions();opt.intra_op_num_threads=4;opt.inter_op_num_threads=1
sess=rt.InferenceSession('tts/kokoro-v1.0.onnx',sess_options=opt,providers=['CPUExecutionProvider'])
k=Kokoro.from_session(sess,'tts/voices-v1.0.bin')
os.makedirs('voice',exist_ok=True)
paras=[p.strip() for p in open('narration.txt').read().split('\n\n') if p.strip()]
all_blocks=[]
for pidx,p in enumerate(paras):
 sentences=re.split(r'(?<=[.!?])\s+',p)
 group=[]
 for sentence in sentences:
  if group and sum(len(v.split()) for v in group)+len(sentence.split())>38:
   all_blocks.append((pidx,' '.join(group)));group=[]
  group.append(sentence)
 if group:all_blocks.append((pidx,' '.join(group)))
shard=int(os.environ['SHARD']); nshards=5
rows=[];offset=0
for i,(pidx,text) in enumerate(all_blocks):
 if i % nshards != shard: continue
 dest=f'voice/{i:03}.wav'
 if not os.path.exists(dest):
  # consistent synthetic voice, modest pace variation based on narrative beat
  speed=.94 if pidx in (0,1,2,8,9,15,16) else .97
  synth=text.replace('Taq polymerase','Tack polymerase').replace('PCR','P C R').replace('DNA','D N A')
  a,sr=k.create(synth,'bm_george',speed=speed,lang='en-gb',sentence_pause=.24,clause_pause=.08)
  a=np.asarray(a).astype(float)
  a[:min(100,len(a))]*=np.linspace(0,1,min(100,len(a)));a[-min(150,len(a)):]*=np.linspace(1,0,min(150,len(a)))
  pause=.40 if i+1==len(all_blocks) or all_blocks[i+1][0]!=pidx else .20
  a=np.concatenate([a,np.zeros(int(pause*sr))])
  with wave.open(dest,'wb') as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes((np.clip(a,-.999,.999)*32767).astype('<i2').tobytes())
 with wave.open(dest,'rb') as w: dur=w.getnframes()/w.getframerate()
 rows.append({'i':i,'paragraph':pidx,'text':text,'file':dest,'start':offset,'duration':dur});offset+=dur
 open(f'shard-{shard}.json','w').write(json.dumps(rows,indent=2));print(i,pidx,round(dur,2),round(offset,2),text[:70],flush=True)
print('TOTAL seconds',offset,'blocks',len(rows),flush=True)
