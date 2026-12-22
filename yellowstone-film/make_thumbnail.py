import subprocess
from PIL import Image,ImageDraw,ImageFont,ImageOps,ImageEnhance
subprocess.run(['ffmpeg','-v','error','-y','-ss','15','-i','../voice-test/media/overlook.webm','-frames:v','1','thumb-source.jpg'],check=True)
im=ImageOps.fit(Image.open('thumb-source.jpg').convert('RGB'),(1280,720));im=ImageEnhance.Color(im).enhance(1.22);im=ImageEnhance.Contrast(im).enhance(1.13)
overlay=Image.new('RGBA',im.size,(0,0,0,0));d=ImageDraw.Draw(overlay)
for y in range(720):d.line((0,y,1280,y),fill=(6,12,19,int(220*max(0,(y-320)/400)**1.5)))
im=Image.alpha_composite(im.convert('RGBA'),overlay);d=ImageDraw.Draw(im)
f=lambda x:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',x)
d.rectangle((42,36,50,105),fill='#efbc67');d.text((63,40),'YELLOWSTONE',font=f(29),fill='#ffffff',stroke_width=1,stroke_fill='#101c25')
d.text((43,493),'LIFE THAT',font=f(86),fill='#ffffff',stroke_width=2,stroke_fill='#0b1620');d.text((43,589),'CHANGED SCIENCE',font=f(68),fill='#ffcd79',stroke_width=2,stroke_fill='#0b1620');im.convert('RGB').save('Yellowstone-Thumbnail.jpg',quality=93)
