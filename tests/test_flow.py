import json
import re
import sqlite3
from base64 import b64decode
from contextlib import closing
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from sqlalchemy import select
from archive import seed, database, Order, Payment, User
from audit import prepare
from vault import pack, credentials, reveal, ROOT
from experiment import exponent, ENT, ASSESS
from webapp import create

def login(client,home,name):
    """What static/site.js does in the browser. Returns the listing and the key that stays there."""
    salt=bytes.fromhex(client.post("/tuz",data=dict(name=name)).json()["salt"])
    key,proof=credentials(json.loads((home/"demo.json").read_text())[name],salt)
    return client.post("/",data=dict(name=name,proof=proof)),key

def exercise(home,groups):
    seed(home,groups)
    seed(home,groups)
    with Session(database(home)) as db:
        assert len(db.scalars(select(Order)).all())==sum(map(len,groups.values()))
        keys=set()
        for i,g in enumerate(groups.values(),1):
            name=f"demo{i}"
            with TestClient(create(home)) as client:
                assert client.get("/siparisler",follow_redirects=False).status_code==303
                assert "hatalı" in client.post("/",data=dict(name=name,proof="bad")).text
                response,key=login(client,home,name)
                listing=response.text
                keys.add(key)
                assert listing.count('class="card"')==len(g)
                for j,other in enumerate(groups.values(),1):
                    # Check all own records and the next account's records, wrapping at the end.
                    if len(groups)>6 and j not in (i,i%len(groups)+1):
                        assert all(o["id"] not in listing for o in other)
                        continue
                    for o in other:
                        oid=o["id"]
                        response=client.get("/siparisler/"+oid)
                        if i!=j:
                            assert response.status_code==404 and f'href="/siparisler/{oid}"' not in listing
                            continue
                        assert f'href="/siparisler/{oid}"' in listing and response.status_code==200
                        assert 'type="search"' in listing and "<input" not in response.text
                        assert 'type="password"' not in listing
                        # Only ciphertext leaves the server; the customer's own key opens it.
                        blob,ctx=(re.search(f'data-{k}="([^"]+)"',response.text)[1] for k in ("blob","context"))
                        # Random base64 can spell short words by chance, so look at the page around it.
                        rest=response.text.replace(blob,"")
                        assert "brl" not in rest and all(l["method"] not in rest for l in o["lines"])
                        assert rest.count("<tr>")==1 and " BRL<" not in rest
                        assert b64decode(blob)==db.get(Payment,oid).blob
                        assert reveal(key,b64decode(blob),ctx.encode())==pack(o["lines"])
                assert client.get("/analiz").status_code==client.post("/analiz").status_code==403
                client.post("/cikis")
                assert client.get("/siparisler/"+oid,follow_redirects=False).status_code==303
        assert len(keys)==len(groups)
    with TestClient(create(home)) as client:
        assert "Kaotik Sistem Analizi" in login(client,home,"yonetici")[0].text
        for path in ["/siparisler","/siparisler/"+oid]:
            assert client.get(path).status_code==403
        assert "arasında" in client.post("/analiz",data=dict(x="nan",y="1",z="2")).text

def test_fixture(tmp_path):
    groups={k:[dict(id=k,date="2025",status="delivered",lines=[
        dict(seq=j,brl="921.17",method="fictional_method",count=1) for j in (1,2)])] for k in "ab"}
    exercise(tmp_path,groups)
    raw=(tmp_path/"archive.db").read_bytes()
    assert b"fictional_method" not in raw and b"921.17" not in raw
    # No password, key or login proof is stored next to the data.
    with closing(sqlite3.connect(tmp_path/"archive.db")) as db:
        assert [c[1] for c in db.execute("PRAGMA table_info(users)")]==["name","uid","password","salt","role"]
    for name,password in json.loads((tmp_path/"demo.json").read_text()).items():
        with TestClient(create(tmp_path)) as client:
            key=login(client,tmp_path,name)[1]
        for secret in (password.encode(),key,key.hex().encode()):
            assert secret not in raw and secret not in (tmp_path/"master.key").read_bytes()

def test_password_stays_in_browser(tmp_path):
    seed(tmp_path,{})
    with TestClient(create(tmp_path)) as client:
        field=re.search('<input[^>]*id="password"[^>]*>',client.get("/").text)[0]
        assert "name=" not in field
        password=json.loads((tmp_path/"demo.json").read_text())["yonetici"]
        assert "hatalı" in client.post("/",data=dict(name="yonetici",password=password)).text
        salts=[client.post("/tuz",data=dict(name=n)).json()["salt"] for n in ("yok","yok","baska","yonetici")]
        assert salts[0]==salts[1] and len(set(salts))==3 and {len(s) for s in salts}=={32}

def test_old_database(tmp_path):
    seed(tmp_path,{})
    with closing(sqlite3.connect(tmp_path/"archive.db")) as db, db:
        db.execute("ALTER TABLE users DROP COLUMN salt")
    with pytest.raises(RuntimeError,match="eski sürüm"):
        seed(tmp_path,{})

@pytest.mark.skipif(not (ROOT/"raw/olist_orders_dataset.csv").exists(),reason="Olist eksik")
def test_real(tmp_path):
    groups=prepare()
    assert len(groups)==100
    assert [len(g) for g in groups.values()][:6]==[2,2,3,4,5,6]
    seed(tmp_path,dict(list(groups.items())[:6]))
    old=json.loads((tmp_path/"demo.json").read_text())
    exercise(tmp_path,groups)
    assert old.items()<=json.loads((tmp_path/"demo.json").read_text()).items()

def test_exponent():
    for a in [-.1,.1]:
        assert exponent([0,0,0],lambda x:a*x,1000)==pytest.approx(a,abs=1e-6)

@pytest.mark.skipif(not ASSESS.exists() or not ENT.exists(),reason="Araç eksik")
def test_tools(tmp_path):
    seed(tmp_path,{})
    with TestClient(create(tmp_path)) as client:
        login(client,tmp_path,"yonetici")
        html=client.post("/analiz",data=dict(x=".1",y=".1",z=".1")).text
        assert "Entropy =" in html and "Frequency" in html and "Yörünge" in html
        result=json.loads((tmp_path/"experiments.jsonl").read_text())
        assert len(result["nist"])==15 and result["exponent"]>0
