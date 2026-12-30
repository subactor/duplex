"""Download the public Polish model at build time only, never on a user request."""
from hashlib import md5,sha256
from pathlib import Path, PurePosixPath
from urllib.request import urlopen
import io
import os
import shutil
import zipfile

MODEL="vosk-model-small-pl-0.22"
URL="https://alphacephei.com/vosk/models/"+MODEL+".zip"
# Size and legacy transfer checksum from the upstream catalogue.
SIZE=52979372
CATALOG_MD5="91cbbd6231320467da672be31827b6ac"


def install():
    with urlopen(URL,timeout=120) as response:
        if not response.url.startswith("https://"):
            raise ValueError("Unexpected redirect")
        raw=response.read(SIZE+1)
    if len(raw)!=SIZE or md5(raw,usedforsecurity=False).hexdigest()!=CATALOG_MD5:
        raise ValueError("Model archive differs from catalogue")
    pin=os.environ.get("DUPLEX_VOSK_SHA256","")
    tag=sha256(raw).hexdigest()
    if pin and pin!=tag:
        raise ValueError("Model SHA-256 mismatch")
    root=Path("/opt/vosk/pl")
    root.mkdir(parents=True,exist_ok=False)
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        if sum(x.file_size for x in archive.infolist())>300_000_000:
            raise ValueError("Unexpected size")
        for entry in archive.infolist():
            parts=PurePosixPath(entry.filename).parts
            if not parts or parts[0]!=MODEL or ".." in parts or "\\" in entry.filename:
                raise ValueError("Model path")
            if entry.is_dir():
                continue
            dst=root.joinpath(*parts[1:])
            dst.parent.mkdir(exist_ok=True,parents=True)
            with archive.open(entry) as inp,dst.open("xb") as out:
                shutil.copyfileobj(inp,out)
    if not (root/"am/final.mdl").is_file():
        raise ValueError("Missing acoustic model")
    (root.parent/"model.sha256").write_text(tag+"  "+MODEL+".zip\n")
    print(MODEL,"SHA-256",tag)


if __name__=="__main__":
    install()
