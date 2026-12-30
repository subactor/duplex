"""Nonpersonal fixtures for the opt-in lab image only."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import subprocess

def card():
    im=Image.new("RGB",(960,540),"white")
    g=ImageDraw.Draw(im)
    def line(x,y,size,text):
        font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",size)
        g.text((x,y),text,fill="#0b2936",font=font)
    line(55,40,44,"FAKTURA NR 1280/2026")
    line(55,140,38,"Data: 2026-12-30")
    line(55,240,40,"Brutto: 1280,00 PLN")
    line(55,380,30,"PRZYKLAD TESTOWY")
    return im

def create():
    folder=Path("/opt/duplex-fixtures")
    folder.mkdir(exist_ok=True)
    im=card()
    im.save(folder/"card.png")
    im.save(folder/"card.pdf","PDF",resolution=110,quality=95)
    subprocess.run(["espeak-ng","-v","pl","-s","135","-w",str(folder/"speech.wav"),
                    "Dzień dobry. To jest test. Jeden, dwa, trzy. Dziękuję."],check=True)

if __name__=="__main__":
    create()
