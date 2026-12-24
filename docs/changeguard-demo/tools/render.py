from brand import *
from imageio_ffmpeg import get_ffmpeg_exe
import subprocess,sys
caps=json.loads(Path("caps.json").read_text())
def caption(t):
    return next((c[2] for c in caps if c[0]<=t<c[1]),"")
@functools.lru_cache(96)
def band(line):
    im=Image.new("RGB",(1920,118),"#030b14")
    d=ImageDraw.Draw(im)
    if line:
        if font(37).getlength(line)<1690:txt(d,960,53,line,37,white,'Medium','mm')
        else:
            j=min([n for n,s in enumerate(line) if s==' '],key=lambda n:abs(n-len(line)/2))
            for y,s in [(31,line[:j]),(77,line[j+1:])]:txt(d,960,y,s,36,white,'Medium','mm')
    return im
def subtitle(im,t):
    im.paste(band(caption(t)),(0,962))
def movie(name,start,end,fn):
    ff=subprocess.Popen([get_ffmpeg_exe(),'-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-framerate','30','-i','pipe:0','-an','-c:v','libx264','-threads','2','-preset','veryfast','-crf','16','-g','60','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-vf','scale=out_color_matrix=bt709','-movflags','faststart',name+'.mp4'],stdin=subprocess.PIPE)
    last=None
    for i in range(start*30,end*30):
        t=i/30
        im=fn(t)
        if im is not last:
            buf=im.tobytes()
            last=im
        ff.stdin.write(buf)
        if i%300==0:print(name,t,flush=True)
    ff.stdin.close()
    if ff.wait()!=0:raise RuntimeError("Render failed")
def animate(t):
    if t<25:im=opening(t)
    elif t<32:im=identity(t-25)
    elif t<45:im=architecture(t-32)
    else:im=identity(t-280,True)
    for u in [25,32,45]:
        if 0<u-t<.32:im=Image.blend(im,base,1-smooth((u-t)/.32))
    if t>294:im=Image.blend(im,Image.new('RGB',im.size,'#030b14'),smooth(t-294))
    subtitle(im,t)
    return im
if __name__=="__main__":
    movie("intro",0,45,animate)
    movie("end",280,295,animate)
