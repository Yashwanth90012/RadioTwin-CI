exec(open("audio_edit.py").read().split("lines=")[0])
x,sr=sf.read("master.wav")
if not Path("letter1.wav").exists():
 exec(open("say.py").read())
 x,sr=sf.read("master.wav")
y=process(sf.read("letter1.wav")[0],"atempo=1.094,highpass=f=65,loudnorm=I=-16:TP=-1.8:LRA=7")
start=272*sr
stop=round(275.694*sr)
assert len(y)<stop-start
x[start:stop]=0
x[start:start+len(y)]=y
sf.write("master.wav",x,sr,subtype="PCM_24")
