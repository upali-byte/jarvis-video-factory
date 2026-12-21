from pathlib import Path
import json,os
import numpy as np
import soundfile as sf
from voice import narrator,speak
from concurrent.futures import ThreadPoolExecutor

def parse():
    scenes=[]
    for line in Path('amazon.txt').read_text().splitlines():
        if line.startswith('#'):
            chapter,title,area=map(str.strip,line[1:].split('|'))
            print('Chapter',chapter,title,flush=True)
        elif line.strip():
            visual,label,text=line.split('|')
            scenes.append(dict(chapter=chapter,title=title,area=area,visual=visual,label=label,text=text))
    return scenes

if __name__=='__main__':
    scenes=parse()
    k=narrator()
    rate=24000
    part=int(os.getenv('PART','0'))
    parts=int(os.getenv('PARTS','1'))
    for i,scene in enumerate(scenes):
        if i%parts!=part: continue
        a=speak(k,scene['text'].replace('lidar','lie dar').replace('Upano','Oo pah no').replace('Xingu','Shingoo').replace('Acre','Ah cree').replace('Kuikuro','Kwee koo ro').replace('Llanos de Mojos','Yah nos de Mohos'))
        hot=np.flatnonzero(abs(a)>.004)
        a=a[max(0,hot[0]-2400):hot[-1]+4500]
        if len(a)<rate*2: raise ValueError('Narration length')
        sf.write(f'line{i}.wav',a,rate)
        scene['samples']=len(a)
        if i%8>=4:print('Voice lines',i+1,flush=True)
    secs=sum(x.get('samples',0) for x in scenes)/rate
    print('Voice total',secs,flush=True)
    Path(f'script{part}.json').write_text(json.dumps(scenes,ensure_ascii=False))
