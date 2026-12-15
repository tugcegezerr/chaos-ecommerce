"""Run with the virtual environment Python, from the project root."""
from pathlib import Path
import subprocess
import hashlib
import zipfile
import sys
import os

REV = "0512cf34b6e6aabf875d2ec0ef4230818401a390"
REF = Path("local/reference")
py = sys.executable

def run(*args, **kw):
    subprocess.run(args,check=True,**kw)

def download(url,path,digest):
    path=Path(path)
    if not path.exists():
        run("curl.exe","-fsSL","--max-time","240",url,"-o",path)
    if hashlib.sha256(path.read_bytes()).hexdigest().upper()!=digest:
        raise ValueError(f"{path} SHA-256 uyuşmadı. Kaynak sürümünü inceleyin.")
    return zipfile.ZipFile(path)

def source():
    if not REF.exists():
        url = os.environ.get("CHAOS_SOURCE_URL", "")
        if not url.startswith("https://"):
            raise SystemExit("CHAOS_SOURCE_URL must specify the HTTPS source repository.")
        run("git","clone","--no-checkout","--",url,REF)
        run("git","-C",REF,"checkout","--detach",REV)
    if subprocess.check_output(["git","-C",REF,"rev-parse","HEAD"]).decode().strip()!=REV:
        raise ValueError("Kaynak sürümü farklı")
    run("git","-C",REF,"diff","--exit-code","HEAD","--","chaos")

def data():
    files=[f"olist_{s}_dataset.csv" for s in ("orders","customers","order_payments")]
    missing=[name for name in files if not (Path("raw")/name).exists()]
    if missing:
        with download("https://www.kaggle.com/api/v1/datasets/download/olistbr/brazilian-ecommerce",
                      "raw/olist.zip","967E41E04FC306FE604E2A693F488995A8B41E5047418F8A5C8E4ABD6DECA784") as z:
            for name in missing:
                z.extract(name,"raw")
    run(py,"archive.py")

def tools():
    with download("https://www.fourmilab.ch/random/random.zip","local/ent.zip",
                  "C14ED62DB24511848D6B37D4BF8869185B65BE9042FFAD5272257F3A249569EC") as z:
        z.extract("ent.exe","local/ent")
    with download("https://csrc.nist.gov/CSRC/media/Projects/Random-Bit-Generation/documents/sts-2_1_2.zip",
                  "local/sts.zip","0238D2F1D26E120E3CC748ED2D4C674CDC636DE37FC4027C76CC2A394FFF9157") as z:
        z.extractall("local/sts")
    root=Path("local/sts/sts-2.1.2/sts-2.1.2")
    run(py,"-m","ziglang","cc","-O2","-fcommon",*Path(root/"src").glob("*.c"),"-o",root/"assess.exe")

if __name__=="__main__":
    for path in ("local","raw"):
        Path(path).mkdir(exist_ok=True)
    source()
    data()
    if "--tools" in sys.argv:
        tools()
