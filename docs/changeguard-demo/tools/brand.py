from PIL import Image,ImageDraw,ImageFont,ImageColor
import numpy as np, random,math,functools,json
from pathlib import Path
from math import sin,cos,pi
W,H=1920,1080
ink="#06111e";mint="#55f0c6";blue="#75b9ff";white="#eef8ff";steel="#99b4c9";red="#ff9878";gold="#f5c673"
@functools.lru_cache(None)
def font(px,style='Medium'):
    if style=='mono':return ImageFont.truetype("DejaVuSansMono.ttf",px)
    f=ImageFont.truetype('/usr/share/fonts/truetype/ubuntu/UbuntuSans[wdth,wght].ttf',px)
    f.set_variation_by_name(style)
    return f
def txt(d,x,y,s,size,c=white,style="Medium",anchor="lm"):
    d.text((x,y),s,font=font(size,style),fill=c,anchor=anchor)
def clamp(x):return max(0,min(1,x))
def smooth(x):
    x=clamp(x)
    return x*x*(3-2*x)
def blend(a,b,t):
    return tuple(round(x+(y-x)*clamp(t)) for x,y in zip(ImageColor.getrgb(a),ImageColor.getrgb(b)))
def logo(d,x,y,r,level=1):
    for j,c in enumerate([mint,blue]):
        f=1 if j==0 else -1
        points=[(x+f*r*u,y+r*v) for u,v in [(-.1,-1),(-.88,-.57),(-.88,.43),(-.15,.93)]]
        for i in range(3):
            x1,y1=points[i];x2,y2=points[i+1]
            k=smooth(level*3-i)
            if k>0:d.line([(x1,y1),(x1+(x2-x1)*k,y1+(y2-y1)*k)],c,max(2,int(r*.115)))
    if level>.3:
        d.line([(x-.51*r,y-.03*r),(x-.15*r,y+.32*r),(x+.55*r,y-.39*r)],blend(ink,white,(level-.3)*2),max(2,int(.155*r)),joint='curve')
def bg():
    y,x=np.mgrid[0:H,0:W]
    g=np.exp(-((x-1330)**2+(y-360)**2)/470000)
    a=np.stack([5+g*4,14+g*26,26+g*31],axis=2)
    i=Image.fromarray(a.astype('uint8'))
    d=ImageDraw.Draw(i)
    for x in range(36,W,54):
        for y in range(30,H,54):
            d.ellipse((x,y,x+1,y+1),'#214051')
    return i
base=bg()
def iso(a,b,z=0):
    return 1350+87*(a-b),532+43*(a+b)-z
def build():
    im=base.copy()
    d=ImageDraw.Draw(im)
    rng=random.Random(8)
    for q in range(-9,10):
        for a,b in [(iso(q,-11),iso(q,11)),(iso(-11,q),iso(11,q))]:
            d.line((a,b),'#19354a',3)
    for k in range(-10,12):
        for i in range(-9,9):
            j=k-i
            if not -8<=j<=7:continue
            x,y=iso(i+.5,j+.5)
            if not 450<x<2240 or not -130<y<1230:continue
            h=rng.choice([15,26,47,65,112,140])
            z=.32
            a,b,c,e=[iso(i+.5+u,j+.5+v) for u,v in [(-z,-z),(z,-z),(z,z),(-z,z)]]
            up=lambda p:(p[0],p[1]-h)
            d.polygon([b,up(b),up(c),c],"#122e45",outline="#28516a")
            d.polygon([e,up(e),up(c),c],"#0a2034",outline="#214059")
            d.polygon([up(v) for v in (a,b,c,e)],"#1c4259",outline="#416479")
            for r in range(9,h-4,14):
                for side in [-1,1]:
                    for n in range(4):
                        u=4+n*13
                        d.line((x+side*u,c[1]-r-u/2,x+side*(u+7),c[1]-r-u/2-3.5),rng.choice(["#153c51","#264c66","#2b5269","#73929a"]),2)
    y,x=np.mgrid[0:H,0:W]
    m=np.minimum(np.clip((x-420)/560,0,1),np.clip((1060-y)/250,0,1))*np.clip((y+15)/270,0,1)
    return Image.composite(im,base,Image.fromarray((255*m).astype('uint8')))
