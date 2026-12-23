import json
import sqlite3
from contextlib import closing
import pytest
import main_db
from archive import seed
from audit import prepare

CONFIG = dict(
    users=dict(file="satis.csv",id="uye",person="uye"),
    orders=dict(file="satis.csv",id="fis",user="uye",status="=delivered",date="zaman"),
    payments=dict(file="satis.csv",order="fis",sequence="=1",method="tur",installments="=1",amount="ucret"))

@pytest.fixture
def shop(tmp_path,monkeypatch):
    """A single-file dataset with other column names than Olist."""
    (tmp_path/"datasets").mkdir()
    (tmp_path/"datasets/dukkan.json").write_text(json.dumps(CONFIG),encoding="utf-8")
    monkeypatch.setattr(main_db,"ROOT",tmp_path)
    raw = tmp_path/"raw"
    raw.mkdir()
    (raw/"satis.csv").write_text("fis,uye,zaman,tur,ucret,sehir\n"
        "f1,u1,2025-01-01 10:00:00,fictional_method,921.17,X\n"
        "f2,u1,2025-01-02 10:00:00,fictional_method,921.17,X\n"
        "f3,u2,2025-01-03 10:00:00,fictional_method,5.00,Y\n",encoding="utf-8")
    return dict(home=tmp_path/"home",raw=raw,dataset="dukkan")

def compare(home):
    with closing(sqlite3.connect(home/"main.db")) as db:
        attach,query = (home/"compare.sql").read_text(encoding="utf-8").split(";\n",1)
        db.execute(attach)
        return db.execute(query).fetchall()

def test_two_databases(shop):
    home = shop["home"]
    groups = prepare(**shop)
    assert {k:[o["id"] for o in v] for k,v in groups.items()}=={"u1":["f2","f1"]}
    seed(home,groups)
    rows = compare(home)
    assert [r[:3] for r in rows]==[(o,"demo1","1) fictional_method, 1 taksit, 921.17") for o in ("f2","f1")]
    with closing(sqlite3.connect(home/"main.db")) as db:
        assert [r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type IN ('table','view')")]==["users","orders","payments"]
    # The same payment gives different ciphertexts, and plaintext stays out of the encrypted file.
    assert rows[0][3]!=rows[1][3]
    assert b"fictional_method" in (home/"main.db").read_bytes()
    encrypted = (home/"archive.db").read_bytes()
    assert b"fictional_method" not in encrypted and b"921.17" not in encrypted

def test_rebuild_only_on_change(shop):
    path,_ = main_db.ensure(**shop)
    first = path.stat().st_mtime_ns
    main_db.ensure(**shop)
    assert path.stat().st_mtime_ns==first
    with (shop["raw"]/"satis.csv").open("a",encoding="utf-8") as f:
        f.write("f4,u2,2025-01-04 10:00:00,fictional_method,7.00,Y\n")
    assert len(prepare(**shop))==2

def test_missing_column(shop):
    (shop["raw"]/"satis.csv").write_text("fis,uye\n1,2\n",encoding="utf-8")
    with pytest.raises(ValueError,match="sütun eksik"):
        main_db.ensure(**shop)
    assert not list(shop["home"].glob("main.db*"))
