from atlas import *
def scenes():
    out=[]
    for row in Path('amazon.txt').read_text().splitlines():
        if row.startswith('#'):
            chapter,title,area=map(str.strip,row[1:].split('|'))
        elif row.strip():
            visual,label,text=row.split('|')
            out.append(dict(chapter=chapter,title=title,area=area,visual=visual,label=label,text=text))
    return out
if __name__=='__main__':
    data=scenes()
    sample=Image.new('RGB',(1200,900))
    for j,i in enumerate([0,1,2,6,16,19,26,32,60,74,78,83]):
        im=scene_frame(data[i],i,.63)
        sample.paste(im.resize((400,225)),(j%3*400,j//3*225))
    sample.save('look.jpg',quality=93)
    for i,scene in enumerate(data):
        if scene['visual']!='map':scene_frame(scene,i,.1)
