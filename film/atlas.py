"""Original moving diagrams. Measurements are explanatory, never survey geometry."""
import math,random,json,textwrap
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont
import numpy as np
from pathlib import Path
from math import sin,cos,pi
W,H=1280,720
gold='#f2c27c'
lime='#b5dfb5'
white='#f8f2dd'
teal='#62c3bc'
dim='#638d83'
ink='#081d22'
@lru_cache(None)
def font(n,serif=False):
    return ImageFont.truetype('DejaVuSerif.ttf' if serif else 'DejaVuSans-Bold.ttf',n)
def tx(d,x,y,txt,n=18,c=white,s=False,anchor='lm'):
    d.text((x,y),txt,font=font(n,s),anchor=anchor,fill=c)
def curve(d,pts,color,width=2):
    d.line(pts,fill=color,width=width,joint='curve')
def box(d,x,y,w,h,c):
    d.rectangle([x,y,x+w,y+h],fill=c)
def dot(d,x,y,r,c=None,o=None,w=1):
    d.ellipse((x-r,y-r,x+r,y+r),fill=c,outline=o,width=w)
def path(d,pts,f,color=gold,width=4):
    t=max(.001,min(.999,f))*(len(pts)-1)
    k=int(t)
    u=t-k
    x,y=pts[k]; a,b=pts[k+1]
    p=(x+u*(a-x),y+u*(b-y))
    curve(d,pts[:k+1]+[p],color,width)
    dot(d,*p,5,white)
def ease(x):
    x=min(1,max(0,x))
    return x*x*(3-2*x)

@lru_cache(12)
def paper(seed):
    r=np.random.default_rng(seed)
    y,x=np.mgrid[:H,:W].astype('float32')
    z=np.zeros_like(x)
    for i,scale in enumerate([10,24,60,145,320]):
        noise=Image.fromarray(r.normal(size=(scale,scale*2)).astype('float32'))
        z+=np.asarray(noise.resize((W,H),Image.Resampling.BICUBIC))/(2.15**i)
    k=np.exp(-((x-870)**2+(y-320)**2)/196000)
    v=(z*.22+.8)*k+.15+(z*6%1<.065)*.16
    rgb=np.array([4,17,21])+v[:,:,None]*[18,48,40]+r.normal(size=(H,W,1))*2.1
    return Image.fromarray(rgb.clip(0,255).astype('uint8'))

@lru_cache(10)
def geography(area):
    im=paper(3).copy()
    d=ImageDraw.Draw(im)
    for x in range(520,1250,48):
        curve(d,[(x,85),(x,620)],'#21423f',1)
    for y in range(92,630,48):
        curve(d,[(510,y),(1235,y)],'#21423f',1)
    def project(lon,lat):
        return (855+(lon+60)*7.3,198-lat*7.3)
    for country in json.loads(Path('land.json').read_text())['features']:
        props=country['properties']
        if props.get('CONTINENT')!='South America':continue
        g=country['geometry']
        for polygon in ([g['coordinates']] if g['type']=='Polygon' else g['coordinates']):
            pts=[project(*xy[:2]) for xy in polygon[0]]
            d.polygon(pts,fill='#638158' if props.get('ADMIN')==area else '#345e50',outline='#9fbaa1')
    tx(d,1080,254,'ATLANTIC',13,dim)
    tx(d,572,390,'PACIFIC',13,dim)
    return im
