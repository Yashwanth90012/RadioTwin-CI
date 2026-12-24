from render import *
from collections import defaultdict
import bisect
p=Path("native")
shots=defaultdict(list)
for file in ["L.json","S.json"]:
    for ts,tag,f in json.loads((p/file).read_bytes()):shots[tag].append((ts,f))
# Output time, source interaction, duration of the interaction edit, viewport at end
bodies=(1100,474,1460)
ledger=(1100,457,1445)
table=(1100,461,1422)
events=[
(45,"launch",3.7,(1100,560,1670)),(51,"scan",7.5,(1100,560,1670)),
(58.5,"config",4.5,(1100,354,1500)),(64,"burst",2.5,(1100,390,1510)),(70.2,"run",5,(1100,511,1580)),
(77,"street",3.6,(1100,468,1610)),(81.6,"playing",7.2,(1100,490,1570)),(88.8,"onset",2.6,(1310,575,1140)),
(95,"service",2.3,ledger),(114.4,"energy",2.3,table),(122,"quality",2.2,table),(142.4,"gate",2.1,ledger),
(150,"search",2.4,(1100,295,1540)),(155.8,"find",3.6,(1100,480,1490)),
(177,"reduce",3.4,(1100,522,1490)),(181.5,"replaying",8.4,(1100,490,1540)),(189.9,"evidence",3.6,(1100,572,1530)),
(195,"measured",2.6,(1100,410,1500)),(201,"slider",2.8,(1100,470,1500)),(206.8,"load",2.3,(1100,399,1490)),
(219,"oran",3.8,(1100,423,1580)),(225,"linear",6,(1100,626,1480)),
(239.5,"pass",2.9,(1100,392,1470)),(245.3,"reject",2,(1100,388,1480)),(250.8,"withhold",2,(1100,343,1460)),
(256.8,"review",3.5,(1100,476,1450)),(266,"curve",1.5,(1100,332,1460)),(271.5,"sdk",4,(1100,326,1500))]
chapters=[(45,"01    /    PRISM DISTRICT","SYNTHETIC   ·   GRID SCAN"),(58.5,"01    /    FRESH CPU RUN","SYNTHETIC   ·   SEED 401"),
(77,"01    /    STREET REPLAY","SYNTHETIC   ·   2× CONTROL"),(95,"02    /    SERVICE VS ENERGY","SYNTHETIC   ·   48 SECONDS"),
(150,"03    /    FAILURE DISCOVERY","SYNTHETIC   ·   CG-AUDIT-01"),(181.5,"03    /    REDUCED INCIDENT","SYNTHETIC   ·   EDITED REPLAY"),
(195,"04    /    FIELD TELEMETRY","MEASURED   ·   CC BY 4.0"),(206.8,"04    /    ENERGY AND LOAD","EXPLORATORY CALIBRATION"),
(219,"04    /    O-RAN MOBILITY","MEASURED   ·   CC BY 4.0"),(239.5,"05    /    OPERATOR REVIEW","SYNTHETIC   ·   CONTROLS"),
(256.8,"05    /    TRANSFER CHECK","EXPLORATORY CALIBRATION"),(271.5,"05    /    SDK ADAPTER","LOCAL CONFIGURATION ONLY")]
def shot(t):
    return [e for e in events if t>=e[0]][-1]
