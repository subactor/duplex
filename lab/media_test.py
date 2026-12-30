"""Local fixture qualification. The browser never requests device permission in this test."""
import json
import re
import time
from urllib.request import urlopen


def require(ok,reason):
    if not ok:
        raise RuntimeError(reason)


def text(page,sel):
    return (page.locator(sel).text_content() or "").strip()


def until(test,seconds=30):
    limit=time.monotonic()+seconds
    while time.monotonic()<limit:
        try:
            if test():
                return
        except (OSError,ValueError,IndexError):
            pass
        time.sleep(0.2)
    raise RuntimeError("Readiness timeout")


def verify_media(page,observer):
    root="http://127.0.0.1:8045/studio/media"
    page.goto(root)
    page.wait_for_selector("#lab")
    require(not page.is_checked("#camera") and not page.is_checked("#mic"),"Unexpected default")
    page.click("#pdf")
    until(lambda:"PDF_OCR" in text(page,"#docstate"),35)
    require("1280.00 PLN" in text(page,"#fields"),"Invoice field not found")
    with urlopen(root+"/sample/card.png",timeout=8) as r:
        sample=r.read()
    page.set_input_files("#file",{"name":"test.png","mimeType":"image/png","buffer":sample})
    page.click("#analyze")
    until(lambda:text(page,"#docstate").startswith("OCR") and "1280.00 PLN" in text(page,"#fields"),30)
    print("PASS document PDF and PNG • OCR amount")
    viewer=observer.new_page(permissions=[])
    viewer.goto("http://127.0.0.1:6080/vnc.html?autoconnect=1&resize=scale&view_only=1")
    until(lambda:"noVNC_connected" in (viewer.locator("html").get_attribute("class") or "").split(),30)
    page.click("#lab")
    until(lambda:(
        (m:=re.search(r"(\d+) klatek .*?(\d+) pakiet",text(page,"#stats"))) is not None
        and int(m.group(1))>=10 and int(m.group(2))>=10
        and "1280" in text(page,"#readout")
        and "HOG · kandydaci" in text(page,"#regions")
        and re.search(r"dobry|test|jeden|dwa|trzy|dziękuję",text(page,"#transcript"),re.I) is not None
    ),60)
    until(lambda:"dwa zgodne" in text(page,"#stable") and "ms (n=" in text(page,"#timing"),45)
    # A true simultaneous test: submit a PDF with the decoded channels still active.
    page.click("#pdf")
    until(lambda:"PDF_OCR" in text(page,"#docstate"),35)
    require("1280.00 PLN" in text(page,"#fields"),"Concurrent upload failed")
    until(lambda:"1280" in text(page,"#readout"),25)
    page.click("#pause")
    until(lambda:"Obraz przerwa" in text(page,"#health") and
          text(page,"#readout")=="—" and text(page,"#stable")=="—",30)
    before=page.evaluate("()=>active.ack")
    until(lambda:page.evaluate("()=>active.ack")>=before+10,12)
    require(text(page,"#readout")=="—","Stale OCR during break")
    page.click("#pause")
    until(lambda:"1280" in text(page,"#readout") and "Obraz świeży" in text(page,"#health"),30)
    until(lambda:page.evaluate("()=>active.sttTime?.n>=10 && active.ocrTime?.n>=2"),30)
    timing=page.evaluate("()=>({stt:active.sttTime,ocr:active.ocrTime,acks:active.ack})")
    print("DUPLEX_METRICS "+json.dumps(timing,separators=(",",":")))
    print("PASS MEDIA011 • live upload, paused video, fresh OCR and continued speech")
    page.click("#finish")
    until(lambda:text(page,"#asr")=="Zakończono",30)
    require(page.evaluate("()=>active.final && active.ack===active.seq && !active.sent.size"),
            "Missing STT acknowledgement")
    require("noVNC_connected" in (viewer.locator("html").get_attribute("class") or "").split(),"No desktop")
    page.click("#stop")
    require(page.is_enabled("#lab") and page.inner_text("#transcript")=="—","Stream not cleared")
    page.click("#clear")
    require(page.text_content("#document")=="—","Document not cleared")
    viewer.close()
    print("PASS MEDIA010 • noVNC, WebRTC, OCR, Polish speech and cleanup")
