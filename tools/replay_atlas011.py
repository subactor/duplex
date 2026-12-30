"""Read the pinned Atlas only. No raw text, fields or audio in the report."""
from pathlib import Path
from PIL import Image
import argparse
import io
import json
import hashlib
import subprocess
import zipfile
from media.codec import roundtrip
from studio.documents import analyze, run

SHA="c9c70d2f1f4d14989c5e11832f3fda260562523b3613fb47c0c3d844caef1fc9"
ROOT=Path(__file__).resolve().parents[1]


def check(payload,*args):
    cmd=["node",str(ROOT/"tests/quality011.cjs"),*args]
    p=subprocess.run(cmd,input=payload,capture_output=True,check=True,timeout=12)
    return json.loads(p.stdout.splitlines()[-1])


def main(path):
    with path.open("rb") as f:
        if hashlib.file_digest(f,"sha256").hexdigest()!=SHA:
            raise ValueError("Atlas version mismatch")
    stats={"pdf_ms":[],"webm_frame_ms":[],"pages":0,"pdf_text":0,"png":0,"invoice_fields":0,
           "matching_pairs":0,"audio_windows":[],"stt":"NOT_RUN","verified":False}
    invoices=[]
    voices=[]
    with zipfile.ZipFile(path) as z:
        for entry in z.namelist():
            if entry.endswith(".pdf"):
                raw=z.read(entry)
                d=analyze(raw,"application/pdf")
                stats["pdf_ms"].append(d["elapsed_ms"])
                stats["pages"]+=1
                stats["pdf_text"]+=int(d["engine"]=="PDF_TEXT" and d["chars"]>0)
                if "/onitok-com/host/office/sample/wydruk-" in entry:
                    keys=("id","amount")
                    invoices.append((raw,d))
                    stats["invoice_fields"]+=sum(d["fields"][k]["status"]=="CANDIDATE" for k in keys)
                    im=run(["pdftocairo","-png","-singlefile","-scale-to","1700","-","-"],raw)
                    ref=analyze(im,"image/png")
                    stats["matching_pairs"]+=int(all(d["fields"][k]["status"]=="CANDIDATE"
                                and d["fields"][k]==ref["fields"][k] for k in keys))
            if entry.endswith("/docs/preview-desktop.png"):
                stats["png"]+=int(analyze(z.read(entry),"image/png")["chars"]>0)
            if "voice-capture-path/" in entry and entry.endswith(".wav"):
                voices.append(z.read(entry))
                audio=run(["ffmpeg","-v","error","-i","pipe:0","-ac","1","-ar","48000",
                           "-f","f32le","pipe:1"],z.read(entry))
                n=subprocess.run(["node",str(ROOT/"tests/pcm010.cjs"),"--stream"],
                                 input=audio,capture_output=True,check=True,timeout=10)
                stats["audio_windows"].append(int(n.stdout))
    stats["simultaneous_webm"]=[]
    for (raw,d),voice in zip(invoices,voices):
        png=run(["pdftocairo","-png","-singlefile","-scale-to","1280","-","-"],raw)
        frame,pcm=roundtrip(png,voice)
        ref=analyze(frame,"image/jpeg")
        stats["webm_frame_ms"].append(ref["elapsed_ms"])
        count=sum(d["fields"][k]["status"]=="CANDIDATE" and d["fields"][k]==ref["fields"][k]
                  for k in ("id","amount"))
        with Image.open(io.BytesIO(frame)) as image:
            q=check(image.convert("RGBA").tobytes(),"--frame",str(image.width),str(image.height))
        speech=check(pcm,"--stream")
        stats["simultaneous_webm"].append(dict(ocr_matches=count,video=q,audio=speech))
    print(json.dumps(stats))
    return stats


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive",type=Path)
    main(p.parse_args().archive)