@functools.lru_cache(5)
def read(f):return Image.open(p/f).convert("RGB")
def view(t):
    start,label,duration,zoom=shot(t)
    dt=t-start
    a=shots[label]
    length=a[-1][0]-a[0][0]
    q=dt/duration
    s=q*length
    if label in ('launch','street','measured','oran','pass') and length>duration:
        # trim initial loading or page transition while retaining the action
        s=length*min(1,q*1.5)
    if label=='evidence' and q<.3:
        return "audit.jpg",1100,469,1530
    if label=='evidence':s=(q-.3)/.7*length
    if label=='launch':
        s=[min(length,q*length*1.5),length][int(q>1)]
    # skip transient browser refreshes and waits between the two local apps
    if label=='launch':s=dt*1.8 if dt<1.05 else length
    if label=='scan' and 1.42<s<1.74:s=1.35
    if label=='load':s=dt*2 if dt<.65 else length
    if label=='sdk':s=dt*2.6 if dt<.28 else 2.24+(dt-.28)*1.3
    index=max(0,bisect.bisect_right([k[0] for k in a],a[0][0]+s)-1)
    f=a[index][1] if s<length else label+'.jpg'
    # Pan and zoom within the actual Chromium capture.
    z=smooth((dt-duration+.35)/.96)
    if label in ['scan','playing','burst','run','onset','energy','quality','gate','reduce','slider','curve']:
        z=1
    if label=='onset':z=smooth((dt-1.4)/1.25)
    if label=='playing':z=1
    if label in ['energy','quality','gate','service'] and dt>3:
        if label=='service':zoom=(1100,408+smooth((dt-12)/2)*42,1420)
    x,y,w=zoom
    full=(960,540,1920)
    if label=='onset':full=(1100,490,1570)
    if label=='replaying':z=smooth((dt-2.2)/.85)
    if label=='scan':full=zoom
    x,y,w=[int(a+(b-a)*z) for a,b in zip(full,(x,y,w))]
    return f,x,y,w
@functools.lru_cache(2)
def imageframe(f,x,y,w,chapter):
    im=Image.new("RGB",(1920,1080),ink)
    zoomed=w<1910
    height=884
    width=1848 if zoomed else 1572
    if zoomed:
        # retain aspect ratio during camera moves
        width=int(1572+276*clamp((1920-w)/240))
    h=min(1080,round(w*height/width))
    left=max(0,min(1920-w,x-w//2))
    top=max(0,min(1080-h,y-h//2))
    fr=read(f).crop((left,top,left+w,top+h)).resize((width,height),Image.Resampling.BICUBIC)
    im.paste(fr,(960-width//2,70))
    d=ImageDraw.Draw(im)
    d.rectangle((960-width//2-1,69,960+width//2,954),outline="#234359")
    logo(d,55,33,19)
    txt(d,92,32,"CHANGEGUARD",21,white,"Bold")
    txt(d,330,33,chapter[1],21,mint,'mono')
    txt(d,1140,33,chapter[2],19,blue,'mono','mm')
    txt(d,1880,33,"RESEARCH CANDIDATE  /  SECURITY HOLD",18,gold,'mono','rm')
    return im
# Reading guides outside the text in the paired KPI ledger.
def guide(t):
    for a,b,y in [(100.5,107.9,373),(108.4,114,426),(116.9,121.9,480),(124.4,127,534),(127.3,129.8,588),(130.2,133.5,642),(133.7,136.9,695),(137.2,141.7,749)]:
        if a<t<b:return (y,round(10*min(1,(t-a)/.38,(b-t)/.26)))
    return (0,0)
@functools.lru_cache(2)
def compose(f,x,y,w,chapter,line,gl):
    im=imageframe(f,x,y,w,chapter).copy()
    im.paste(band(line),(0,962))
    dy,amount=gl
    if amount>0:
        top=max(0,min(1080-round(w*884/1848),y-round(w*884/1848)//2))
        yy=70+(dy-top)*1848/w
        px=36+(428-x+w//2)*1848/w
        d=ImageDraw.Draw(im)
        if 82<yy<942:
            d.rounded_rectangle((px-10,yy-20,px-3,yy+20),3,blend(ink,gold,amount/10))
    return im
def live(t):
    return compose(*view(t),[a for a in chapters if a[0]<=t][-1],caption(t),guide(t))
if __name__=="__main__":
    if len(sys.argv)>1:
        for x in range(45,280,4):
            if x%24==21:
                sheet=Image.new('RGB',(1440,540))
            i=((x-45)//4)%6
            sheet.paste(live(x+.5).resize((480,270)),((i%3)*480,i//3*270))
            if i==5 or x==277:sheet.save(f"look{x}.jpg",quality=91)
    else:movie("screen",45,280,live)
