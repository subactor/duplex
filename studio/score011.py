"""Offline Polish speech qualification. Keep waveforms, references and hypotheses out of logs."""
import argparse
import json
from pathlib import Path
import re
import statistics
import time
import unicodedata
import subprocess
from . import speech

SAMPLE="Dzień dobry. To jest test. Jeden, dwa, trzy. Dziękuję."


def tokens(text):
    return re.findall(r"[^\W_]+",unicodedata.normalize("NFC",text).casefold())


def score(ref,hyp):
    a=tokens(ref)
    b=tokens(hyp)
    if not a or max(len(a),len(b))>1000:
        raise ValueError("Reference or hypothesis length outside test range")
    line=list(range(len(b)+1))
    for ix,w in enumerate(a,1):
        next_line=[ix]
        for j,y in enumerate(b,1):
            next_line.append(min(line[j]+1,next_line[-1]+1,line[j-1]+int(w!=y)))
        line=next_line
    return dict(reference_words=len(a),observed_words=len(b),edits=line[-1],
                wer=round(line[-1]/len(a),4))


def evaluate(pcm,ref,recognizer,pace=time.sleep):
    if not 0<len(pcm)<=60*32000 or len(pcm)%2:
        raise ValueError("Expected 1 to 960000 mono samples")
    stream=speech.Stream(1,recognizer)
    chunks=[]
    latency=[]
    partials=0
    start=time.monotonic()
    for seq,i in enumerate(range(0,len(pcm),speech.CHUNK),1):
        packet=seq.to_bytes(4,"big")+pcm[i:i+speech.CHUNK].ljust(speech.CHUNK,b"\x00")
        pace(max(0,start+seq/5-time.monotonic()))
        t=time.monotonic()
        result=stream.push(packet)
        latency.append(round((time.monotonic()-t)*1000,1))
        if result["kind"]=="segment":
            chunks.append(result["text"])
        elif result["text"]:
            partials+=1
    t=time.monotonic()
    result=stream.finish()
    chunks.append(result["text"])
    final_ms=round((time.monotonic()-t)*1000,1)
    summary=score(ref," ".join(chunks))
    summary.update(windows=stream.seq,nonempty_partials=partials,
                   recognition_p50_ms=statistics.median(latency),
                   recognition_p95_ms=sorted(latency)[(len(latency)*95-1)//100],
                   final_ms=final_ms,verified=False,execution_authority=False)
    return summary


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wav",type=Path)
    parser.add_argument("--reference",type=Path)
    args=parser.parse_args()
    if bool(args.wav)!=bool(args.reference):
        parser.error("Provide both a local WAV and a UTF-8 reference file")
    wav=args.wav or Path("/opt/duplex-fixtures/speech.wav")
    if wav.stat().st_size>16*1024*1024 or (args.reference and args.reference.stat().st_size>20000):
        parser.error("File size limit")
    ref=args.reference.read_text(encoding="utf-8") if args.reference else SAMPLE
    converted=subprocess.run(["ffmpeg","-v","error","-f","wav","-i","pipe:0","-t","61",
                              "-ac","1","-ar","16000","-f","s16le","pipe:1"],
                             input=wav.read_bytes(),capture_output=True,check=True,timeout=20)
    start=time.monotonic()
    rec=speech.offline()
    init=round((time.monotonic()-start)*1000)
    report=evaluate(converted.stdout,ref,rec)
    report.update(test="duplex011-asr",model_init_ms=init,source="local" if args.wav else "synthetic-pl")
    print(json.dumps(report))
    if report["observed_words"]==0 or report["wer"]>=1:
        raise SystemExit("Speech smoke test did not improve on an empty transcript")


if __name__=="__main__":
    main()
