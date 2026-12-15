"""Bounded expression interpreter for the analysis process only."""
import ast
import math
import operator
import re
import numpy as np
from vault import ROOT
from chaos.system import rk4_step

DEFAULT = dict(kind="ode", variables="x,y,z", equations="x = y-z-a*x\ny = b*x-c*y-x*z\nz = x**2-d*z",
               params="a=0.6,b=8,c=0.5,d=0.5", initial="x=0.1,y=0.1,z=0.1",
               h="0.01", burn="2000", steps="10000", source="all", mode="tools")
FUN = {k:getattr(math,k) for k in ("sin","cos","tanh","exp","log","sqrt")}
FUN["abs"] = abs
OPS = {ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv,
       ast.Pow:math.pow}

class Invalid(ValueError):
    def __init__(self, field, message):
        self.field = field
        super().__init__(message)

def valid_name(s):
    return re.fullmatch("[A-Za-z][A-Za-z0-9_]{0,15}",s) and s not in FUN and s!="all"

def expression(text,names):
    if len(text)>160 or not re.fullmatch(r"[A-Za-z0-9_ +*/().-]+",text):
        raise ValueError("En fazla 160 karakter ve yalnızca izinli işlemler.")
    try:
        tree=ast.parse(text,mode="eval")
    except (SyntaxError,RecursionError):
        raise ValueError("İfade hatalı. Çarpma için *, üs için ** kullanın.")
    if sum(1 for _ in ast.walk(tree))>64:
        raise ValueError("İfade çok karmaşık.")
    def visit(n):
        if isinstance(n,ast.Constant) and type(n.value) in (float,int) and abs(n.value)<=1e6:
            v=float(n.value)
            return lambda env:v
        if isinstance(n,ast.Name):
            if n.id not in names:
                raise ValueError(f"Tanımsız değişken veya eksik parametre ‘{n.id}’.")
            return lambda env:env[n.id]
        if isinstance(n,ast.UnaryOp) and type(n.op) in (ast.USub,ast.UAdd):
            a=visit(n.operand)
            return (lambda env:-a(env)) if isinstance(n.op,ast.USub) else a
        if isinstance(n,ast.BinOp) and type(n.op) in OPS:
            if isinstance(n.op,ast.Pow) and not (isinstance(n.right,ast.Constant)
                    and type(n.right.value) is int and 0<=n.right.value<=8):
                raise ValueError("Üs 0 ile 8 arasında sabit tam sayı olmalı.")
            op=OPS[type(n.op)]
            a,b=visit(n.left),visit(n.right)
            return lambda env:op(a(env),b(env))
        if (isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id in FUN
                and len(n.args)==1 and not n.keywords):
            fn=FUN[n.func.id]
            arg=visit(n.args[0])
            return lambda env:fn(arg(env))
        raise ValueError("İzin verilmeyen ifade veya işlev.")
    return visit(tree.body)

def number(field,text,lo,hi,integer=False):
    try:
        v=(int if integer else float)(text)
        if lo<=v<=hi:
            return v
    except (ValueError,OverflowError):
        pass
    raise Invalid(field,f"Değer {lo} ile {hi} arasında olmalı.")

def assignments(field,text):
    values={}
    for row in text.split(",") if text.strip() else []:
        name,_,raw=row.partition("=")
        name=name.strip()
        if not valid_name(name) or name in values or not raw.strip():
            raise Invalid(field,"Her adı bir kez yazın ve değerini girin. Örnek x=0.1,y=0.2")
        values[name]=number(field,raw,-10000,10000)
    return values

class System:
    def __init__(self,d):
        for k,v in d.items():
            if len(v)>1024:
                raise Invalid(k,"Alan çok uzun.")
        for k,options in dict(kind=("ode","map"),mode=("tools","motion")).items():
            if d[k] not in options:
                raise Invalid(k,"Geçerli bir seçenek belirleyin.")
        self.ode=d["kind"]=="ode"
        self.h=number("h",d["h"],.0001,.1) if self.ode else 1
        self.burn=number("burn",d["burn"],0,5000,True)
        self.steps=number("steps",d["steps"],1000,20000,True)
        names=[s.strip() for s in d["variables"].split(",")]
        if not 1<=len(names)<=5 or len(set(names))!=len(names) or not all(map(valid_name,names)):
            raise Invalid("variables","1–5 farklı ad girin. Latin harfiyle başlayın.")
        self.names=names
        if d["source"] not in names+["all"]:
            raise Invalid("source","Listede bulunan bir değişken ya da all girin.")
        self.columns=names if d["source"]=="all" else [d["source"]]
        params=assignments("params",d["params"])
        if len(params)>12 or set(params)&set(names):
            raise Invalid("params","En fazla 12 parametre girin. Değişken adlarını kullanmayın.")
        initial=assignments("initial",d["initial"])
        if set(initial)!=set(names):
            raise Invalid("initial","Her değişken için başlangıç değeri girin. Beklenen adlar "+", ".join(names))
        self.start=np.array([initial[k] for k in names])
        functions={}
        for i,row in enumerate(d["equations"].strip().splitlines(),1):
            name,_,rhs=row.partition("=")
            name=name.strip()
            if name not in names or name in functions:
                raise Invalid("equations",f"{i}. satırda bilinmeyen veya tekrarlı değişken.")
            try:
                functions[name]=expression(rhs.strip(),set(names)|set(params))
            except ValueError as exc:
                raise Invalid("equations",f"{i}. satır ({name}) · {exc}")
        if set(functions)!=set(names):
            raise Invalid("equations","Eksik denklem · "+", ".join(set(names)-set(functions)))
        def f(state):
            env=params|dict(zip(names,state.tolist()))
            out=[]
            for name in names:
                try:
                    v=functions[name](env)
                    if not math.isfinite(v) or abs(v)>1e10:
                        raise ArithmeticError
                except (ArithmeticError,ValueError):
                    raise Invalid("equations",f"{name} hesaplanamadı. Taşma, sıfıra bölme veya geçersiz değer.")
                out.append(v)
            return np.array(out)
        self.f=f
        self.step=(lambda x:rk4_step(f,x,self.h)) if self.ode else f

def measure(step,x,h,n,interval):
    # Non-axis-aligned perturbation for multidimensional systems.
    direction=np.arange(1,len(x)+1,dtype=float)
    y=x+1e-7*direction/np.linalg.norm(direction)
    logs=[]
    path=[]
    for i in range(1,n+1):
        x,y=step(x),step(y)
        path.append(x)
        if i%interval==0 or i==n:
            distance=np.linalg.norm(y-x)
            if not np.isfinite(distance) or distance<1e-14 or distance>.01:
                raise Invalid("equations","Sonuç belirsiz. Yörünge ayrımı güvenilir ölçülemedi.")
            logs.append(math.log(distance/1e-7))
            y=x+(y-x)*(1e-7/distance)
    e=sum(logs)/(n*h)
    mid=len(logs)//2
    halves=[sum(logs[:mid])/(mid*interval*h),sum(logs[mid:])/((n-mid*interval)*h)]
    path=np.array(path)
    verdict="Sonuç belirsiz"
    spans=[np.ptp(part,axis=0).max() for part in np.array_split(path,2)]
    bounded=max(spans)<4*min(spans) and np.max(abs(path))<1e5
    if min(halves)>.02 and e>.02 and bounded and np.ptp(path[-500:],axis=0).max()>1e-7:
        verdict="Kaotik davranış gözlendi"
    elif max(halves)<-.02 and e<-.02:
        verdict="Kaotik davranış gözlenmedi"
    return path,e,verdict
