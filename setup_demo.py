"""Run with the virtual environment Python. Works from any directory on Windows, macOS and Linux."""
from pathlib import Path
import urllib.request
import subprocess
import hashlib
import zipfile
import platform
import shutil
import sys
import os

REV = "0512cf34b6e6aabf875d2ec0ef4230818401a390"
ROOT = Path(__file__).resolve().parent
LOCAL = ROOT/"local"
RAW = ROOT/"raw"
REF = LOCAL/"reference"
EXE = ".exe" if os.name=="nt" else ""
py = sys.executable

def run(*args, **kw):
    subprocess.run(args,check=True,**kw)

def fetch(url,path):
    curl = shutil.which("curl")
    if curl:
        run(curl,"-fsSL","--max-time","240",url,"-o",path)
        return
    part = path.with_name(path.name+".part")
    with urllib.request.urlopen(url,timeout=240) as response, part.open("wb") as f:
        shutil.copyfileobj(response,f)
    part.replace(path)

def download(url,path,digest):
    path=Path(path)
    if not path.exists():
        fetch(url,path)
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
    missing=[name for name in files if not (RAW/name).exists()]
    if missing:
        with download("https://www.kaggle.com/api/v1/datasets/download/olistbr/brazilian-ecommerce",
                      RAW/"olist.zip","967E41E04FC306FE604E2A693F488995A8B41E5047418F8A5C8E4ABD6DECA784") as z:
            for name in missing:
                z.extract(name,RAW)
    run(py,ROOT/"archive.py",cwd=ROOT)

def cc(sources,output):
    target=[]
    if sys.platform=="darwin":
        # Zig 0.13 cannot link against newer macOS SDKs it does not know; target macOS 13 instead.
        arch={"arm64":"aarch64"}.get(platform.machine(),platform.machine())
        target=["-target",f"{arch}-macos.13.0"]
    run(py,"-m","ziglang","cc",*target,"-O2","-fcommon",*sources,"-o",output,
        *([] if os.name=="nt" else ["-lm"]))

def tools():
    ent=LOCAL/"ent"
    with download("https://www.fourmilab.ch/random/random.zip",LOCAL/"ent.zip",
                  "C14ED62DB24511848D6B37D4BF8869185B65BE9042FFAD5272257F3A249569EC") as z:
        if os.name=="nt":
            z.extract("ent.exe",ent)
        else:
            z.extractall(ent)
    if os.name!="nt":
        # The official ZIP ships a Windows binary plus its C source: build ENT from that source here.
        cc(sorted(ent.glob("*.c")),ent/"ent")
    with download("https://csrc.nist.gov/CSRC/media/Projects/Random-Bit-Generation/documents/sts-2_1_2.zip",
                  LOCAL/"sts.zip","0238D2F1D26E120E3CC748ED2D4C674CDC636DE37FC4027C76CC2A394FFF9157") as z:
        z.extractall(LOCAL/"sts")
    root=LOCAL/"sts/sts-2.1.2/sts-2.1.2"
    cc(sorted((root/"src").glob("*.c")),root/f"assess{EXE}")

if __name__=="__main__":
    for path in (LOCAL,RAW):
        path.mkdir(exist_ok=True)
    source()
    data()
    if "--tools" in sys.argv:
        tools()
