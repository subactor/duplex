"""Small, bounded local document reader. No path, URL, macro or action input."""
import io
import os
import re
import subprocess
import threading
import time
from datetime import datetime
from decimal import Decimal


MAX_FILE = 6 * 1024 * 1024
MAX_FRAME = 1024 * 1024
BUSY = threading.BoundedSemaphore(1)
LANG = os.environ.get("DUPLEX_OCR_LANG","pol+eng")


class DocumentError(ValueError):
    pass


def run(cmd,raw,limit=12):
    try:
        job=subprocess.run(cmd,input=raw,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                           timeout=limit,check=False,env=dict(os.environ,OMP_THREAD_LIMIT="1"))
    except subprocess.TimeoutExpired:
        raise DocumentError("TIMEOUT") from None
    except OSError:
        raise DocumentError("ENGINE_UNAVAILABLE") from None
    if job.returncode or len(job.stdout)>16*1024*1024:
        raise DocumentError("UNREADABLE")
    return job.stdout


def image(raw):
    from PIL import Image,ImageOps
    try:
        with Image.open(io.BytesIO(raw),formats=("JPEG","PNG")) as im:
            w,h=im.size
            if min(w,h)<32 or max(w,h)>8000 or w*h>16000000:
                raise DocumentError("IMAGE_LIMIT")
            im=ImageOps.exif_transpose(im)
            im.thumbnail((2100,2100))
            im=im.convert("L")
            buf=io.BytesIO()
            im.save(buf,format="PNG")
            return buf.getvalue()
    except DocumentError:
        raise
    except Exception:
        raise DocumentError("INVALID_IMAGE") from None


def ocr(raw):
    return run(["tesseract","stdin","stdout","-l",LANG,"--psm","6"],image(raw)).decode("utf-8","replace")


def clean(t):
    return "".join(c for c in t if c.isprintable() or c in "\n\t").strip()


def fields(t):
    out={}
    docs=re.findall(r"(?im)^\s*(?:faktura(?:\s+vat)?|invoice)\s+(?:nr\.?|no\.?|number|#)\s*[:#]?\s*([A-Z0-9][A-Z0-9_./-]{1,63})\b", t)
    amounts=re.findall(r"(?im)^\s*(?:do zapłaty|brutto|razem brutto|total)\s*[:=]?\s*([0-9]{1,9}(?:[ \u00a0][0-9]{3})*[.,][0-9]{2})\s*(PLN|EUR|USD|zł)\b", t)
    dates=re.findall(r"(?im)^\s*(?:data(?: wystawienia)?|date)\s*:?\s*(\d{4}-\d\d-\d\d|\d\d[.]\d\d[.]\d{4})\b",t)
    valid_dates=set()
    for x in dates:
        try:
            valid_dates.add(datetime.strptime(x,"%Y-%m-%d" if "-" in x else "%d.%m.%Y").date().isoformat())
        except ValueError:
            pass
    values=set()
    for number,currency in amounts:
        v=Decimal("".join(number.split()).replace(",","."))
        values.add(format(v,".2f")+" "+("PLN" if currency.lower()=="zł" else currency.upper()))
    for k,data in (("id",set(docs)),("amount",values),("date",valid_dates)):
        out[k]=dict(status="CANDIDATE" if len(data)==1 else "CONFLICT" if data else "UNKNOWN",
                    value=next(iter(data)) if len(data)==1 else None)
    return out


def _read(raw,kind,page):
    if not raw or len(raw)>MAX_FILE:
        raise DocumentError("SIZE")
    if type(page) is not int or not 1<=page<=30:
        raise DocumentError("PAGE")
    if kind=="application/pdf" and raw.startswith(b"%PDF-"):
        flat=["-f",str(page),"-l",str(page)]
        txt=clean(run(["pdftotext","-layout",*flat,"-","-"],raw).decode("utf8","replace"))
        if sum(c.isalnum() for c in txt)>=24:
            return txt,"PDF_TEXT"
        png=run(["pdftocairo","-png","-singlefile","-scale-to","1800",*flat,"-","-"],raw)
        return clean(ocr(png)),"PDF_OCR"
    if page!=1:
        raise DocumentError("PAGE")
    if ((kind=="image/png" and raw.startswith(b"\x89PNG\r\n\x1a\n")) or
        (kind=="image/jpeg" and raw.startswith(b"\xff\xd8\xff"))):
        return clean(ocr(raw)),"OCR"
    raise DocumentError("UNSUPPORTED_FORMAT")


def analyze(raw,kind,page=1,*,wait=0):
    if not BUSY.acquire(timeout=wait):
        raise DocumentError("BUSY")
    try:
        start=time.monotonic()
        text,engine=_read(raw,kind,page)
        capped=len(text)>30000
        preview=text[:30000]
        return dict(schema="subactor.duplex/document-read/v1",engine=engine,page=page,
                    state="REVIEW" if text and not capped else "UNKNOWN",
                    elapsed_ms=round((time.monotonic()-start)*1000),chars=len(text),
                    truncated=capped,text=preview,fields=fields("" if capped else preview),
                    execution_authority=False,verified=False)
    finally:
        BUSY.release()


def silhouettes(raw):
    """Count candidate full-body regions. No identities, face vectors or saved crops."""
    if not BUSY.acquire(blocking=False):
        raise DocumentError("BUSY")
    try:
        try:
            import cv2
            import numpy as np
        except ImportError:
            raise DocumentError("ENGINE_UNAVAILABLE") from None
        if not raw.startswith(b"\xff\xd8\xff") or len(raw)>MAX_FRAME:
            raise DocumentError("FORMAT")
        cv2.setNumThreads(1)
        frame=cv2.imdecode(np.frombuffer(image(raw),dtype=np.uint8),cv2.IMREAD_GRAYSCALE)
        if frame is None:
            raise DocumentError("INVALID_IMAGE")
        h,w=frame.shape
        scale=min(1,640/max(w,h))
        if w*scale<64 or h*scale<128:
            raise DocumentError("IMAGE_LIMIT")
        if scale<1:
            frame=cv2.resize(frame,(round(w*scale),round(h*scale)),interpolation=cv2.INTER_AREA)
        model=cv2.HOGDescriptor()
        model.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())
        regions,_=model.detectMultiScale(frame,winStride=(8,8),padding=(8,8),scale=1.08)
        return dict(schema="subactor.duplex/regions/v1",engine="HOG",candidates=len(regions),
                    state="REVIEW" if len(regions) else "NO_DETECTIONS",
                    verified=False,execution_authority=False)
    finally:
        BUSY.release()
