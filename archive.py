import os
import secrets
import json
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine, ForeignKey, select, event, inspect
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, Session
from argon2 import PasswordHasher
from vault import ROOT, credentials, seal, reveal, pack

load_dotenv(ROOT/".env")
HOME = ROOT/Path(os.getenv("ARCHIVE_HOME","local"))
ph = PasswordHasher()

class Base(DeclarativeBase):
    pass

class User(Base):
    __tablename__ = "users"
    name: Mapped[str] = mapped_column(primary_key=True)
    uid: Mapped[str | None] = mapped_column(unique=True)
    # Argon2 hash of the login proof. Neither the password nor any key is stored.
    password: Mapped[str]
    salt: Mapped[bytes]
    role: Mapped[str]

class Order(Base):
    __tablename__ = "orders"
    id: Mapped[str] = mapped_column(primary_key=True)
    owner: Mapped[str] = mapped_column(ForeignKey("users.name"),index=True)
    date: Mapped[str]
    status: Mapped[str]

class Payment(Base):
    __tablename__ = "payments"
    id: Mapped[str] = mapped_column(ForeignKey("orders.id"),primary_key=True)
    blob: Mapped[bytes]

def database(home):
    engine = create_engine("sqlite:///"+str(home/"archive.db"),hide_parameters=True)
    @event.listens_for(engine,"connect")
    def enforce(conn, _):
        conn.execute("PRAGMA foreign_keys=ON")
    return engine

def context(u,oid):
    return f"v1/{u.uid}/{oid}".encode()

def read_payment(db,key,u,order):
    """Import check only. The web server has no key, so customers decrypt in static/vault.js."""
    return reveal(key,db.get(Payment,order.id).blob,context(u,order.id))

def seed(home,groups):
    home.mkdir(exist_ok=True,parents=True)
    keyfile = home/"master.key"
    if not keyfile.exists():
        if (home/"archive.db").exists():
            raise RuntimeError("Oturum anahtarı (master.key) yedekten geri yüklenmeli")
        with keyfile.open("xb") as f:
            f.write(os.urandom(32))
    creds = home/"demo.json"
    if not creds.exists():
        if (home/"archive.db").exists():
            raise RuntimeError("Demo giriş dosyası eksik")
    accounts = [("yonetici",None)]+[(f"demo{i}",v) for i,v in enumerate(groups,1)]
    passwords = json.loads(creds.read_text()) if creds.exists() else {}
    engine = database(home)
    if inspect(engine).has_table("users") and "salt" not in {c["name"] for c in inspect(engine).get_columns("users")}:
        engine.dispose()
        raise RuntimeError("archive.db eski sürümden kalma. Yedekleyip başka klasöre taşıyın, sonra archive.py'yi yeniden "
                           "çalıştırın. demo.json yerinde kalırsa parolalar değişmez.")
    Base.metadata.create_all(engine)
    with Session(engine) as db, db.begin():
        for name,uid in accounts:
            u = db.get(User,name)
            if name not in passwords:
                if u:
                    raise RuntimeError("Mevcut hesap için demo parolası eksik.")
                passwords[name] = secrets.token_urlsafe(15)
            salt = u.salt if u else os.urandom(16)
            key,proof = credentials(passwords[name],salt)
            if not u:
                u = User(name=name,uid=uid,password=ph.hash(proof),salt=salt,
                         role="customer" if uid else "admin")
                db.add(u)
                db.flush()
            if uid!=u.uid:
                raise ValueError("Demo eşleşmesi değişti. Yeni ARCHIVE_HOME kullanın.")
            if not uid:
                continue
            for row in groups[uid]:
                oid = row["id"]
                order = db.get(Order,oid)
                if not order:
                    order = Order(id=oid,owner=name,date=row["date"],status=row["status"])
                    db.add(order)
                    db.flush()
                    db.add(Payment(id=oid,blob=seal(key,pack(row["lines"]),context(u,oid))))
                    db.flush()
                db.expire_all()
                if (order.date,order.status)!=(row["date"],row["status"]) or read_payment(db,key,u,order)!=pack(row["lines"]):
                    raise ValueError("Kayıt uyuşmazlığı")
        temp = creds.with_suffix(".json.tmp")
        temp.write_text(json.dumps(passwords,indent=2))
        temp.replace(creds)
    engine.dispose()

if __name__=="__main__":
    from audit import prepare
    seed(HOME,prepare())
    print("Demo doğrulandı.")
