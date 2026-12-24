"""Local documentary checkpoints. Never uploads, generates audio or changes credentials.

Run gate VIDEO MANIFEST; exit 2 on a blocked release. The evidence ledger and
independent review are required; measurements are not subjective quality scores.
"""
import argparse, hashlib, json, math, os, re, subprocess, tempfile
from pathlib import Path
WEIGHTS={"research":25,"storytelling":15,"authenticity":15,"cinematography":10,"narration":10,"sound":10,"editing":5,"engagement":5,"copyright_ethics":5}
REQUIRED_REVIEW=("factual","rights","visual_sequence","complete_audio","caption_sync","accessibility","branding","publication_approval")
def sha(path):
 h=hashlib.sha256()
 with open(path,"rb") as f:
  for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
 return h.hexdigest()
def atomic_json(path,obj):
 p=Path(path);p.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.NamedTemporaryFile(mode="w",dir=p.parent,delete=False,encoding="utf-8") as f:
  json.dump(obj,f,indent=2); f.write("\n"); name=f.name
 os.replace(name,p)
def snapshot(paths):return {str(p):sha(p) for p in paths}
def checkpoint(path,stage,inputs,outputs):
 p=Path(path); state=json.loads(p.read_text()) if p.exists() else {"stages":{}}
 state["stages"][stage]={"inputs":snapshot(inputs),"outputs":snapshot(outputs)}
 atomic_json(p,state)
def reusable(path,stage,inputs,outputs):
 try:
  old=json.loads(Path(path).read_text())["stages"][stage]
  return old=={"inputs":snapshot(inputs),"outputs":snapshot(outputs)}
 except (FileNotFoundError,KeyError,ValueError):return False
def ledger_errors(m,duration):
 e=[];shots=m.get("shots",[]);end=0
 if not shots:return ["missing shot/evidence ledger"]
 for q in shots:
  try:
   st,en=float(q["start"]),float(q["end"])
   if abs(st-end)>.05 or en<=st:e.append("gap, overlap or invalid shot")
   end=en
   if not q.get("claim_sources"):e.append("missing claim evidence")
   if q.get("kind") not in ("archive","original_graphic","reconstruction","document"):e.append("unknown visual provenance")
   if q.get("kind") in ("archive","document"):
    if not q.get("source_url") or not q.get("rights_basis") or not q.get("rights_evidence"):e.append("unverified rights")
   if q.get("kind")=="reconstruction" and not q.get("visible_label"):e.append("unlabeled reconstruction")
  except (KeyError,TypeError,ValueError):e.append("malformed shot")
 if abs(end-duration)>.1:e.append("ledger duration mismatch")
 return sorted(set(e))
def review_errors(m,video_sha):
 e=[];r=m.get("review",{}); flags=r.get("checks",{})
 if r.get("video_sha256")!=video_sha:e.append("review not bound to rendered version")
 if not r.get("independent_reviewer"):e.append("independent reviewer missing")
 for k in REQUIRED_REVIEW:
  q=flags.get(k,{})
  if q.get("status")!="pass" or not q.get("evidence"):e.append("review not evidenced: "+k)
 if r.get("critical_errors"):e.append("critical issues remain")
 scores=r.get("scores")
 if not isinstance(scores,dict):e.append("evidence-based score unavailable")
 else:
  for k,w in WEIGHTS.items():
   q=scores.get(k,{})
   v=q.get("points")
   if not isinstance(v,(int,float)) or not 0<=v<=w or not q.get("evidence"):e.append("missing or invalid evidence score: "+k)
  if not e and sum(q["points"] for q in scores.values())<95:e.append("review below 95")
 return e
def run(args):return subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,check=False)
def inspect(video,m):
 path=str(video); errors=[]; report={"video_sha256":sha(path)}
 p=run(["ffprobe","-v","error","-show_streams","-show_format","-of","json",path])
 if p.returncode:return {**report,"release":"BLOCK","errors":["ffprobe could not open media"]}
 data=json.loads(p.stdout);stream=data["streams"];v=next((x for x in stream if x["codec_type"]=="video"),None);a=next((x for x in stream if x["codec_type"]=="audio"),None)
 duration=float(data["format"]["duration"]);report["duration_seconds"]=duration
 if v:
  w,h=v["width"],v["height"]; report.update(width=w,height=h,frame_rate=v["avg_frame_rate"],codec=v["codec_name"])
  target=m.get("target",{}); req=tuple(target.get("dimensions",[1080,1920]))
  if (w,h)!=req:errors.append("wrong dimensions")
  if abs(duration-float(target.get("duration_seconds",duration)))>.1:errors.append("duration mismatch")
  n,d=map(float,v["avg_frame_rate"].split("/"))
  if d==0 or n/d<24:errors.append("frame rate below 24")
 else:errors.append("no video stream")
 # Decode all frames and scan for unintentional black intervals.
 dec=run(["ffmpeg","-v","info","-xerror","-i",path,"-map","0:v:0","-vf","blackdetect=d=0.1:pix_th=0.05:pic_th=0.98","-an","-f","null","-"])
 report["video_decode_ok"]=dec.returncode==0
 report["black_intervals"]=re.findall(r"black_start:([\d.]+) black_end:([\d.]+) black_duration:([\d.]+)",dec.stderr)
 if dec.returncode:errors.append("video decode failed")
 if report["black_intervals"]:errors.append("black intervals require review")
 report["audio_present"]=bool(a)
 if not a:errors.append("missing audio")
 else:
  aud=run(["ffmpeg","-v","info","-xerror","-i",path,"-map","0:a:0","-af","silencedetect=n=-50dB:d=0.6,loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json","-vn","-f","null","-"])
  report["audio_decode_ok"]=aud.returncode==0
  report["silence_intervals"]=re.findall(r"silence_start: ([\d.-]+)|silence_end: ([\d.-]+)",aud.stderr)
  try:
   j=json.loads(aud.stderr[aud.stderr.rfind("{"):aud.stderr.rfind("}")+1]);report["integrated_lufs"]=float(j["input_i"]);report["true_peak_db"]=float(j["input_tp"])
   if not -19<=report["integrated_lufs"]<=-13 or report["true_peak_db"]>-1:errors.append("loudness/peak outside review target")
  except (ValueError,KeyError):errors.append("audio loudness unverified")
  if aud.returncode:errors.append("audio decode failed")
  if report["silence_intervals"]:errors.append("silence detected; human review required")
 errors+=ledger_errors(m,duration)+review_errors(m,report["video_sha256"])
 report["errors"]=errors;report["release"]="BLOCK" if errors else "ELIGIBLE_FOR_MANUAL_RELEASE"
 return report
def main():
 ap=argparse.ArgumentParser();ap.add_argument("video");ap.add_argument("manifest");ap.add_argument("--report",default="review.json");args=ap.parse_args()
 m=json.loads(Path(args.manifest).read_text());r=inspect(args.video,m);atomic_json(args.report,r);print(json.dumps(r,indent=2));return 2 if r["release"]=="BLOCK" else 0
if __name__=="__main__":raise SystemExit(main())
