import json
from decimal import Decimal
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from sqlalchemy import select
from archive import seed, database, Order, Payment, User, userkey, read_payment
from audit import prepare
from vault import pack, ROOT
from experiment import exponent, STS
from webapp import create

def login(client,home,name):
    return client.post("/",data=dict(name=name,password=json.loads((home/"demo.json").read_text())[name]))

def exercise(home,groups):
    seed(home,groups)
    seed(home,groups)
    master=(home/"master.key").read_bytes()
    with Session(database(home)) as db:
        assert len(db.scalars(select(Order)).all())==sum(map(len,groups.values()))
        keys={userkey(master,db.get(User,f"demo{i}")) for i in range(1,len(groups)+1)}
        assert len(keys)==len(groups)
        assert db.get(User,"yonetici").wrapped is None
        for i,g in enumerate(groups.values(),1):
            name=f"demo{i}"
            with TestClient(create(home)) as client:
                assert client.get("/siparisler",follow_redirects=False).status_code==303
                assert "hatalı" in client.post("/",data=dict(name=name,password="bad")).text
                listing=login(client,home,name).text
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
                        assert response.text.count("<tr>")==len(o["lines"])+1
                        total=sum(Decimal(l["brl"]) for l in o["lines"])
                        assert f"{total:.2f} BRL".replace(".",",") in response.text
                        assert all(l["brl"].replace(".",",") in response.text for l in o["lines"])
                        assert read_payment(db,master,db.get(User,name),db.get(Order,oid))==pack(o["lines"])
                        assert pack(o["lines"]) not in db.get(Payment,oid).blob
                assert client.get("/analiz").status_code==client.post("/analiz").status_code==403
                client.post("/cikis")
                assert client.get("/siparisler/"+oid,follow_redirects=False).status_code==303
    with TestClient(create(home)) as client:
        assert "Kaotik Sistem Analizi" in login(client,home,"yonetici").text
        for path in ["/siparisler","/siparisler/"+oid]:
            assert client.get(path).status_code==403
        assert "arasında" in client.post("/analiz",data=dict(x="nan",y="1",z="2")).text

def test_fixture(tmp_path):
    groups={k:[dict(id=k,date="2025",status="delivered",lines=[
        dict(seq=j,brl="921.17",method="fictional_method",count=1) for j in (1,2)])] for k in "ab"}
    exercise(tmp_path,groups)
    raw=(tmp_path/"archive.db").read_bytes()
    assert b"fictional_method" not in raw and b"921.17" not in raw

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

@pytest.mark.skipif(not (STS/"assess.exe").exists() or not (ROOT/"local/ent/ent.exe").exists(),reason="Araç eksik")
def test_tools(tmp_path):
    seed(tmp_path,{})
    with TestClient(create(tmp_path)) as client:
        login(client,tmp_path,"yonetici")
        html=client.post("/analiz",data=dict(x=".1",y=".1",z=".1")).text
        assert "Entropy =" in html and "Frequency" in html and "Yörünge" in html
        result=json.loads((tmp_path/"experiments.jsonl").read_text())
        assert len(result["nist"])==15 and result["exponent"]>0
