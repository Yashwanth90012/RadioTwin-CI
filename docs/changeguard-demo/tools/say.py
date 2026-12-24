exec(open("voice.py").read().split("repl=")[0])
for i,s in enumerate(["The A O D T adapter validates configurations.","The A. O. D. T. adapter validates configurations."]):
 x,sr=k.create(s,voice=v,speed=1.02,lang="en-us")
 cut=np.flatnonzero(abs(x)>.009)
 x=x[max(0,cut[0]-1200):cut[-1]+2400]
 print(len(x)/sr)
 sf.write(f"letter{i}.wav",x,sr)
print([r for r in __import__('json').loads(Path("caps.json").read_text()) if 271<=r[0]<280])
