# Original instrumental score: sparse felt piano, warm strings, restrained dynamics.
import ctypes as C, math, wave, random, numpy as np
L=C.CDLL('libfluidsynth.so.3')
def func(name,restype,*args):
 f=getattr(L,name);f.restype=restype;f.argtypes=list(args);return f
P=C.c_void_p;I=C.c_int;D=C.c_double
settings=func('new_fluid_settings',P)()
func('fluid_settings_setnum',I,P,C.c_char_p,D)(settings,b'synth.sample-rate',48000.)
func('fluid_settings_setnum',I,P,C.c_char_p,D)(settings,b'synth.gain',.6)
s=func('new_fluid_synth',P,P)(settings)
sf=func('fluid_synth_sfload',I,P,C.c_char_p,I)(s,b'/usr/share/sounds/sf2/TimGM6mb.sf2',1)
sel=func('fluid_synth_program_select',I,P,I,I,I,I)
for ch,program in [(0,0),(1,48),(2,42),(3,8)]:sel(s,ch,sf,0,program)
on=func('fluid_synth_noteon',I,P,I,I,I);off=func('fluid_synth_noteoff',I,P,I,I)
write=func('fluid_synth_write_s16',I,P,I,P,I,I,P,I,I)
# Cue palette: evolving minor-to-major harmony. Short melodic motifs only between long chords.
dur=460;beat=60/72;events=[];rng=random.Random(26)
def note(t,ch,n,v,length):
 if t>dur:return
 events.append((t,1,ch,n,v));events.append((min(t+length,dur),0,ch,n,0))
progressions=[
 [[48,55,60,63],[44,51,56,60],[51,58,63,67],[46,53,58,62]],
 [[48,55,60,67],[43,50,55,63],[44,51,56,60],[46,53,58,65]],
 [[51,58,63,67],[46,53,58,62],[48,55,60,63],[44,51,56,60]],
 [[48,55,60,63],[44,51,56,60],[51,58,63,67],[46,53,58,62]]
]
for bar in range(int(dur/(4*beat))+1):
 t=bar*4*beat;section=min(3,int(t/115));chord=progressions[section][bar%4]
 # quiet or silence during key science exposition
 intensity=.72 if 155<t<285 else 1.0
 for q in chord[:3]:note(t,1,q,round(28*intensity),3.8*beat)
 if bar%2==0:note(t,2,chord[0]-12,round(26*intensity),3.6*beat)
 pattern=[(0,2),(1.5,3),(2.75,1)] if bar%4 in (0,2) else [(0,3),(2.25,2)]
 for b,k in pattern:
  if (bar%7)==6:continue
  note(t+b*beat,0,chord[k]+12,round((42+rng.randint(-6,5))*intensity),1.8*beat)
 if bar%8==0:note(t+.65*beat,3,chord[3]+12,21,1.2*beat)
events.sort();pos=0
with wave.open('score-original.wav','wb') as out:
 out.setnchannels(2);out.setsampwidth(2);out.setframerate(48000)
 for t,typ,ch,n,v in events+[(dur,0,0,0,0)]:
  target=int(t*48000)
  while pos<target:
   count=min(target-pos,48000);buf=np.empty(count*2,dtype=np.int16)
   write(s,count,buf.ctypes.data,0,2,buf.ctypes.data,1,2);out.writeframes(buf.tobytes());pos+=count
  if typ:on(s,ch,n,v)
  else:off(s,ch,n)
print('score',pos/48000)
