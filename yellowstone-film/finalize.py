import json,os,time,subprocess,glob,wave
def run(cmd):
 print('RUN',cmd[0],cmd[-1],flush=True);subprocess.run(cmd,check=True)
while not (os.path.isfile('render-cuts.log') and 'ALL CUTS READY' in open('render-cuts.log').read()):
 if os.path.exists('render-cuts.log') and 'Traceback' in open('render-cuts.log').read():raise RuntimeError('render-cuts failed; read log')
 time.sleep(8)
rows=json.load(open('narration-timing.json'));dur=rows[-1]['start']+rows[-1]['duration'];print('duration',dur,flush=True)
open('voiceconcat.txt','w').write('\n'.join("file '"+os.path.abspath(x['file'])+"'" for x in rows))
run(['ffmpeg','-y','-v','error','-f','concat','-safe','0','-i','voiceconcat.txt','-c','copy','voice-total.wav'])
run(['ffmpeg','-y','-v','error','-f','concat','-safe','0','-i','cuts.txt','-c','copy','visuals-with-location-audio.mp4'])
# Pre-level each stem. Music is original and falls away below narration. Peak headroom retained.
run(['ffmpeg','-y','-v','error','-i','voice-total.wav','-af','highpass=f=75,acompressor=threshold=0.10:ratio=1.6:attack=25:release=200,loudnorm=I=-18:TP=-2.5:LRA=5,aresample=48000','-ac','2','voice-master.wav'])
run(['ffmpeg','-y','-v','error','-i','score-original.wav','-af',f'loudnorm=I=-32:TP=-10:LRA=7,aresample=48000,atrim=duration={dur},afade=t=in:st=0:d=2,afade=t=out:st={max(0,dur-4)}:d=4','music-bed.wav'])
run(['ffmpeg','-y','-v','error','-i','visuals-with-location-audio.mp4','-vn','-af',f'highpass=f=100,lowpass=f=4500,volume=0.50,atrim=duration={dur},apad','-t',str(dur),'location-bed.wav'])
run(['ffmpeg','-y','-v','error','-i','voice-master.wav','-i','music-bed.wav','-i','location-bed.wav','-filter_complex',f'[0:a][1:a][2:a]amix=inputs=3:duration=first:normalize=0,loudnorm=I=-17:TP=-1.5:LRA=7,aresample=48000,atrim=duration={dur}[a]','-map','[a]','-c:a','aac','-b:a','192k','mix-final.m4a'])
run(['ffmpeg','-y','-v','error','-i','visuals-with-location-audio.mp4','-i','mix-final.m4a','-map','0:v:0','-map','1:a:0','-c','copy','-movflags','+faststart','-t',str(dur),'Yellowstone-How-Life-Changed-Science.mp4'])
print('FINAL MOVIE READY',flush=True)
