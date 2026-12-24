from pathlib import Path
from playwright.sync_api import sync_playwright
from subprocess import Popen
import os,sys,time,json,base64,hashlib,traceback
from urllib.request import urlopen
from PIL import Image
import io

W=Path(__file__).resolve().parent
out=W/sys.argv[1]
out.mkdir()
apps=[]
def serve(f,n):
    url=f"http://127.0.0.1:{n}"
    s=Popen([sys.executable,"-m","streamlit","run",str(f),f"--server.port={n}","--server.address=127.0.0.1","--server.headless=true","--browser.gatherUsageStats=false","--server.fileWatcherType=none","--client.toolbarMode=minimal"])
    apps.append(s)
    for _ in range(100):
        time.sleep(.25)
        if s.poll() is not None:raise RuntimeError("Server failed")
        try:
            with urlopen(url+"/_stcore/health",timeout=1) as q:
                if q.read()==b"ok":return url
        except OSError:pass
    raise TimeoutError

def record(p,url):
    cd=p.context.new_cdp_session(p)
    p.set_default_timeout(60000)
    p.on("pageerror",lambda e:print("pageerror",e))
    p.goto(url)
    p.locator('[data-testid="stSidebar"]').wait_for()
    p.wait_for_timeout(1500)
    p.evaluate("""() => {
    document.body.style.zoom='1'; const m = document.createElement('div')
    m.style.cssText='position:fixed;left:-80px;top:-80px;width:23px;height:23px;z-index:2147483647;pointer-events:none;border-radius:50%;border:2px solid #63ffe1;box-shadow:0 0 0 6px #51d7cd30,0 2px 8px #001b28;background:#33a09340;transition:transform .15s'
    document.body.appendChild(m)
    addEventListener('mousemove',e=>{m.style.left=(e.clientX/1-11)+'px';m.style.top=(e.clientY/1-11)+'px'})
    addEventListener('mousedown',()=>{m.style.transform='scale(1.8)';setTimeout(()=>m.style.transform='',300)})
    }""")
    frames=[]
    label=''
    def collect(msg):
        stamp=msg['metadata']['timestamp']
        if label and (not frames or stamp-frames[-1][0]>.078 or label!=frames[-1][1]):
            raw=base64.b64decode(msg['data'])
            if not frames:print('capture',Image.open(io.BytesIO(raw)).size)
            f=f"{prefix}{len(frames):05}.jpg"
            (out/f).write_bytes(raw)
            frames.append([stamp,label,f])
        cd.send('Page.screencastFrameAck',dict(sessionId=msg["sessionId"]))
    cd.on('Page.screencastFrame',collect)
    def mark(name):
        nonlocal label
        if label:
            p.wait_for_timeout(250)
            snap=p.screenshot(type="jpeg",quality=95)
            (out/(label+'.jpg')).write_bytes(snap)
            (out/(prefix+".json")).write_text(json.dumps(frames))
            print(label,len(frames),flush=True)
            ex=p.locator('[data-testid=stException]').all_inner_texts()
            if ex: raise ValueError(ex)
        label=name
    def wait(t=1050):
        p.wait_for_timeout(t)
        p.get_by_text("Stop",exact=True).first.wait_for(state="hidden",timeout=75000)
        p.wait_for_timeout(350)
    def target(k):
        return p.get_by_text(k,exact=True).first
    def move(q):
        q.scroll_into_view_if_needed()
        p.wait_for_timeout(300)
        d=q.bounding_box()
        p.mouse.move(d['x']+d['width']*.5,d['y']+d['height']*.5,steps=9)
        p.wait_for_timeout(230)
    def click(k):
        q=target(k)
        move(q)
        q.click()
        wait()
    def choose(i,v):
        c=p.get_by_role("combobox").nth(i)
        move(c)
        c.click()
        p.wait_for_timeout(650)
        q=p.get_by_role('option',name=v,exact=True)
        move(q)
        q.click()
        wait()
    def scroll(y):
        p.locator('[data-testid=stMain]').evaluate("(e,y)=>e.scrollTo({top:y,behavior:'smooth'})",y)
        p.wait_for_timeout(1200)
    def download(k):
        move(target(k))
        with p.expect_download() as dl:target(k).click()
        dg=hashlib.sha256(dl.value.path().read_bytes()).hexdigest()
        print(k,dg)
        assert dg=="724ac56c96378b64bbc0deda5d4ca92d48a7c4b9fbd12cba04ab3f71735018f8"
        wait()
    prefix='S' if '18594' in url else 'L'
    cd.send("Page.startScreencast",dict(format="jpeg",quality=94,maxWidth=1920,maxHeight=1080,everyNthFrame=1))
    try:
        if prefix=='S':
            target("Saved policy results").wait_for()
            mark('launch')
            click("Digital Twin")
            p.locator('[data-testid=stImage] img').first.wait_for()
            wait()
            mark('scan')
            click("Play continuously")
            p.wait_for_timeout(5000)
            mark('audit')
            click("Reliability Audit")
            wait()
            mark('evidence')
            scroll(240)
            download('Download incident JSON')
            mark('measured')
            click("Measured traces")
            scroll(0)
            wait()
            mark('slider')
            q=p.get_by_role('slider').first
            move(q)
            q.press('PageUp')
            wait()
            scroll(180)
            mark('oran')
            click("mobility")
            scroll(0)
            wait()
            mark('linear')
            choose(1,"linear")
            scroll(355)
            click("Model comparison and provenance")
            scroll(805)
            mark('pass')
            click("Reliability Audit")
            click("PASS")
            scroll(0)
            mark('reject')
            click("REJECT")
            mark('withhold')
            click("INSUFFICIENT EVIDENCE")
            mark('review')
            click('Operator review')
            scroll(396)
            wait()
            mark('curve')
            scroll(660)
            wait()
        else:
            target("Run paired simulation").wait_for()
            mark("config")
            choose(1,"Guarded sleep")
            mark("burst")
            click("Inject traffic burst")
            mark("run")
            click("Run paired simulation")
            p.get_by_text("Paired run complete",exact=False).first.wait_for(timeout=100000)
            wait()
            mark("street")
            click("Street replay")
            wait()
            mark("playing")
            target("Play 2×").click()
            target("Pause").wait_for()
            p.wait_for_timeout(5800)
            target("Pause").click()
            wait()
            mark("onset")
            click("Burst onset")
            wait()
            mark("service")
            click("KPI comparison")
            mark("energy")
            click("Modeled energy")
            mark("quality")
            click("Quality")
            mark("gate")
            click("Gate violations")
            mark("search")
            click("Failure discovery")
            mark("find")
            click("Search and reduce")
            target("Download verified JSON").wait_for()
            wait()
            mark("reduce")
            download("Download verified JSON")
            mark("replaying")
            click("Reduced replay")
            target("Replay incident").click()
            p.wait_for_timeout(5600)
            wait()
            mark("load")
            click("Energy validation")
            wait()
            mark("sdk")
            click("SDK verification")
            click("Check local SDK")
            p.get_by_text("WORKER_UNAVAILABLE",exact=False).first.wait_for()
            wait()
        mark("")
    except Exception:
        print(p.locator("body").inner_text()[:1100])
        p.screenshot(path=out/"error.jpg")
        raise
    finally:
        cd.send('Page.stopScreencast')
        (out/(prefix+".json")).write_text(json.dumps(frames))
try:
    with sync_playwright() as pw:
        browser=pw.chromium.launch(env={**os.environ,"LD_LIBRARY_PATH":str(Path(".browser-libs/usr/lib/x86_64-linux-gnu").resolve())})
        print("Chromium",browser.version)
        for f,n in [(W/"live_demo.py",18595),("dashboard.py",18594)]:
            if len(sys.argv)>2 and str(n)!=sys.argv[2]:continue
            url=serve(f,n)
            p=browser.new_page(viewport={"width":1920,"height":1080},device_scale_factor=1)
            record(p,url)
            p.close()
        browser.close()
finally:
    for app in apps:app.terminate()
