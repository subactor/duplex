"""Dedicated noVNC desktop for the synthetic lab. No system devices or host mounts."""
import json
import os
import signal
import subprocess
import time
from pathlib import Path
from urllib.request import urlopen
from playwright.sync_api import sync_playwright

SITE="http://127.0.0.1:8045/studio/live"
VNC="http://127.0.0.1:6080/vnc.html?autoconnect=1&resize=scale&view_only=1"
VERIFY=os.environ.get("DUPLEX_VERIFY")=="1"


def check(ok,reason):
    if not ok:
        raise RuntimeError(reason)


def until(test, seconds=18):
    limit=time.monotonic()+seconds
    while time.monotonic()<limit:
        try:
            if test():
                return
        except (OSError,ValueError):
            pass
        time.sleep(0.2)
    raise RuntimeError("Readiness timeout")


def receipt(page):
    return json.loads(page.locator("#proof").text_content())


def av(page,code,people):
    page.wait_for_function("""([code,people])=>{
        const text=id=>document.getElementById(id).textContent
        return text("code")===code && text("people")===people &&
          text("a").startsWith("620 Hz") && text("b").startsWith("1130 Hz") &&
          Number.parseInt(text("frames"))>=4 && text("result")==="AV zgodne" &&
          !document.getElementById("record").disabled
    }""",arg=[code,people],timeout=30000)


def integration(page,observer):
    # Independent VNC client. The second browser is headless to avoid screen recursion.
    viewer=observer.new_page(permissions=[])
    viewer.goto(VNC)
    viewer.wait_for_function("""()=>{
      const c=document.querySelector('#noVNC_container canvas')
      return c && c.width>=1000 && c.height>=600 &&
          document.documentElement.classList.contains('noVNC_connected')
    }""",timeout=30000)
    viewer.wait_for_function("""()=>{
      const c=document.querySelector('#noVNC_container canvas')
      const g=c.getContext('2d')
      if(!g)return false
      let min=255,max=0
      for(let y=40;y<c.height;y+=36)for(let x=10;x<c.width;x+=36){
        const r=g.getImageData(x,y,1,1).data[0]
        min=Math.min(min,r);max=Math.max(max,r)
      }
      return max-min>100
    }""",timeout=20000)
    print("PASS noVNC • WebSocket and framebuffer")
    page.wait_for_function("() => document.querySelector('#height').textContent.startsWith('Kursor ')")
    before=receipt(page)
    page.click("#start")
    av(page,"1280","1")
    counts=page.locator("#frames").inner_text()
    page.wait_for_function("(s)=>document.querySelector('#frames').textContent!==s",arg=counts)
    page.select_option("#scene","X")
    page.wait_for_function("""()=>document.querySelector('#code').textContent==='—' &&
        document.querySelector('#record').disabled""")
    # Ensure several new frames have really crossed the media link.
    frames=int(page.locator("#frames").inner_text().split()[0])
    page.wait_for_function("(n)=>parseInt(document.querySelector('#frames').textContent)>n+4",arg=frames)
    check(page.is_disabled("#record"),"Occluded document was accepted")
    page.select_option("#scene","B")
    av(page,"1820","2")
    check(page.inner_text("#color")=="Fiolet","Wrong swatch")
    print("PASS simultaneous audio A/B + video + decoded A, obscured, B")
    page.check("#drop")
    page.click("#record")
    page.wait_for_function("()=>document.querySelector('#message').textContent.includes('ACK pominięty')")
    page.uncheck("#drop")
    page.click("#retry")
    page.wait_for_function("()=>document.querySelector('#message').textContent.includes('Odzyskano zapis')")
    one=receipt(page)
    check(one["seq"]==before["seq"]+1 and one["last"]["scene"]=="B","Replay mismatch")
    page.select_option("#scene","A")
    av(page,"1280","1")
    page.check("#drop")
    page.click("#record")
    page.wait_for_function("()=>document.querySelector('#message').textContent.includes('ACK pominięty')")
    page.click("#restart")
    page.wait_for_function("()=>document.querySelector('#link').textContent.includes('sesja 2')")
    av(page,"1280","1")
    second=receipt(page)
    check(second["seq"]==one["seq"]+1 and second["last"]["previous"]==one["tag"],
          "Chain mismatch after interruption")
    check(second["verified"] is False and second["storage"]=="sqlite","Wrong receipt")
    page.click("#stop")
    check(page.is_disabled("#record"),"Stale recording allowed")
    page.reload()
    page.wait_for_function("()=>document.querySelector('#height').textContent.startsWith('Kursor ')")
    replay=receipt(page)
    check((replay["seq"],replay["tag"])==(second["seq"],second["tag"]),"Reload mismatch")
    check(viewer.locator("html").evaluate("(e)=>e.classList.contains('noVNC_connected')"),
          "noVNC disconnected")
    print(json.dumps({"test":"duplex09","stage":"READ_BACK","cursor":replay["seq"],
                      "tip":replay["tag"],"verified":False,"execution_authority":False}))


def main():
    processes=[]
    def launch(*args):
        p=subprocess.Popen(args,stdin=subprocess.DEVNULL)
        processes.append(p)
        return p
    for name in ("HOME","XDG_RUNTIME_DIR"):
        Path(os.environ[name]).mkdir(mode=0o700,parents=True,exist_ok=True)
    signal.signal(signal.SIGTERM,lambda *_:raise_exit())
    try:
        display=os.environ["DISPLAY"]
        launch("Xvfb",display,"-screen","0","1440x960x24","-nolisten","tcp","-noreset")
        until(lambda:subprocess.run(["xdpyinfo","-display",display],stdout=subprocess.DEVNULL,
                                     stderr=subprocess.DEVNULL).returncode==0)
        launch("x11vnc","-display",display,"-localhost","-forever","-shared","-nopw",
               "-rfbport","5900","-noxdamage","-nosel","-quiet")
        launch("websockify","--web=/usr/share/novnc","6080","127.0.0.1:5900")
        until(lambda:urlopen("http://127.0.0.1:6080/vnc.html",timeout=2).status==200)
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path="/usr/bin/chromium",headless=False,
                args=["--window-size=1440,960","--window-position=0,0","--disable-dev-shm-usage",
                      "--disable-background-timer-throttling","--disable-renderer-backgrounding"])
            try:
                page=browser.new_page(no_viewport=True,permissions=[])
                errors=[]
                page.on("pageerror",lambda e:errors.append(str(e)))
                page.goto(SITE)
                page.wait_for_selector("#start")
                print("Desktop ready • http://127.0.0.1:6080/vnc.html?autoconnect=1&resize=scale")
                if VERIFY:
                    observer=pw.chromium.launch(executable_path="/usr/bin/chromium",headless=True)
                    try:
                        integration(page,observer)
                        check(not errors,str(errors))
                        print("PASS desktop integration")
                    finally:
                        observer.close()
                else:
                    while browser.is_connected() and not page.is_closed():
                        check(all(p.poll() is None for p in processes),"Desktop service stopped")
                        page.wait_for_timeout(1000)
            finally:
                browser.close()
    finally:
        for p in reversed(processes):
            if p.poll() is None:
                p.terminate()
                try:
                    p.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    p.kill()
                    p.wait()


def raise_exit():
    raise SystemExit(0)


if __name__=="__main__":
    main()
