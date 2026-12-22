from PIL import Image,ImageDraw,ImageFont
import math, subprocess, random
W,H=1280,720;FPS=24;DUR=13
fontbase='/usr/share/fonts/truetype/dejavu/'
f=lambda size,b=False:ImageFont.truetype(fontbase+('DejaVuSans-Bold.ttf' if b else 'DejaVuSans.ttf'),size)
ftitle=f(40,True); fsmall=f(20); ftag=f(18,True);fn=f(25,True)
def ease(x): x=max(0,min(x,1)); return x*x*(3-2*x)
def polyline(points,t):
 d=[];dist=0
 for a,b in zip(points,points[1:]):
  l=math.dist(a,b);d.append(l);dist+=l
 q=(t%1)*dist
 for (a,b),l in zip(zip(points,points[1:]),d):
  if q<=l:return (a[0]+(b[0]-a[0])*q/l,a[1]+(b[1]-a[1])*q/l)
  q-=l
 return points[-1]
bg=Image.new('RGB',(W,H),(11,21,33));b=ImageDraw.Draw(bg)
b.rectangle((0,0,W,6),fill=(210,169,92))
# surface profile, rock strata
surf=[(0,247),(145,237),(230,245),(340,221),(478,234),(570,258),(770,258),(850,229),(1010,235),(1120,212),(1280,231)]
b.polygon(surf+[(1280,720),(0,720)],fill=(63,51,53))
for y,col in [(325,(72,55,57)),(405,(83,60,56)),(500,(99,62,53)),(590,(117,65,49))]:
 pts=[(x,y+int(13*math.sin(x/180+y))) for x in range(0,W+1,64)]
 b.polygon(pts+[(W,H),(0,H)],fill=col)
rng=random.Random(27)
for _ in range(180):
 x=rng.randrange(W);y=rng.randrange(270,710);b.line((x,y,x+rng.randrange(7,35),y+rng.randrange(-5,6)),fill=(101,76,65),width=1)
# central pool, open conduit; magmatic region below separate from the groundwater.
b.rounded_rectangle((405,246,870,270),radius=12,fill=(44,159,183));b.ellipse((574,235,710,268),fill=(72,187,203))
b.polygon([(632,265),(670,265),(689,366),(644,444),(716,530),(682,567),(608,466),(643,378)],fill=(43,52,61))
b.ellipse((390,625,860,774),fill=(174,71,42));b.ellipse((485,648,760,760),fill=(223,103,43))
b.text((54,38),'WHERE THE HEAT COMES FROM',font=ftitle,fill=(239,242,245));b.text((54,91),'YELLOWSTONE  /  SIMPLIFIED GEOLOGICAL CROSS-SECTION',font=fsmall,fill=(172,188,199))
b.text((56,681),'Illustration · not to scale',font=fsmall,fill=(207,197,190))
cool=[(179,242),(226,281),(305,338),(383,396),(457,478),(512,523),(565,554)]
hot=[(565,554),(608,528),(629,467),(661,366),(650,276),(720,261),(823,261)]
def label(d,x,y,text,col):
 tw=d.textbbox((0,0),text,font=fn)[2]
 d.rounded_rectangle((x,y,x+tw+35,y+47),radius=9,fill=(13,24,35),outline=col,width=2)
 d.text((x+17,y+10),text,font=fn,fill=(243,245,247))
proc=subprocess.Popen(['ffmpeg','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-an','-c:v','libx264','-threads','2','-preset','veryfast','-crf','20','-pix_fmt','yuv420p','-movflags','+faststart','geology-motion.mp4'],stdin=subprocess.PIPE,stderr=subprocess.DEVNULL)
for idx in range(DUR*FPS):
 t=idx/FPS;img=bg.copy();d=ImageDraw.Draw(img)
 for k in range(8):
  if t>1:
   x=135+k*29;y=139+((t*75+k*17)%75);d.line((x,y,x-4,y+13),fill=(110,196,227),width=3)
 for points,col,start in [(cool,(97,183,225),1.5),(hot,(255,174,86),4.5)]:
  if t<start:continue
  d.line(points,fill=(25,31,43),width=20,joint='curve')
  d.line(points,fill=col,width=4,joint='curve')
  for j in range(9):
   x,y=polyline(points,(t-start)*.22+j/9)
   r=5+(math.sin(t*3+j)+1)*.7
   d.ellipse((x-r,y-r,x+r,y+r),fill=col)
 if t>4:
  for j in range(5):
   x=475+j*66;yy=610-((t*26+j*10)%44)
   d.line((x,yy+25,x,yy),fill=(243,121,62),width=3);d.polygon([(x,yy-5),(x-6,yy+5),(x+6,yy+5)],fill=(243,121,62))
 if t>0.8: label(d,54,155,'Rain & snow',(104,183,224))
 if t>2.5: label(d,80,369,'Cool groundwater',(104,183,224))
 if t>5: label(d,790,440,'Heated water rises',(247,167,78));d.line([(790,464),(711,464),(665,414)],fill=(247,167,78),width=3)
 if t>6.7: label(d,820,174,'Open hot spring',(48,168,192));d.line([(820,220),(820,245)],fill=(48,168,192),width=3)
 if t>4: label(d,840,615,'Magmatic heat',(228,113,61))
 for j in range(10):
  x=590+j*20;yy=235-((t*15+j*9)%80);a=int(80*(1-(235-yy)/80));d.ellipse((x,yy,x+8,yy+17),outline=(130+a,148+a,154+a))
 proc.stdin.write(img.tobytes())
proc.stdin.close()
if proc.wait()!=0:raise SystemExit("render failed")
