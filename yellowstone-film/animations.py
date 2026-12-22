import math,random,subprocess
from PIL import Image,ImageDraw,ImageFont
W,H,FPS=1280,720,24
ROOT='/usr/share/fonts/truetype/dejavu/'
def f(s,b=False):return ImageFont.truetype(ROOT+('DejaVuSans-Bold.ttf' if b else 'DejaVuSans.ttf'),s)
def base(title,subtitle):
 im=Image.new('RGB',(W,H),(11,21,33));d=ImageDraw.Draw(im)
 d.rectangle((0,0,W,6),fill=(211,169,92));d.text((58,40),title,font=f(40,True),fill=(240,246,248));d.text((58,93),subtitle,font=f(20),fill=(166,186,202));d.text((58,675),'Conceptual illustration · not to scale',font=f(18),fill=(160,175,188))
 return im
def ease(x):x=max(0,min(x,1)); return x*x*(3-2*x)
def pill(d,xy,t,col):
 x,y=xy;tw=d.textbbox((0,0),t,font=f(25,True))[2];d.rounded_rectangle((x,y,x+tw+34,y+46),radius=9,fill=(17,29,43),outline=col,width=2);d.text((x+17,y+9),t,font=f(25,True),fill=(244,248,249))
def encode(name,dur,frame):
 p=subprocess.Popen(['ffmpeg','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-an','-c:v','libx264','-threads','2','-preset','veryfast','-crf','20','-pix_fmt','yuv420p','-movflags','+faststart',name],stdin=subprocess.PIPE,stderr=subprocess.DEVNULL)
 for i in range(FPS*dur):p.stdin.write(frame(i/FPS).tobytes())
 p.stdin.close();assert p.wait()==0
# rings reveal diagram (not a native view)
def colors(t):
 im=base('COLOUR IS A MAP OF LIFE','GRAND PRISMATIC SPRING  /  HEAT-ADAPTED MICROBIAL COMMUNITIES');d=ImageDraw.Draw(im)
 cx,cy=520,398
 for rx,ry,col in [(370,226,(130,60,34)),(325,197,(201,94,39)),(275,164,(223,158,48)),(218,132,(217,202,85)),(180,105,(39,165,190)),(150,82,(30,107,154)),(106,58,(21,71,134))]:
  q=ease(t/.7+rx/500);d.ellipse((cx-rx*q,cy-ry*q,cx+rx*q,cy+ry*q),fill=col)
 # concentric moving zones with thin strokes
 for k in range(5):
  p=ease((t-1)/3);rx=150+k*41;ry=rx*.6;th=(t*.45+k)*1.2
  x=cx+rx*math.cos(th);y=cy+ry*math.sin(th);d.ellipse((x-4,y-4,x+4,y+4),fill=(235,231,178))
 if t>1:
  pill(d,(855,215),'Blue center',(68,186,226));d.line([(855,239),(763,239),(550,355)],fill=(101,203,235),width=3)
  d.text((873,266),'Light in deep, clear water',font=f(20),fill=(166,186,202))
 if t>4:
  pill(d,(850,371),'Yellow zone',(223,199,81));d.line([(850,394),(750,394),(715,385)],fill=(223,199,81),width=3)
 if t>7:
  pill(d,(850,488),'Orange / brown',(231,135,63));d.line([(850,510),(790,510),(772,486)],fill=(231,135,63),width=3)
  d.text((870,548),'Cooler margins',font=f(20),fill=(166,186,202))
 return im
