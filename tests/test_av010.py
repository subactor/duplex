import os
import io
import shutil
import array
import pytest
from studio import documents
from media.codec import roundtrip


def test_vp8_opus_ocr():
    if os.name!="posix" or not all(shutil.which(k) for k in ("ffmpeg","tesseract")):
        pytest.skip("requires Linux media test image")
    pytest.importorskip("PIL")
    from media.fixtures import card
    img=io.BytesIO()
    card().save(img,"PNG")
    wav=documents.run(["ffmpeg","-v","error","-f","lavfi","-i","sine=frequency=620:duration=1.5",
                       "-f","wav","pipe:1"],b"")
    frame,pcm=roundtrip(img.getvalue(),wav)
    d=documents.analyze(frame,"image/jpeg")
    assert d["fields"]["amount"]["value"]=="1280.00 PLN"
    samples=array.array("f",pcm)
    assert len(samples)>48000 and max(map(abs,samples))>0.03