city=build()
def radio(d,x,y,h,c,t):
    d.ellipse((x-24,y-10,x+24,y+10),fill="#0c222e",outline=c,width=3)
    for sign in [-1,1]:
        d.line((x+sign*17,y,x,y-h),white,4)
    for j in range(5):
        d.line((x+(-1)**j*(16-3*j),y-27*j,x-(-1)**j*(13-3*j),y-27*(j+1)),steel,2)
    y-=h
    d.line((x,y+20,x,y-22),white,5)
    for dx in [-13,13]:
        d.rounded_rectangle((x+dx-4,y-16,x+dx+4,y+11),4,c)
    for i in range(3):
        r=22+((i*19+t*19)%57)
        for a in [0,180]:
            d.arc((x-r,y-r,x+r,y+r),a-37,a+37,fill=blend(c,"#143145",(r-22)/62),width=4)
    d.ellipse((x-6,y-28,x+6,y-16),fill=c)
def sky(t,cover=False):
    im=city.copy()
    d=ImageDraw.Draw(im)
    wake=4<t<11
    for j,(a,b) in enumerate([(-2,1),(1,-2),(2,1)]):
        x,y=iso(a,b)
        c=(gold if j==1 and t>8 else red) if wake and j==1 else mint if j!=2 else blue
        for i in range(2):
            f=(t*.32+i*.5)%1
            r=45+f*178
            d.ellipse((x-r,y-r*.485,x+r,y+r*.485),outline=blend(c,'#153049',f*.87+.13),width=2)
        radio(d,x,y,156,c,t if c!=red else 0)
        if not cover:
            msg=['RU 01','RU 02','RU 03'][j]
            if j==1:msg+="   /   "+("WAKE" if t>8 else "SLEEP") if wake else "   /   ON"
            w=font(19,'mono').getlength(msg)/2
            d.rounded_rectangle((x-w-13,y-253,x+w+13,y-213),8,"#071625",c,2)
            txt(d,x,y-233,msg,19,c,'mono','mm')
    for j in range(10):
        u=(j*.71+t*(.21+.045*(j%3)))%7-3.5
        v=[-2,0,1,-1,2][j%5]
        x,y=iso(u,v) if j<5 else iso(v,-u)
        c=red if 6<t<11 and j%2==0 else white
        for i in range(7):
            dx=(i+1)*3
            d.ellipse((x-dx-2,y+dx*(.5 if j>=5 else -.5)-2,x-dx+2,y+dx*(.5 if j>=5 else -.5)+2),blend(c,"#153451",i/7))
        d.ellipse((x-11,y-11,x+11,y+11),fill=ink,outline=c,width=2)
        d.ellipse((x-5,y-5,x+5,y+5),fill=c)
    return im
def opening(t):
    im=sky(t);d=ImageDraw.Draw(im)
    logo(d,112,111,31)
    txt(d,171,111,"RADIO TWIN CI    /    FIELD NOTES",23,steel,"mono")
    idx=0 if t<6 else 1 if t<12 else 2 if t<18 else 3
    a,b=[("One radio","goes quiet."),("Then demand","jumps."),("Less energy.","Less service?"),("Catch it","before rollout.")][idx]
    p=smooth((t-idx*6)/.65)
    txt(d,86,322+29*(1-p),a,91,blend(ink,white,p),"Bold")
    txt(d,86,428+29*(1-p),b,91,blend(ink,mint if idx!=1 else red,p),"Bold")
    txt(d,91,611,"TRAFFIC DEMAND     /     CONCEPT",22,steel,"mono")
    for i in range(66):
        tt=t-6.5+i*.1
        h=22+11*sin(tt*4)+7*cos(tt*2)+95*(smooth((tt-5.7)*2)-smooth((tt-11)*2))
        x=92+i*9
        d.rounded_rectangle((x,810-h,x+5,810),2,red if h>55 else mint)
    d.line((90,825,692,825),"#375166",2)
    txt(d,92,864,"Illustrative network  /  No operator data",22,steel)
    return im
