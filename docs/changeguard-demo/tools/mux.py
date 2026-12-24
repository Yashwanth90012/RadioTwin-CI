from pathlib import Path
import subprocess,json,hashlib
from imageio_ffmpeg import get_ffmpeg_exe
import numpy as np, soundfile as sf,av
from PIL import Image
d=Path('../deliver')
p=d/'RadioTwin-CI-ChangeGuard-Official-Demo.mp4'
Path('parts.txt').write_text("file 'intro.mp4'\nfile 'screen.mp4'\nfile 'end.mp4'\n")
subprocess.run([get_ffmpeg_exe(),'-y','-v','error','-xerror','-f','concat','-safe','0','-i','parts.txt','-i','master.wav','-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','160k','-ar','48000','-movflags','+faststart','-metadata','title=RadioTwin CI v2 | ChangeGuard','-metadata','artist=Yashwanth Puligilla',str(p)],check=True)
print(p.stat().st_size,hashlib.sha256(p.read_bytes()).hexdigest())
caps=json.loads(Path('caps.json').read_text())
def stamp(t):
 m=round(t*1000)
 return '00:%02d:%02d,%03d'%(m//60000,m//1000%60,m%1000)
def wrap(s):
 if len(s)<=47:return s
 n=min([i for i,c in enumerate(s) if c==' '],key=lambda j:abs(j-len(s)/2))
 return s[:n]+'\n'+s[n+1:]
assert all(0<=a<b<=295 and (i==0 or a>=caps[i-1][1]) for i,(a,b,s) in enumerate(caps))
assert ' '.join(x[2] for x in caps)==' '.join(x.split('|')[1] for x in Path('final.txt').read_text().splitlines())
(d/'subtitles.srt').write_text(''.join(f'{i+1}\n{stamp(a)} --> {stamp(b)}\n{wrap(s)}\n\n' for i,(a,b,s) in enumerate(caps)))
with av.open(str(p)) as c:
 a=c.streams.audio[0]
 y=np.concatenate([f.to_ndarray().flatten() for f in c.decode(audio=0)])
 x,sr=sf.read('master.wav')
 corr=np.corrcoef(x,y[:2*len(x):2])[0,1]
 print(a.name,a.rate,len(y)/48000,abs(y).max(),corr,len(caps),'cues')
 assert a.rate==48000 and abs(len(y)/48000-295)<.04 and abs(y).max()<1 and corr>.985
 assert all(np.std(y[round(a*48000):round(b*48000)])>.01 for a,b,_ in caps)
with av.open(str(p)) as c:
 v=c.streams.video[0]
 print(v.name,v.average_rate,v.width,v.height,c.duration)
 assert (v.name,v.width,v.height,v.average_rate)==('h264',1920,1080,30)
 v.thread_count=2
 dark=[];bad=[]
 for i,f in enumerate(c.decode(video=0)):
  assert abs(f.time-i/30)<.0001 and not f.is_corrupt
  pl=f.planes[0]
  l=np.frombuffer(pl,np.uint8)[:1080*pl.line_size].reshape(1080,-1)[:,:1920]
  if l[:940:12,::12].std()<4:dark.append(i)
  if (l[962::2,::2].max()>160)!=any(a<=i/30<b for a,b,_ in caps):bad.append(i)
  if i%150==75:
   n=i//150
   if n%9==0:sheet=Image.new('RGB',(1056,594))
   sheet.paste(f.to_image().resize((352,198)),((n%3)*352,(n%9//3)*198))
   if n%9==8 or n==58:sheet.save(f'proof{n//9}.jpg',quality=92)
 print(i+1,'frames',len(dark),'dark',dark[:4],dark[-4:],'caption deviations',len(bad),bad[:10])
 assert i==8849 and not bad
 print('Full decode complete')
