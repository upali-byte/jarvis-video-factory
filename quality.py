"""Inspect decoded frames and audio before a draft can leave the runner."""
import json
import re
import subprocess
from pathlib import Path

def inspect_cut(path, seconds, cues, shots, production):
    def check(condition, message):
        if not condition:
            raise ValueError(message)

    probe = subprocess.check_output([
        'ffprobe','-v','error','-show_streams','-of','json',str(path)])
    streams = json.loads(probe)['streams']
    v, a = streams
    check((v['codec_name'],v['width'],v['height'],v['r_frame_rate'],a['codec_name'])
          == ('h264',1080,1920,'30/1','aac'), 'Format mismatch')
    check(max(abs(float(s['duration'])-seconds) for s in streams)<.15, 'A/V drift')
    check(shots==6 and (not production or 18<=round(seconds,3)<=24), 'Duration or cut count')
    prev=0
    for start,end,words in cues:
        check(abs(start-prev)<.001 and end>start and 1<=len(words.split())<=5,'Caption timing')
        prev=end
    check(abs(prev-seconds)<.001,'Incomplete captions')
    scan=subprocess.run([
        'ffmpeg','-nostats','-hide_banner','-xerror','-i',str(path),
        '-vf','blackdetect=d=0.02:pix_th=0.06:pic_th=0.98',
        '-af','silencedetect=n=-48dB:d=0.25,volumedetect',
        '-f','null','-'],check=True,stderr=subprocess.PIPE,text=True).stderr
    quiet=max([float(x) for x in re.findall(r'silence_duration: ([\d.]+)',scan)],default=0)
    peak=float(re.search(r'max_volume: (-?[\d.]+) dB',scan).group(1))
    check('black_start:' not in scan,'Black frame detected')
    check(quiet<(1.2 if production else 2.5) and -25<peak<=0,'Check narration levels')
    report=dict(width=v["width"],height=v["height"],seconds=round(seconds,3),cuts=shots,cues=len(cues),black_intervals=0,
                longest_silence_seconds=quiet,peak_dbfs=peak,
                video_frames=int(v['nb_frames']),av_difference_ms=round(abs(float(v['duration'])-float(a['duration']))*1000))
    print('Media checks',json.dumps(report))
    Path(path).with_name('quality.json').write_text(json.dumps(report,indent=2))
    return report
