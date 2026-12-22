import json,subprocess,os,concurrent.futures,urllib.parse,hashlib
rows=json.load(open('sources-hd.json'))
assets={r['path']:r['source'] for r in rows if r.get('source')}
def wiki(title):
 t=title.replace(' ','_');h=hashlib.md5(t.encode()).hexdigest();return f'https://upload.wikimedia.org/wikipedia/commons/{h[0]}/{h[:2]}/{urllib.parse.quote(t,safe="()_-.,")}'
assets.update({
 '../voice-test/media/overlook.webm':wiki('Grand Prismatic Spring (timelapse).webm'),
 '../voice-test/media/lower.mp4':'https://www.nps.gov/nps-audiovideo/legacy/yell/7FA88D51-155D-451F-679C3AC98129553F/yell-LGBasin00568MTS_1280x720.mp4',
 'stills/brock-1967.jpg':'https://d9-wret.s3.us-west-2.amazonaws.com/assets/palladium/production/s3fs-public/img7977.jpg',
 'stills/mushroom-pool.jpg':'https://d9-wret.s3.us-west-2.amazonaws.com/assets/palladium/production/s3fs-public/media/images/MushroomPool.JPG',
 'stills/mats.jpg':'https://d9-wret.s3.us-west-2.amazonaws.com/assets/palladium/production/s3fs-public/media/images/grandRunoff.jpg',
 'stills/thermophiles.jpg':'https://www.nps.gov/articles/images/yellthermophilic1.jpg',
 'stills/mushroom-nps.jpg':'https://www.nps.gov/articles/images/yellthermophilic3.jpg',
 'stills/lab-1980.jpg':wiki('Laboratory (2).jpg'),
 'stills/pcr-machine.jpg':wiki('Whitney Genetics Lab PCR Machine (22495358393).jpg'),
 'stills/pcr-2020.jpg':wiki('2020Sept26-BioFire-Waldron-HR.jpg'),
 'stills/bacterial-mat.jpg':wiki('Bacterial mat at Grand Prismatic (52872718131).jpg'),
 'more/stock-lab.webm':wiki('Stock lab footage.webm'),
 'more/microscope.webm':wiki('Using a Microscope - Work by the C3BC consortium - CC-BY-3.0.webm')
})
def get(item):
 path,url=item
 os.makedirs(os.path.dirname(path),exist_ok=True)
 subprocess.run(['curl','-fLsS','--retry','2','--max-time','150','-A','YellowstoneDocumentaryProject/1.0 (educational source media; Wikimedia reuse)',url,'-o',path],check=True)
 if path.endswith('.jpg'):
  from PIL import Image
  with Image.open(path) as im: im.verify()
 else:
  subprocess.run(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=codec_name,width,height','-of','csv=p=0',path],check=True)
 print(path,os.path.getsize(path),flush=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as e: list(e.map(get,assets.items()))
with open('asset-urls.json','w') as f:json.dump(assets,f,indent=2)
