import sys
import os
import json
import hmac
import hashlib
from pathlib import Path
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.exceptions import InvalidTag

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/"local/reference"))
import numpy as np
from chaos import Key, encrypt_binary, decrypt_binary, keys as source

ITERATIONS = 600_000  # must equal ITERATIONS in static/vault.js

def trajectory(initial, n_steps, h, transient, a, b, c, d):
    """The source's RK4 solver in plain floats, with x*x instead of x**2.

    The last bit of x**2 depends on the platform's pow, and chaos amplifies that bit.
    With only + - * / the browser (static/vault.js) and every system get identical values."""
    def f(x,y,z):
        return y-z-a*x, b*x-c*y-x*z, x*x-d*z
    s = [float(v) for v in initial]
    path = []
    for i in range(transient+n_steps):
        k1 = f(*s)
        k2 = f(*[v+0.5*h*k for v,k in zip(s,k1)])
        k3 = f(*[v+0.5*h*k for v,k in zip(s,k2)])
        k4 = f(*[v+h*k for v,k in zip(s,k3)])
        s = [v+(h/6.0)*(p+2.0*q+2.0*r+t) for v,p,q,r,t in zip(s,k1,k2,k3,k4)]
        if i>=transient:
            path.append(s)
    return np.array(path).reshape(-1,3)

source.trajectory = trajectory

def derive(key, label):
    return hmac.digest(key, label, "sha256")

def credentials(password, salt):
    """Data key and login proof. In the web flow only the browser runs this, never the server."""
    root = hashlib.pbkdf2_hmac("sha256",password.encode(),salt,ITERATIONS)
    return derive(root,b"data-v2"), derive(root,b"login-v2").hex()

def initial(key):
    digest = derive(key,b"trajectory-v1")
    return Key(*(0.1 + 0.1*(int.from_bytes(digest[i:i+8],"big") >> 11)/2**53
                 for i in (0,8,16)))

def wrap(key, data, context):
    nonce = os.urandom(12)
    return nonce + AESGCM(key).encrypt(nonce,data,context)

def unwrap(key, data, context):
    return AESGCM(key).decrypt(data[:12],data[12:],context)

def pack(lines):
    return json.dumps(lines,ensure_ascii=False,separators=(",",":")).encode()

def seal(key, plain, context):
    data, nonce = encrypt_binary(plain,initial(key))
    # Detect numeric drift even after successful outer authentication.
    check = derive(derive(key,b"check"),plain)
    return wrap(derive(key,b"outer"),nonce+check+data,context)

def reveal(key, blob, context):
    data = unwrap(derive(key,b"outer"),blob,context)
    plain = decrypt_binary(data[48:],initial(key),data[:16])
    if not hmac.compare_digest(data[16:48],derive(derive(key,b"check"),plain)):
        raise InvalidTag
    return plain
