"""Generate an original 24-second comparison reel of the twelve looks."""
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import ImageDraw,ImageFont
from astra.mixer import mix
from astra.speech import _silence
from astra.pipeline import encode
from astra.render import Renderer
from astra.scene import evaluate
from .gallery import SHOTS

def sequence():
    fontfile='astra/fonts/NotoSans-ExtraBold.ttf'
    large=ImageFont.truetype(fontfile,28)
    small=ImageFont.truetype(fontfile,17)
    for idx,(style,(world,focus,t,camera)) in enumerate(SHOTS.items(),1):
        print(idx,style,flush=True)
        renderer=Renderer(640,800,style,world)
        try:
            for i in range(48):
                if camera=='wide':camera='orbit'
                im=renderer.frame(*evaluate(world,t+i/24,1,focus,camera,i/48,style,640/800))
                draw=ImageDraw.Draw(im,'RGBA')
                draw.rounded_rectangle([25,704,615,775],14,fill=(14,19,30,228))
                draw.text((48,738),'X-ray' if style=='xray' else style.title(),font=large,anchor='lm')
                draw.text((590,738),f'{world.upper()}    /    {idx:02d}',font=small,anchor='rm',fill='#daff85')
                draw.rectangle((0,795,640*((idx-1)*48+i+1)/576,800),fill='#daff85')
                yield im
        finally:renderer.close()

def reel(path):
    with TemporaryDirectory() as folder:
        tmp=Path(folder)
        _silence(tmp/'voice.wav',24.)
        mix(tmp,[dict(start=i*2,sfx='click' if i%2==1 else 'pop') for i in range(12)],music=True)
        encode(tmp/'movie.mp4',sequence(),640,800,24,'preview')
        subprocess.run(['ffmpeg','-loglevel','error','-y','-i',str(tmp/'movie.mp4'),'-i',str(tmp/'mix.wav'),
                        '-c:v','copy','-c:a','aac','-movflags','+faststart',path],check=True)

if __name__=='__main__':reel(sys.argv[1])