# conceptual microbe, signal that enzymes adapted to heat
def microbe(t):
 im=base('LIFE AT THE LIMIT','THERMUS AQUATICUS  /  A HEAT-LOVING BACTERIUM');d=ImageDraw.Draw(im)
 rng=random.Random(7)
 for i in range(50):
  x=(rng.randint(70,1210)+t*10)%1210;y=rng.randint(170,610)+math.sin(t+i)*6;r=2+i%6;d.ellipse((x-r,y-r,x+r,y+r),fill=(37,74,78))
 cx,cy=460,388
 d.rounded_rectangle((cx-210,cy-102,cx+210,cy+102),radius=102,fill=(23,92,88),outline=(70,195,156),width=7)
 d.rounded_rectangle((cx-193,cy-85,cx+193,cy+85),radius=85,outline=(54,141,124),width=3)
 pts=[(cx-130+j*8,cy+35*math.sin(j*.6+t*.4)) for j in range(33)];d.line(pts,fill=(220,177,84),width=5)
 for i in range(13):
  x=cx-145+(i*47)%300;y=cy+((i*41)%106)-53
  d.ellipse((x-7,y-7,x+7,y+7),fill=(104,198,153))
 for i in range(5):
  x=cx-160+i*80;y=cy+150-((t*35+i*9)%60)
  d.line((x,y+35,x,y),fill=(236,134,65),width=3);d.polygon([(x,y-5),(x-6,y+6),(x+6,y+6)],fill=(236,134,65))
 if t>1.0:
  pill(d,(770,272),'A heat-adapted cell',(70,195,156));d.line([(770,295),(672,295),(630,337)],fill=(70,195,156),width=3)
 if t>5.0:
  pill(d,(740,455),'Heat-tolerant enzymes',(225,177,84));d.line([(740,480),(652,480),(630,422)],fill=(225,177,84),width=3)
 d.text((210,560),'Hot-spring environment',font=f(24),fill=(236,148,80));return im
def timeline(t):
 im=base('THE DISCOVERY','FROM A YELLOWSTONE HOT SPRING TO GENETIC RESEARCH');d=ImageDraw.Draw(im)
 d.line([(145,372),(1120,372)],fill=(67,93,111),width=5)
 q=ease(t/8);d.line([(145,372),(145+975*q,372)],fill=(218,169,88),width=5)
 for cx,year,sub,trigger in [(195,'1966','Brock discovers T. aquaticus',0),(685,'1980s','Heat-stable enzyme aids PCR',4.0),(1068,'TODAY','A central research tool',8)]:
  if t<trigger:continue
  d.ellipse((cx-12,360,cx+12,384),fill=(226,181,94));tw=d.textbbox((0,0),year,font=f(54,True))[2];d.text((cx-tw/2,247),year,font=f(54,True),fill=(237,244,248))
  for i,l in enumerate(sub.split(' ',2)):
   pass
  # wrap at word boundary manually
  words=sub.split();lines=['']
  for w in words:
   if len(lines[-1])+len(w)>23:lines.append(w)
   else:lines[-1]+=(' ' if lines[-1] else '')+w
  for i,l in enumerate(lines):
   tw=d.textbbox((0,0),l,font=f(22))[2];d.text((cx-tw/2,418+i*29),l,font=f(22),fill=(173,192,206))
 return im
def dna(t):
 im=base('A TINY SAMPLE BECOMES MANY COPIES','WHY HEAT-TOLERANT ENZYMES MATTER');d=ImageDraw.Draw(im)
 def helix(cx,cy,s,phase):
  p1=[];p2=[]
  for j in range(31):
   xx=cx+(j-15)*6*s;yy=cy+15*s*math.sin(j*.42+phase)
   p1.append((xx,yy));p2.append((xx,2*cy-yy))
  for j in range(0,len(p1),3):d.line([p1[j],p2[j]],fill=(90,118,144),width=max(1,int(3*s)))
  d.line(p1,fill=(72,188,210),width=max(2,int(5*s)));d.line(p2,fill=(224,176,82),width=max(2,int(5*s)))
 helix(210,360,1.1,t*.6)
 d.line([(335,360),(420,360)],fill=(181,199,209),width=3);d.polygon([(420,360),(407,352),(407,368)],fill=(181,199,209))
 if t>2:
  for yy in [311,408]:helix(525,yy,.85,t*.6)
 if t>5:
  d.line([(640,360),(725,360)],fill=(181,199,209),width=3);d.polygon([(725,360),(712,352),(712,368)],fill=(181,199,209))
  for yy in [245,318,391,464]:helix(835,yy,.70,t*.6)
 if t>9:
  d.text((1050,338),' +',font=f(58,True),fill=(225,179,83))
  d.text((1000,407),'many more',font=f(21),fill=(173,192,206))
 for x,label in [(124,'Starting DNA'),(413,'Copies'),(758,'More copies')]:
  d.text((x,542),label,font=f(22,True),fill=(180,198,211))
 return im
for filename,duration,frame in [('color-motion.mp4',12,colors),('microbe-motion.mp4',14,microbe),('timeline-motion.mp4',13,timeline),('dna-motion.mp4',13,dna)]:
 encode(filename,duration,frame);print(filename,flush=True)
