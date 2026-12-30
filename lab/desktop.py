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
MEDIA=os.environ.get("DUPLEX_MEDIA")=="1"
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
        except (OSError,ValueError,IndexError):
            pass
        time.sleep(0.2)
    raise RuntimeError("Readiness timeout")


def text(page,sel):
    return (page.locator(sel).text_content() or "").strip()


def receipt(page):
    return json.loads(page.locator("#proof").text_content())


def av(page,code,people):
    until(lambda:(
        text(page,"#code")==code and text(page,"#people")==people and
        text(page,"#a").startswith("620 Hz") and text(page,"#b").startswith("1130 Hz") and
        int(text(page,"#frames").split()[0])>=4 and text(page,"#result")=="AV zgodne" and
        not page.is_disabled("#record")
    ),30)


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
    until(lambda:text(page,"#height").startswith("Kursor "),30)
    before=receipt(page)
    page.click("#start")
    av(page,"1280","1")
    counts=page.locator("#frames").inner_text()
    until(lambda:text(page,"#frames")!=counts,30)
    page.select_option("#scene","X")
    until(lambda:text(page,"#code")=="—" and page.is_disabled("#record"),30)
    # Ensure several new frames have really crossed the media link.
    frames=int(page.locator("#frames").inner_text().split()[0])
    until(lambda:int(text(page,"#frames").split()[0])>frames+4,30)
    check(page.is_disabled("#record"),"Occluded document was accepted")
    page.select_option("#scene","B")
    av(page,"1820","2")
    check(page.inner_text("#color")=="Fiolet","Wrong swatch")
    print("PASS simultaneous audio A/B + video + decoded A, obscured, B")
    page.check("#drop")
    page.click("#record")
    until(lambda:"ACK pominięty" in text(page,"#message"),30)
    page.uncheck("#drop")
    page.click("#retry")
    until(lambda:"Odzyskano zapis" in text(page,"#message"),30)
    one=receipt(page)
    check(one["seq"]==before["seq"]+1 and one["last"]["scene"]=="B","Replay mismatch")
    page.select_option("#scene","A")
    av(page,"1280","1")
    page.check("#drop")
    page.click("#record")
    until(lambda:"ACK pominięty" in text(page,"#message"),30)
    page.click("#restart")
    until(lambda:"sesja 2" in text(page,"#link"),30)
    av(page,"1280","1")
    second=receipt(page)
    check(second["seq"]==one["seq"]+1 and second["last"]["previous"]==one["tag"],
          "Chain mismatch after interruption")
    check(second["verified"] is False and second["storage"]=="sqlite","Wrong receipt")
    page.click("#stop")
    check(page.is_disabled("#record"),"Stale recording allowed")
    page.reload()
    until(lambda:text(page,"#height").startswith("Kursor "),30)
    replay=receipt(page)
    check((replay["seq"],replay["tag"])==(second["seq"],second["tag"]),"Reload mismatch")
    check("noVNC_connected" in (viewer.locator("html").get_attribute("class") or "").split(),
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
                page.goto(SITE.replace("/live","/media") if MEDIA and not VERIFY else SITE)
                page.wait_for_selector("#lab" if MEDIA and not VERIFY else "#start")
                print("Desktop ready • http://127.0.0.1:6080/vnc.html?autoconnect=1&resize=scale")
                if VERIFY:
                    observer=pw.chromium.launch(executable_path="/usr/bin/chromium",headless=True)
                    try:
                        integration(page,observer)
                        if MEDIA:
                            from media_test import verify_media
                            verify_media(page,observer)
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
