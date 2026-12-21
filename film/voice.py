import numpy as np
from kokoro_onnx import Kokoro

def narrator():
    k=Kokoro('voice.onnx','voices.bin')
    session=k.sess
    types={'tensor(float)':np.float32,'tensor(int64)':np.int64,'tensor(int32)':np.int32}
    inputs={i.name:types[i.type] for i in session.get_inputs()}
    # Read the graph's declared types instead of assuming speed is integer.
    class TypedSession:
        def __getattr__(self,name):
            return getattr(session,name)
        def run(self,names,values):
            values["speed"]=np.array([.95],dtype=np.float32)
            return session.run(names,{key:np.asarray(value,dtype=inputs[key]) for key,value in values.items()})
    k.sess=TypedSession()
    return k

def speak(k,line):
    a,s=k.create(line,voice='am_michael',speed=.95,lang='en-us')
    a=np.array(a).flatten()
    if s!=24000 or not np.isfinite(a).all() or np.max(abs(a))<.02:
        raise ValueError('Speech signal')
    return a

if __name__=='__main__':
    k=narrator()
    a=speak(k,'Imagine walking through a forest and finding a straight line in the ground. How far would you follow it?')
    print('Voice duration',len(a)/24000)
