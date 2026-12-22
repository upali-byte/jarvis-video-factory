import json,os,re,subprocess
p='Yellowstone-How-Life-Changed-Science.mp4'
rows=json.load(open('narration-timing.json'))
d=rows[-1]['start']+rows[-1]['duration']
probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',p]))
assert abs(float(probe['format']['duration'])-d)<1.0
assert {s['codec_type'] for s in probe['streams']}=={'video','audio'}
assert os.path.exists('Yellowstone.en.srt') and os.path.getsize('Yellowstone.en.srt')>1000
subprocess.run(['ffmpeg','-v','error','-i',p,'-f','null','-'],check=True)
r=subprocess.run(['ffmpeg','-hide_banner','-i',p,'-vf','blackdetect=d=0.25:pix_th=0.12','-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True,check=True)
ls=r.stderr.splitlines();black=[s for s in ls if 'black_start:' in s]
tail=ls[-18:]
summary={'duration':d,'bytes':os.path.getsize(p),'resolution':[(s.get('width'),s.get('height')) for s in probe['streams'] if s['codec_type']=='video'],'shots':len(json.load(open('cut-manifest.json'))),'black_segments':black,'audio_summary':tail,'caption_qa':json.load(open('caption-qa.json'))}
open('QA.json','w').write(json.dumps(summary,indent=2))
print(json.dumps({k:v for k,v in summary.items() if k!='caption_qa'},indent=2))
assert not black,black
subprocess.run(['ffmpeg','-v','error','-y','-i',p,'-vf','fps=1/20,scale=320:180,tile=4x5','-frames:v','1','contact-sheet.jpg'],check=True)
