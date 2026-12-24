import numpy as np, soundfile as sf,time,os,re
from pathlib import Path
from kokoro_onnx import Kokoro
k=Kokoro("model.onnx","voices.bin")
v=k.get_voice_style("af_heart")*.75+k.get_voice_style("af_bella")*.25
repl={"RadioTwin CI":"Radio Twin C I","ChangeGuard":"Change Guard","Yashwanth Puligilla":"Yush-wunth Poo-lee-gil-la","Sionna RT":"See onna R T","O-RAN":"oh ran","RAN":"ran","SINR":"S I N R","AODT":"Ay Oh Dee Tee","CPU":"C P U","GPU":"G P U","NVIDIA":"Envidia","401":"four oh one","103":"one hundred and three","54.44":"fifty four point four four","47.72":"forty seven point seven two","4.53":"four point five three","4.36":"four point three six","wake-up":"wake up"}
rows=[x.split("|") for x in Path("final.txt").read_text().splitlines()]
Path("wav").mkdir(exist_ok=True)
for i,(t,s) in enumerate(rows):
 d=float(rows[i+1][0] if i+1<len(rows) else 295)-float(t)
 for a,b in repl.items():s=s.replace(a,b)
 name=f"wav/{i:02}.wav" if i not in (5,42) else f"wav/new{i}.wav"
 if not Path(name).exists():
  wave,sr=k.create(s,voice=v,speed=1.02,lang="en-us")
  cut=np.flatnonzero(abs(wave)>.009)
  wave=wave[max(0,cut[0]-1200):cut[-1]+2400]
  sf.write(name,wave,sr)
 length=sf.info(name).duration
 print(i,t,round(length,2),d,round(length/(d-.32),2),flush=True)
