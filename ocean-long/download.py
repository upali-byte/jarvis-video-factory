from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
import urllib.request,urllib.parse,re,os,subprocess,json
from pathlib import Path
class Links(HTMLParser):
 def __init__(self):super().__init__();self.lst=[];self.cur=None
 def handle_starttag(self,tag,attrs):
  if tag=='a':self.cur=[dict(attrs).get('href',''),'']
 def handle_data(self,d):
  if self.cur:self.cur[1]+=d
 def handle_endtag(self,tag):
  if tag=='a' and self.cur:self.lst.append(self.cur);self.cur=None
def one(line):
 name,page,credit=line.split('\t');dest=Path('assets')/(name+'.mp4')
 try:
  data=urllib.request.urlopen(page,timeout=45).read().decode('utf8','replace')
  h=Links();h.feed(data)
  opts=[(urllib.parse.urljoin(page,x),t) for x,t in h.lst if re.search(r'\.mp4(?:\?|$)',x,re.I)]
  hd=[x for x,t in opts if 'HD version' in t or 'largest version' in t]
  if not hd:hd=[x for x,t in opts if 'video' in t.lower() or 'version' in t.lower()]
  if not hd:hd=[x for x,t in opts]
  if not hd:return name,{'error':'no mp4','options':opts}
  url=hd[0]
  if not dest.exists():subprocess.run(['curl','-fsSL','--max-time','300','--retry','1',url,'-o',str(dest)],check=True)
  meta=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration:stream=width,height,codec_type','-of','json',str(dest)]))
  result={'page':page,'credit':credit,'url':url,'duration':float(meta['format']['duration']),'width':next(s['width'] for s in meta['streams'] if s['codec_type']=='video'),'bytes':dest.stat().st_size}
  print(name,result['duration'],result['width'],flush=True);return name,result
 except Exception as e:print(name,str(e),flush=True);return name,{'error':str(e)}
lines=Path('assets.tsv').read_text().splitlines()
with ThreadPoolExecutor(max_workers=5) as pool:
 d=dict(pool.map(one,lines))
Path('assets.json').write_text(json.dumps(d,indent=2))
