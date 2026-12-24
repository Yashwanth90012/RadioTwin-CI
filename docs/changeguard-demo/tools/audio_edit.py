from pathlib import Path
import subprocess,io,textwrap,json
import soundfile as sf
import numpy as np
from imageio_ffmpeg import get_ffmpeg_exe
ff=get_ffmpeg_exe()
def process(w,f):
 return np.frombuffer(subprocess.check_output([ff,"-loglevel","error","-f","f32le","-ar","24000","-ac","1","-i","-","-af",f,"-ar","24000","-ac","1","-f","f32le","-"],input=np.asarray(w,'<f4').tobytes()),dtype='<f4')
def stamp(t):
 m=round(1000*t)
 return "00:%02d:%02d,%03d"%(m//60000,(m//1000)%60,m%1000)
lines=[(float(s.split("|")[0]),s.split("|")[1]) for s in Path("final.txt").read_text().splitlines()]
total=np.zeros(295*24000,dtype="float32")
caps=[]
d=Path("../deliver")
narr="# RadioTwin CI · ChangeGuard\n\nBuilt by Yashwanth Puligilla. English synthetic narration rendered locally with Kokoro. Timings are elapsed program time.\n"
for i,(start,text) in enumerate(lines):
 end=lines[i+1][0] if i+1<len(lines) else 295
 src=f"wav/new{i}.wav" if i in (5,42) else f"wav/{i:02}.wav"
 x,rate=sf.read(src)
 assert rate==24000
 duration=len(x)/rate
 ratio=max(.935,min(1.20,duration/(end-start-.34)))
 x=process(x,f"atempo={ratio:.5f}")
 stop=start+len(x)/rate
 assert stop<end-.12,(i,stop,end)
 x=x/np.sqrt(np.mean(x*x))*.11
 total[round(start*rate):round(start*rate)+len(x)]=x
 narr+=f"\n**{stamp(start)[3:8]}**　{text}\n"
 # Break at a low-energy speech boundary nearest the middle of long sentences.
 split=0
 if len(text)>91 or stop-start>6.2:
  spaces=[j for j,c in enumerate(text) if c==' ' and .29<j/len(text)<.72]
  split=min(spaces,key=lambda j:abs(j/len(text)-.50)-(.22 if text[j-1] in '.,?' else 0))
  target=len(x)*split/len(text)
  t=min(range(int(target)-8500,int(target)+8500,240),key=lambda j:np.mean(x[j-360:j+360]**2)+abs(j-target)*.00000001)
  cut=round(start+t/rate,3)
  caps+=[(start,cut,text[:split]),(cut,stop+.09,text[split+1:])]
 else:caps.append((start,stop+.10,text))
 print(i,round(stop,2),round(ratio,3))
total=process(total,"highpass=f=65,loudnorm=I=-16:TP=-1.8:LRA=7")
sf.write("master.wav",total,24000,subtype="PCM_24")
Path("caps.json").write_text(json.dumps(caps))
(d/"narration.md").write_text(narr)
(d/"subtitles.srt").write_text("\n".join(f"{i+1}\n{stamp(a)} --> {stamp(b)}\n"+textwrap.fill(s,width=max(46,len(s)//2+5),break_long_words=False)+"\n" for i,(a,b,s) in enumerate(caps)))
print(len(total)/24000,len(caps),np.abs(total).max())
