from PIL import Image,ImageDraw
from render import render
def demo(neural):
    # Calibration patterns only. Never pass these frames to publishing.
    images=[]
    for i in range(6):
        im=Image.new('RGB',(1080,1920),'#142634')
        d=ImageDraw.Draw(im)
        for r in range(46,1650,56):
            x,y=160*i+110,480+70*i
            d.ellipse((x-r,y-r,x+r,y+r),outline='#cc955b',width=4)
        images.append(im)
    render(dict(cover='Timing test',lines=[
        'This is a production timing test.',
        'Check the first change of scene.',
        'Listen for a clear speaking voice.',
        'Each caption follows a spoken phrase.',
        'Watch the final two cuts closely.',
        'This concludes the audio check.']),images,neural)
if __name__=='__main__':
    demo(False)
