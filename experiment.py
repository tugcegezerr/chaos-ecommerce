import hashlib
import os
import json
from systems import System, Invalid, DEFAULT, measure
import shutil
import subprocess
import sys
import tempfile
import numpy as np
from vault import ROOT
from chaos import quantize
from chaos.system import rk4_step, chaotic_system

TOOLS = ROOT/"local"
STS = TOOLS/"sts/sts-2.1.2/sts-2.1.2"
EXE = ".exe" if os.name=="nt" else ""
ENT = TOOLS/f"ent/ent{EXE}"
ASSESS = STS/f"assess{EXE}"

def exponent(start, f=chaotic_system, steps=10000):
    x = np.array(start,dtype=float)
    for _ in range(2000):
        x = rk4_step(f,x,.01)
    return measure(lambda state:rk4_step(f,state,.01),x,.01,steps,10)[1]

def statistics(data,folder):
    file = folder/"input.bin"
    file.write_bytes(data)
    try:
        ent = subprocess.check_output([ENT,file],timeout=6).decode("ascii")
    except subprocess.TimeoutExpired:
        ent = "ENT 6 saniyelik süre sınırını aştı."
    except (OSError,subprocess.SubprocessError):
        ent = "ENT başlatılamadı veya hata koduyla kapandı."
    try:
        shutil.copytree(STS/"templates",folder/"templates")
        base = folder/"experiments/AlgorithmTesting"
        for d in (STS/"experiments/AlgorithmTesting").iterdir():
            if d.is_dir():
                (base/d.name).mkdir(parents=True)
        result = subprocess.run([ASSESS,"1000000"],cwd=folder,timeout=30,
                       input=b"0\ninput.bin\n1\n0\n1\n1\n",stdout=subprocess.PIPE)
        if (result.returncode!=1 or b"Statistical Testing Complete" not in result.stdout
                or "BITSREAD = 1000000" not in (base/"freq.txt").read_text()):
            raise ValueError
        results = {}
        for d in sorted(base.iterdir()):
            if not d.is_dir():
                continue
            stats = (d/"stats.txt").read_text()
            p = (d/"results.txt").read_text().split()
            if "PI ESTIMATOR CRITERIA NOT MET" in stats:
                results[d.name] = "Uygulanamadı · birlerin oranı önkoşulu sağlanmadı."
            elif "WARNING" in stats.upper() and "Excursions" in d.name:
                results[d.name] = "Uygulanamadı · yetersiz çevrim"
            elif not all(0<=float(v)<=1 for v in p):
                results[d.name] = "Uygulanamadı · geçersiz p-değeri"
            else:
                results[d.name] = " · ".join(v+(" ×" if float(v)<.01 else " ✓") for v in p) or "Uygulanamadı · p-değeri üretilmedi"
        return ent,results
    except subprocess.TimeoutExpired:
        return ent,{"STS":"30 saniyelik süre aşıldı"}
    except FileNotFoundError:
        return ent,{"STS":"Araç veya çıktı dosyası bulunamadı"}
    except (OSError,subprocess.SubprocessError,ValueError):
        return ent,{"STS":"Kurulum, süre veya çıktı hatası"}

def run(config):
    system=System(config)
    x=system.start
    for _ in range(system.burn):
        x=system.step(x)
    path,e,verdict=measure(system.step,x,system.h,system.steps,10 if system.ode else 1)
    cols=[system.names.index(c) for c in system.columns]
    samples=path[:600,cols[0]]
    low,high=float(min(samples)),float(max(samples))
    points=" ".join(f"{i},{130-120*(v-low)/(high-low) if high>low else 70:.3f}"
                    for i,v in enumerate(samples))
    result=dict(config=config,start=system.start.tolist(),exponent=e,verdict=verdict,
                points=points,low=low,high=high,columns=system.columns)
    if config["mode"]=="motion":
        return result
    size=(125000+len(cols)-1)//len(cols)
    series=np.empty((size,len(system.names)))
    count=min(size,len(path))
    series[:count]=path[:count]
    for i in range(count,size):
        series[i]=system.step(series[i-1])
    data=quantize(series[:,cols].ravel()[:125000]).tobytes()
    with tempfile.TemporaryDirectory(dir=TOOLS) as tmp:
        from pathlib import Path
        ent,results=statistics(data,Path(tmp))
    result.update(sha256=hashlib.sha256(data).hexdigest(),ent=ent,nist=results)
    return result

if __name__=="__main__":
    try:
        config=json.load(sys.stdin) if len(sys.argv)==1 else DEFAULT|dict(
            initial=",".join(f"{k}={v}" for k,v in zip("xyz",sys.argv[1:])))
        with np.errstate(over="raise",invalid="raise",divide="raise"):
            report=run(config)
    except Invalid as err:
        report=dict(field=err.field,error=str(err))
    except (ArithmeticError,ValueError):
        report=dict(field="equations",error="Hesaplanamadı. Sayısal değerleri kontrol edin.")
    print(json.dumps(report,allow_nan=False))
