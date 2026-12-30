"""Bounded PCM stream and optional offline Polish recognizer. No audio files written."""
import json
import os
import threading
import time

from duplex.contract import Fault, parse

RATE=16000
SAMPLES=3200
WORD_BYTES=2
CHUNK=SAMPLES*WORD_BYTES
MIN_SECONDS=30
MAX_SECONDS=300
MAX_CONFIGURED_SECONDS=3600
LOCK=threading.Lock()
_MODEL=None


def max_seconds(env=None):
    source = os.environ if env is None else env
    raw = source.get("DUPLEX_SESSION_MAX_SECONDS")
    if raw is None or not str(raw).strip():
        return MAX_SECONDS
    text = str(raw).strip()
    if not text.isdecimal():
        raise ValueError("INVALID_SESSION_LIMIT")
    value = int(text)
    if not MIN_SECONDS <= value <= MAX_CONFIGURED_SECONDS:
        raise ValueError("INVALID_SESSION_LIMIT")
    return value


def load_model():
    global _MODEL
    if _MODEL is None:
        from vosk import Model, SetLogLevel
        SetLogLevel(-1)
        _MODEL=Model(os.environ.get("DUPLEX_VOSK_PATH","/opt/vosk/pl"))
    return _MODEL


def offline():
    from vosk import KaldiRecognizer
    r=KaldiRecognizer(load_model(),RATE)
    r.SetWords(True)
    return r


def begin(raw):
    obj=parse(raw)
    if (set(obj)!={"schema","rate","format","consent","epoch"} or
        obj["schema"]!="subactor.duplex/stt-open/v1" or obj["format"]!="s16le-mono" or
        obj["consent"] is not True or type(obj["rate"]) is not int or obj["rate"]!=RATE or
        type(obj["epoch"]) is not int or not 1<=obj["epoch"]<=2**31-1):
        raise Fault("STT_BINDING")
    return obj["epoch"]


class Stream:
    def __init__(self,epoch,recognizer,max_seconds=None):
        self.epoch=epoch
        self.rec=recognizer
        self.seq=0
        self.closed=False
        self.max_seconds=MAX_SECONDS if max_seconds is None else int(max_seconds)
        self.start=time.monotonic()

    def reply(self,kind,text=""):
        if not isinstance(text,str) or len(text)>4000:
            raise Fault("STT_OUTPUT")
        return dict(schema="subactor.duplex/stt/v1",epoch=self.epoch,seq=self.seq,
                    kind=kind,text=text,verified=False,execution_authority=False)

    def recognized(self,kind,raw):
        result=json.loads(raw)
        reply=self.reply(kind,result.get("text",""))
        words=result.get("result") or []
        scores=[w["conf"] for w in words if isinstance(w,dict) and
                type(w.get("conf")) in (float,int) and 0<=w["conf"]<=1]
        reply["words"]=len(words)
        reply["confidence"]=round(sum(scores)/len(scores),3) if scores and len(words)==len(scores) else None
        return reply

    def push(self,packet):
        if self.closed or len(packet)!=4+CHUNK:
            raise Fault("STT_LENGTH")
        if int.from_bytes(packet[:4],"big")!=self.seq+1:
            raise Fault("STT_SEQUENCE")
        if self.seq>=self.max_seconds*5 or self.seq>5*(time.monotonic()-self.start)+15:
            raise Fault("STT_LIMIT")
        self.seq+=1
        if self.rec.AcceptWaveform(packet[4:]):
            return self.recognized("segment",self.rec.Result())
        return self.reply("partial",json.loads(self.rec.PartialResult()).get("partial",""))

    def finish(self):
        if self.closed:
            raise Fault("STT_CLOSED")
        self.closed=True
        return self.recognized("final",self.rec.FinalResult())