def mapview(im,d,scene,t):
    area=scene['area']
    im.paste(geography(area))
    data=[(-78.1,-2.4,'ECUADOR'),(-65,-15,'BOLIVIA'),(-73.8,-7.5,'PERU'),(-67.8,-9.7,'ACRE'),(-53.2,-12.5,'UPPER XINGU')]
    j=int(scene['chapter'])
    picks={1:[0],2:[0],6:[1],7:[1],9:[2],10:[3],11:[4]}.get(j,[0,1,3,4])
    for row,i in enumerate(picks):
        lon,lat,name=data[i]
        x,y=855+(lon+60)*7.3,198-lat*7.3
        yy=125+row*87
        path(d,[(x,y),(998,yy),(1030,yy)],ease(t*2.8-.18*row),gold,2)
        dot(d,x,y,6,gold)
        dot(d,x,y,9+(t*42)%22,None,gold)
        tx(d,1040,yy,name,14)
    tx(d,1090,590,'N',16,white,False,'mm')
    curve(d,[(1090,570),(1090,520)],white)
    d.polygon([(1082,535),(1090,512),(1098,535)],gold)
def site(d,key,t,seed):
    r=random.Random(seed)
    a=(seed%5-2)*.18+.12*t
    def xy(x,y,h=0):
        return (860+(x*cos(a)-y*sin(a))*1.10,355+(x*sin(a)+y*cos(a))*.67-h)
    def slab(x,y,w,l,h,top):
        p=[xy(x+u*w,y+v*l) for u,v in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        q=[(u,v-h) for u,v in p]
        d.polygon(p,fill='#132f29')
        for i in (0,1,2,3):
            j=(i+1)%4
            d.polygon([p[i],p[j],q[j],q[i]],fill=['#936941','#684630','#704f33','#866340'][i])
        d.polygon(q,fill=top,outline='#e9c890')
    for i in range(-7,8):
        for line in [[xy(i*45,-330),xy(i*45,330)],[xy(-330,i*45),xy(330,i*45)]]:
            curve(d,line,'#3c6151',1)
    if key in ('town','plaza','road','fields','pyramid'):
        for i in range(185):
            x,y=r.uniform(-305,295),r.uniform(-300,300)
            if abs(x)>205 or abs(y)>218:
                dot(d,*xy(x,y),r.randint(3,9),r.choice(['#274e3d','#427158','#548360']))
        blocks=[(-138,-105,38,66),(0,-177,80,26),(138,-105,38,66),(-138,105,38,66),(0,177,80,26),(138,105,38,66)]
        if key=='fields':
            for i in range(12):
                x=i*31-170
                slab(x,0,12,230,5,'#83a470')
                path(d,[xy(x-15,-226),xy(x-15,226)],t*1.45-i*.035,teal,3)
        elif key=='pyramid':
            for i in range(10):
                w=164-i*15
                p=[xy(w*cos(j*pi/24),w*sin(j*pi/24)+70,17*i) for j in range(49)]
                d.polygon(p,fill='#af814a',outline=gold)
            path(d,[xy(205,70),xy(205,70,170)],ease(t*1.6),white,2)
            if seed//8==6:tx(d,*xy(222,70,95),'22 m',20)
        else:
            for i,(x,y,w,l) in enumerate(blocks):
                slab(x,y,w,l,12+12*ease(3*t-i*.25),'#c6975d')
            path(d,[xy(-320,0),xy(0,0),xy(320,0)],ease(t*1.35),gold,7)
            if key!='road':
                path(d,[xy(0,0),xy(0,-125)],ease((t-.35)*2.1),gold,5)
                d.polygon([xy(x,y) for x,y in [(-92,-123),(92,-123),(92,123),(-92,123)]],outline=white,width=2)
    elif key=='rings':
        for k in range(3):
            x,y=[(-135,-141),(131,-30),(-96,133)][k]
            p=[xy(x+103*cos(i*pi/60),y+103*sin(i*pi/60)) for i in range(121)]
            if k==1:p=[xy(x+u*105,y+v*105) for u,v in [(-1,-1),(1,-1),(1,1),(-1,1),(-1,-1)]]
            curve(d,p,'#071a18',16)
            path(d,p,ease(t*2.2-k*.48),gold,5)
    else:
        hubs=[(-233,-210),(-70,-146),(166,-240),(245,52),(59,93),(-140,176),(124,265)]
        for j,(x,y) in enumerate(hubs):
            for i in range(5):
                pos=xy(x+r.randint(-80,80),y+r.randint(-70,70))
                curve(d,[xy(x,y),pos],dim)
                dot(d,*pos,4,lime)
            dot(d,*xy(x,y),12,ink,gold,2)
        path(d,[xy(*hubs[i]) for i in (0,1,2,3,4,5,6)],ease(t*1.2),gold,3)
        path(d,[xy(*hubs[i]) for i in (1,4,6)],ease(t*1.5),teal,3)

def survey(d,key,t,seed):
    r=random.Random(seed)
    def ground(x):
        return 460+23*sin(x/89+seed)+12*sin(x/35)-56*(690<x<885)
    pts=[(x,ground(x)) for x in range(500,1221,3)]
    for j,c in enumerate(['#3a3026','#59412b','#926a40','#b99453']):
        d.polygon([(x,y+110-35*j) for x,y in pts]+[(1220,606),(500,606)],c)
    if key=='water':
        level=470-52*ease(t)
        for x,y in pts:
            if y>level:curve(d,[(x,y),(x,level)],teal,3)
    elif key in ('scan','points','forest','profile'):
        for j in range(35):
            x=510+j*20
            y=ground(x)
            h=r.randrange(52,208)
            if key=='profile' and 660<x<952:continue
            if key=='points' and x<500+t*740:continue
            curve(d,[(x,y),(x,y-h)],'#739174',3)
            for _ in range(30):
                u=x+r.gauss(0,15)
                v=y-h+r.gauss(0,19)
                dot(d,u,v,r.choice([2,4,8,13]) if key!='points' else 2,r.choice(['#345947','#62936a','#75a17a']))
        if key in ('scan','points'):
            x=550+t*600
            for j in range(-4,5):
                b=x+j*12
                curve(d,[(x,130),(b,ground(b) if j%3==0 else ground(b)-166)],gold,1)
            box(d,x-24,119,48,8,white)
            for a,b in pts:
                if a<=x:dot(d,a,b-2,2,gold)
    curve(d,pts,lime,3)
    if key in ('profile','relief'):
        path(d,pts,ease(t*1.2),white,3)
        for x in [690,883]:
            curve(d,[(x,ground(x)),(x,180)],gold,2)
            dot(d,x,180,5,gold)
    if key=='bend':
        box(d,480,95,755,525,'#163d37')
        course=[(500+i*3,350+sin(i/29)*141) for i in range(240)]
        curve(d,course,'#325856',46)
        course=[(x,y+50*sin(x/120+t*3)) for x,y in course]
        curve(d,course,teal,28)
        path(d,course,t,white,2)

def figures(d,scene,t,i):
    j=int(scene['chapter'])
    if scene['visual']=='timeline':
        y=355
        curve(d,[(520,y),(1190,y)],dim,2)
        for year in range(-500,1501,100):
            x=520+(year+500)*.33
            curve(d,[(x,y-8),(x,y+8)],lime,2)
            if year%500==0:tx(d,x,y+38,str(year) if year else 'CE',15,white,False,'mm')
        x1,x2=(850,1147) if j==7 else (520,883)
        box(d,x1,y-48,(x2-x1)*ease(t*1.5),25,gold)
        if j!=7 and t>.58:box(d,784,y-48,99*ease((t-.58)/.32),25,'#af925b')
        tx(d,520,207,'CASARABE' if j==7 else 'UPANO',22,gold)
        tx(d,520,250,'500 – 1400 CE' if j==7 else '500 BCE – 300 / 600 CE',30,white,True)
    elif scene['visual']=='measure':
        for row,line in enumerate(['LIGHT SPEED','×  RETURN TIME','÷  TWO'] if j==3 else ['100 LOADS','×  10 LITRES','=  1 CUBIC METRE']):
            tx(d,536,216+row*116,line,46,gold if row==2 else white,True)
            path(d,[(536,270+row*116),(1120,270+row*116)],ease(t*2-row*.38),dim,2)
    else:
        a,b=(100,60) if j==4 and i%8 in (1,2) else (20,15)
        if j==8:a,b=(21,7) if i%8==0 else (21,15)
        if j==10:a,b=25,18
        size=min(644/a,389/b)
        for n in range(a*b):
            x=861+(n%a-a/2)*size
            y=355+(n//a-b/2)*size
            box(d,x,y,size*.62,size*.62,gold if n<a*b*ease(t*1.4) else '#3d6056')

def scene_frame(scene,i,t,footage=None):
    key=scene['visual']
    chap=scene['chapter']
    # Geographic footage and explanatory diagrams get different source labels.
    if footage is not None:
        im=footage.copy()
        im.paste(shade(),mask=shade().getchannel('A'))
        d=ImageDraw.Draw(im)
        note='NASA SVS    /    LANDSAT    •    PERU' if key=='river' else 'NASA SVS    /    FOREST LIDAR    •    BRAZIL'
    else:
        im=paper(int(chap)%7).copy()
        d=ImageDraw.Draw(im)
        note='ILLUSTRATION    /    NOT TO SCALE'
        if key=='map':
            mapview(im,d,scene,t)
            note='NATURAL EARTH    /    REGIONAL LOCATOR'
        elif key in ('grid','count','measure','timeline'):
            figures(d,scene,t,i)
        elif key in ('road','plaza','town','pyramid','fields','rings','network'):
            site(d,key,t,i)
        elif key=='title':
            for j in range(47):
                pts=[(825+cos(k*pi/80)*(j*8+46+19*sin(.2*j+t+k*.2)),340+sin(k*pi/80)*(j*5+30+12*cos(t*4+j*.5+k*.3))) for k in range(161)]
                curve(d,pts,dim if j%8 else gold,1)
            note='THE 3000 YEAR MIND'
        else:
            survey(d,key,t,i)
    # A second camera framing for recurring diagrams.
    if i%4==2 and key in ('points','profile','network','road','town','rings','fields','relief','plaza'):
        zoom=1.06+.18*ease(t)
        width,height=int(720/zoom),int(522/zoom)
        left=int(486+(720-width)*t)
        top=int(98+(522-height)*.45)
        detail=im.crop((left,top,left+width,top+height)).resize((720,522),Image.Resampling.BILINEAR)
        im.paste(detail,(486,98))
    y=307
    label=scene['label']
    if key=='title':
        label=scene['label']
    tx(d,66,59,'T H E   3 0 0 0   Y E A R   M I N D',14,white)
    tx(d,1214,59,note,13,lime,False,'rm')
    curve(d,[(66,86),(1214,86)],'#557065',1)
    curve(d,[(66,86),(66+1148*t,86)],gold,2)
    tx(d,65,205,chap+'    /    '+scene['area'].upper(),17,gold)
    box(d,66,239,45+int(40*ease(t*4)),3,gold)
    lines=textwrap.wrap(label,16 if key!='title' else 20,break_long_words=False)
    size=46 if key!='title' else 60
    while max(font(size,True).getlength(line) for line in lines)>(414 if key!='title' else 660):size-=1
    for row,line in enumerate(lines):
        tx(d,63,y+row*(size+10),line,size,white,True)
    tx(d,66,660,scene['title'].upper(),14,gold)
    tx(d,1214,660,f'{i+1:03d}   /   104',14,white,False,'rm')
    return im

@lru_cache(1)
def shade():
    a=np.zeros((H,W,4),dtype=np.uint8)
    a[:,:,:3]=[4,15,19]
    y,x=np.mgrid[:H,:W]
    a[:,:,3]=np.maximum(np.clip(248-x*.32,0,235),np.clip(196-np.minimum(y,720-y)*1.7,0,196)).astype('uint8')
    return Image.fromarray(a)
