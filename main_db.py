"""Plaintext source database (main.db). The web application never opens it; it reads only archive.db."""
import csv
import hashlib
import json
import os
import sqlite3
from contextlib import closing
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT/".env")
HOME = ROOT/Path(os.getenv("ARCHIVE_HOME","local"))
DATASET = os.getenv("DATASET","olist")
FIELDS = dict(users=["id","person"],
              orders=["id","user","status","date"],
              payments=["order","sequence","method","installments","amount"])
KEYS = dict(users=["id"],orders=["id"],payments=["order","sequence"])
# Links between the tables: child -> (field, parent).
LINKS = dict(orders=("user","users"),payments=("order","orders"))

COMPARE = """-- TablePlus'ta main.db bağlantısında açın. Önce ATTACH satırını, sonra SELECT sorgusunu çalıştırın.
ATTACH DATABASE '{archive}' AS encrypted;

SELECT o.{order_id} AS order_id,
       u.name AS account,
       (SELECT group_concat(line,' | ') FROM
         (SELECT {sequence}||') '||{method}||', '||{installments}||' taksit, '||{amount} AS line
          FROM main.payments WHERE {payment_order}=o.{order_id} ORDER BY CAST({sequence} AS INTEGER))) AS plain_payment,
       lower(hex(p.blob)) AS encrypted_payment,
       length(p.blob) AS encrypted_bytes
FROM encrypted.payments p
JOIN encrypted.orders e ON e.id=p.id
JOIN encrypted.users u ON u.name=e.owner
JOIN main.orders o ON o.{order_id}=p.id
ORDER BY length(u.name), u.name, e.date DESC;
"""

def quote(name):
    return '"'+name.replace('"','""')+'"'

def constant(column):
    return column.startswith("=")

def sql(column):
    """A mapping value is a column name, or a fixed value when it starts with =."""
    return "'"+column[1:].replace("'","''")+"'" if constant(column) else quote(column)

def fields(config, table):
    return ",".join(sql(config[table][k]) for k in FIELDS[table])

def load_config(dataset):
    config = json.loads((ROOT/"datasets"/f"{dataset}.json").read_text(encoding="utf-8"))
    for table,names in FIELDS.items():
        missing = {"file",*names}-set(config.get(table,{}))
        if missing:
            raise ValueError(f"{dataset}.json {table} eksik: {', '.join(sorted(missing))}")
        if constant(config[table][KEYS[table][0]]) or table in LINKS and constant(config[table][LINKS[table][0]]):
            raise ValueError(f"{dataset}.json {table} kimliği sabit olamaz")
    return config

def load(db, table, config, raw):
    spec = config[table]
    file = spec["file"]
    shared = sum(config[t]["file"]==file for t in FIELDS)>1
    wanted = list(dict.fromkeys(spec[k] for k in FIELDS[table] if not constant(spec[k])))
    with (raw/file).open(encoding="utf-8-sig",newline="") as f:
        reader = csv.reader(f)
        header = next(reader)
        absent = set(wanted)-set(header)
        if absent:
            raise ValueError(f"{file} sütun eksik: {', '.join(sorted(absent))}")
        # A file of its own is copied whole. A shared file is split into its three tables.
        columns = wanted if shared else header
        keys = [quote(spec[k]) for k in KEYS[table] if not constant(spec[k])]
        parts = [quote(c)+" TEXT" for c in columns]+[f"PRIMARY KEY ({','.join(keys)})"]
        if table in LINKS:
            field,parent = LINKS[table]
            parts.append(f"FOREIGN KEY ({quote(spec[field])}) REFERENCES {parent}({quote(config[parent]['id'])})")
        db.execute(f"CREATE TABLE {table} ({', '.join(parts)})")
        rows = reader
        if shared:
            places = [header.index(c) for c in columns]
            rows = ([row[i] for i in places] for row in reader)
            if table!="payments":
                # The shared file repeats a customer or order on every line it has.
                rows = dict.fromkeys(map(tuple,rows))
        try:
            db.executemany(f"INSERT INTO {table} VALUES ({','.join('?'*len(columns))})",rows)
        except sqlite3.IntegrityError:
            raise ValueError(f"{file} duplicate key") from None

def ensure(home=HOME, raw=ROOT/"raw", dataset=DATASET):
    """Create main.db, or rebuild it when the CSV files or the column mapping changed."""
    home.mkdir(parents=True,exist_ok=True)
    config = load_config(dataset)
    path = home/"main.db"
    stamps = [(f,(raw/f).stat().st_size,(raw/f).stat().st_mtime_ns)
              for f in sorted({config[t]["file"] for t in FIELDS})]
    # Kept in user_version so that the database holds only its three tables.
    digest = hashlib.sha256(json.dumps([config,stamps]).encode()).digest()
    version = int.from_bytes(digest[:4],"big")>>1 or 1
    current = 0
    if path.exists():
        with closing(sqlite3.connect(path)) as db:
            current = db.execute("PRAGMA user_version").fetchone()[0]
    if current!=version:
        temp = path.with_name(path.name+".tmp")
        temp.unlink(missing_ok=True)
        try:
            with closing(sqlite3.connect(temp)) as db, db:
                for table in FIELDS:
                    load(db,table,config,raw)
                db.execute(f"PRAGMA user_version={version}")
            temp.replace(path)
        finally:
            temp.unlink(missing_ok=True)
    archive = str((home/"archive.db").resolve()).replace("'","''")
    p = config["payments"]
    (home/"compare.sql").write_text(COMPARE.format(archive=archive,order_id=quote(config["orders"]["id"]),
        payment_order=sql(p["order"]),**{k:sql(p[k]) for k in FIELDS["payments"][1:]}),encoding="utf-8")
    return path,config

if __name__=="__main__":
    path,_ = ensure()
    print(f"Ana veritabanı hazır: {path}")
    print(f"Karşılaştırma sorgusu: {path.with_name('compare.sql')}")