def orbit(t):
    im=base.copy()
    d=ImageDraw.Draw(im)
    for i in range(8):
        r=380+i*96+20*sin(t*.37+i)
        for j in range(4):
            a=t*2*(1+i%3)+j*90+i*22
            d.arc((960-r,484-r,960+r,484+r),a,a+74,fill="#173949",width=2)
            x,y=960+r*cos(a*pi/180),484+r*sin(a*pi/180)
            d.ellipse((x-3,y-3,x+3,y+3),fill="#398784")
    return im
def identity(t,close=False):
    im=orbit(t)
    d=ImageDraw.Draw(im)
    f=smooth(t/.78)
    logo(d,960,208,89,f)
    def appear(y,s,size,color,weight,k):
        a=smooth((t-k)/.66)
        if a:txt(d,960,y+(1-a)*25,s,size,blend(ink,color,a),weight,"mm")
    appear(374,"RADIO TWIN CI",38,mint,"mono",.25)
    appear(492,"CHANGEGUARD",124,white,"Bold",.53)
    if close:
        appear(634,"Discover.   Reproduce.   Validate.",52,mint,'Medium',1.2)
        appear(747,"Built by Yashwanth Puligilla",36,white,'Medium',2.2)
        appear(834,"github.com/Yashwanth90012/RadioTwin-CI",29,steel,'mono',3)
    else:
        appear(624,"Pre-deployment assurance for AI-native RAN",45,white,'Medium',1)
        appear(757,"Independent research by Yashwanth Puligilla",32,steel,'Medium',2)
    return im
def architecture(t):
    im=base.copy()
    d=ImageDraw.Draw(im)
    txt(d,100,111,"CHANGEGUARD   /   SYSTEM ARCHITECTURE",24,mint,'mono')
    txt(d,95,226,"From radio maps to a reviewable decision",65,white,"Bold")
    for i,(title,line,sub) in enumerate([("Radio maps","NVIDIA Sionna RT","Synthetic geometry"),("Network","Multi-user traffic","Paired policies"),("Discovery","Regression gates","Failure reduction"),("Review","Replay evidence","Operator decision")]):
        x=98+i*444
        v=smooth((t-i*1.35)/.57)
        y=385+40*(1-v)
        if v:
            d.rounded_rectangle((x,y,x+386,y+225),18,blend(ink,'#102a3b',v),blend(ink,'#347078',v),2)
            txt(d,x+28,y+39,"0"+str(i+1)+"    /",22,blend(ink,mint,v),'mono')
            txt(d,x+28,y+96,title,42,blend(ink,white,v),"Bold")
            txt(d,x+28,y+151,line,28,blend(ink,white,v))
            txt(d,x+28,y+188,sub,26,blend(ink,steel,v))
        if i<3 and t>i*1.35+.68:
            a=x+393
            d.line((a,496,a+43,496),"#2f797b",3)
            u=a+43*((t*.9)%1)
            d.ellipse((u-4,492,u+4,500),mint)
    for j,(k,title,line) in enumerate([(5.0,"OPTIONAL ADAPTER","NVIDIA Aerial Omniverse Digital Twin SDK"),(7.5,"SEPARATE VALIDATION","Measured RAN telemetry and calibration")]):
        if t>k:
            x=98+j*888
            v=smooth((t-k)/.6)
            d.line((x,715,x+830*v,715),blue if j==0 else mint,3)
            txt(d,x,765,title,22,blend(ink,steel,v),'mono')
            txt(d,x,823,line,32,blend(ink,white,v))
    return im
def thumb():
    im=sky(7,True)
    d=ImageDraw.Draw(im)
    logo(d,147,161,60)
    txt(d,250,164,"RADIO TWIN CI    /    V2",30,mint,"mono")
    txt(d,82,383,"ChangeGuard",128,white,"Bold")
    txt(d,89,551,"Can a sleeping radio",65,white,"Medium")
    txt(d,89,638,"handle a traffic burst?",65,mint,"Bold")
    d.line((92,811,183,811),mint,5)
    txt(d,92,883,"OFFLINE RAN POLICY TESTING",28,white,"mono")
    txt(d,92,953,"Built by Yashwanth Puligilla",30,steel)
    im.save("../deliver/thumbnail.png")
if __name__=="__main__":
    thumb()
    for f,t in [(opening,8),(identity,4),(architecture,10)]:
        f(t).resize((960,540)).save(f.__name__+".png")
