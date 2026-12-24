import base64
import json
import sys
import subprocess
import threading
from datetime import datetime, timezone
from fastapi import FastAPI, Request, HTTPException, Form
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import select
from argon2.exceptions import VerifyMismatchError
from archive import HOME, database, ph, User, Order, Payment, context
from vault import ROOT, derive

templates = Jinja2Templates(directory=ROOT/"templates")
from systems import DEFAULT
from starlette.concurrency import run_in_threadpool
busy = threading.BoundedSemaphore(2)
record_lock = threading.Lock()

def create(home=HOME):
    master = (home/"master.key").read_bytes()
    engine = database(home)
    app = FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
    app.add_middleware(SessionMiddleware,secret_key=derive(master,b"session").hex(),
                       max_age=1800,same_site="strict")
    app.mount("/static",StaticFiles(directory=ROOT/"static"))

    @app.middleware("http")
    async def privacy(request,call_next):
        if request.method=="POST" and request.headers.get("origin",str(request.base_url).rstrip("/"))!=str(request.base_url).rstrip("/"):
            from fastapi.responses import Response
            return Response(status_code=403)
        response = await call_next(request)
        response.headers["Cache-Control"]="no-store"
        response.headers["Content-Security-Policy"]="default-src 'self'; frame-ancestors 'none'; form-action 'self'"
        return response

    def page(request,title,**values):
        return templates.TemplateResponse(request=request,name="page.html",
            context=dict(title=title,name=request.session.get("name"),**values))

    def require(request,db,role):
        name=request.session.get("name")
        u=db.get(User,name) if name else None
        if not u:
            raise HTTPException(303,headers={"Location":"/"})
        if u.role!=role:
            raise HTTPException(403,"Yetkiniz yok")
        return u

    @app.get("/health")
    def health():
        return {"ok":True}

    @app.get("/")
    def login(request:Request):
        return page(request,"Giriş")

    @app.post("/tuz")
    def salt(name:str=Form("")):
        with Session(engine) as db:
            u=db.get(User,name)
            # Unknown names get a stable made-up salt, so the answer does not reveal which accounts exist.
            return {"salt":(u.salt if u else derive(derive(master,b"unknown-salt"),name.encode())[:16]).hex()}

    @app.post("/")
    def enter(request:Request,name:str=Form(""),proof:str=Form("")):
        # The browser sends a proof derived from the password, never the password or the data key.
        request.session.clear()
        with Session(engine) as db:
            u=db.get(User,name)
            try:
                if u and ph.verify(u.password,proof):
                    request.session["name"]=u.name
                    return RedirectResponse("/analiz" if u.role=="admin" else "/siparisler",303)
            except VerifyMismatchError:
                pass
        return page(request,"Giriş",error="Hesap adı veya parola hatalı.")

    @app.post("/cikis")
    def logout(request:Request):
        request.session.clear()
        return RedirectResponse("/",303)

    @app.get("/siparisler")
    def orders(request:Request):
        with Session(engine) as db:
            u=require(request,db,"customer")
            return page(request,"Siparişlerim",orders=db.scalars(select(Order).where(
                Order.owner==u.name).order_by(Order.date.desc())).all())

    @app.get("/siparisler/{oid}")
    def detail(request:Request,oid:str):
        with Session(engine) as db:
            u=require(request,db,"customer")
            order=db.scalar(select(Order).filter_by(id=oid,owner=u.name))
            if not order:
                raise HTTPException(404,"Sipariş bulunamadı")
            # Ciphertext only: the server has no key that opens it.
            return page(request,"Sipariş detayı",order=order,context=context(u,oid).decode(),
                        blob=base64.b64encode(db.get(Payment,oid).blob).decode())

    def panel_page(request,values,**extra):
        return page(request,"Kaotik Sistem Analizi",panel=True,values=values,**extra)

    @app.get("/analiz")
    def panel(request:Request):
        with Session(engine) as db:
            require(request,db,"admin")
        return panel_page(request,DEFAULT)

    @app.post("/analiz")
    async def analyze(request:Request):
        with Session(engine) as db:
            require(request,db,"admin")
        if int(request.headers.get("content-length","0"))>16384:
            return panel_page(request,DEFAULT,error="Form çok uzun.")
        async with request.form(max_files=0,max_fields=15) as form:
            if set(form)==set("xyz"):
                values=DEFAULT|dict(initial=",".join(f"{k}={form[k]}" for k in "xyz"))
            else:
                values={k:form.get(k,"") for k in DEFAULT}
        if not busy.acquire(False):
            return panel_page(request,values,error="İki deney çalışıyor. Lütfen tekrar deneyin.")
        try:
            output=await run_in_threadpool(subprocess.check_output,
                [sys.executable,str(ROOT/"experiment.py")],input=json.dumps(values).encode(),
                timeout=55,stderr=subprocess.DEVNULL)
            result=json.loads(output)
        except (ValueError,subprocess.SubprocessError,OSError):
            result=dict(error="Hesaplanamadı. İşlem hatası veya 55 saniye sınırı.")
        finally:
            busy.release()
        if "error" in result:
            return panel_page(request,values,error=result["error"],field=result.get("field"))
        result["time"]=datetime.now(timezone.utc).isoformat()
        with record_lock,(home/"experiments.jsonl").open("a",encoding="utf8") as f:
            print(json.dumps(result),file=f)
        return panel_page(request,values,r=result)

    return app
