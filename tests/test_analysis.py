import hashlib
import json
import re
import numpy as np
import pytest
from fastapi.testclient import TestClient
from archive import seed
from experiment import run, statistics, ENT, ASSESS
from systems import DEFAULT, System, Invalid
from vault import credentials
from webapp import create

MAP=DEFAULT|dict(kind="map",variables="x",initial="x=0.2",params="r=4",
                 equations="x=r*x*(1-x)",source="x",mode="motion")

def admin(client,home):
    password=json.loads((home/"demo.json").read_text())["yonetici"]
    salt=bytes.fromhex(client.post("/tuz",data=dict(name="yonetici")).json()["salt"])
    response=client.post("/",data=dict(name="yonetici",proof=credentials(password,salt)[1]))
    assert 'name="equations"' in response.text

def test_logistic():
    chaos=run(MAP)
    periodic=run(MAP|dict(params="r=3.2"))
    assert chaos["exponent"]==pytest.approx(np.log(2),abs=.005)
    assert chaos["verdict"]=="Kaotik davranış gözlendi"
    assert periodic["verdict"]=="Kaotik davranış gözlenmedi"
    assert periodic["exponent"]==pytest.approx(-.91629,abs=.001)
    assert len(set(v.split(",")[1] for v in periodic["points"].split()))==2
    assert run(MAP|dict(equations="x=x"))["verdict"]=="Sonuç belirsiz"

@pytest.mark.parametrize("bad",["x=unknown*x","x=x.__class__","x=x[0]","x=sin(","x=2**999",
                                "x=__import__('os')","x=x//2","x="+"x+"*90+"x"])
def test_reject(bad):
    with pytest.raises(Invalid):
        System(MAP|dict(equations=bad))

def test_forms(tmp_path):
    seed(tmp_path,{})
    with TestClient(create(tmp_path)) as client:
        admin(client,tmp_path)
        for change,text in [(dict(params=""),"eksik parametre"),(dict(initial="x=nan"),"arasında"),
                            (dict(steps="9999999"),"arasında"),(dict(equations="x=exp(999)"),"Taşma")]:
            page=client.post("/analiz",data=MAP|change).text
            assert 'aria-invalid="true"' in page and text in page
        html=client.post("/analiz",data=MAP|dict(variables="u",equations="u=cos(u)",
                         params="",initial="u=1",source="u")).text
        assert "Kaotik davranış gözlenmedi" in html and "NIST STS 2.1.2" not in html

@pytest.mark.skipif(not ASSESS.exists() or not ENT.exists(),reason="Araç yok")
def test_raw_sts(tmp_path):
    seed(tmp_path,{})
    with TestClient(create(tmp_path)) as client:
        admin(client,tmp_path)
        html=client.post("/analiz",data=MAP|dict(mode="tools")).text
    result=json.loads((tmp_path/"experiments.jsonl").read_text())
    # Independent scalar recurrence and byte conversion, followed by a second STS run.
    x=.2
    stream=bytearray()
    for i in range(127000):
        x=4*x*(1-x)
        if i>=2000:
            stream.append(int(abs(x)*1e12)%256)
    assert hashlib.sha256(stream).hexdigest()==result["sha256"]
    raw=tmp_path/"raw-test"
    raw.mkdir()
    ent,_=statistics(stream,raw)
    assert ent==result["ent"] and "Entropy =" in ent
    assert len(result["nist"])==15
    total=0
    for name,summary in result["nist"].items():
        directory=raw/"experiments/AlgorithmTesting"/name
        section=html.split("<summary>"+name+" · ")[1].split("</details>")[0]
        stats=(directory/"stats.txt").read_text()
        if "TEST NOT APPLICABLE" in stats:
            assert "Uygulanamadı" in section
            continue
        values=(directory/"results.txt").read_text().split()
        assert values==re.findall(r"p = ([0-9.]+)",section)
        assert ("Eşik altında" in section)==any(float(p)<.01 for p in values)
        total+=len(values)
    print(result["sha256"],total,result["nist"]["Frequency"],result["nist"]["Runs"],
          [k for k,v in result["nist"].items() if "×" in v or "Uygulanamadı" in v])
