import sys
import os
import json
import hmac
from pathlib import Path
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.exceptions import InvalidTag

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/"local/reference"))
from chaos import Key, encrypt_binary, decrypt_binary

def derive(key, label):
    return hmac.digest(key, label, "sha256")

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
