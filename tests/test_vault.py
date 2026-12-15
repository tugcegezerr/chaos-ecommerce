import os
import pytest
from sqlalchemy.orm import Session
from vault import initial, encrypt_binary, decrypt_binary, seal, reveal, InvalidTag, pack
from archive import seed, database, User, Order, read_payment

def test_one(tmp_path):
    lines = [{"method":"örnek","brl":"14.30","count":1}]
    seed(tmp_path,{"sample":[dict(id="a",status="ok",date="2020",lines=lines)]})
    with Session(database(tmp_path)) as db:
        assert read_payment(db,(tmp_path/"master.key").read_bytes(),db.get(User,"demo1"),db.get(Order,"a"))==pack(lines)

def test_layers():
    a,b = os.urandom(32),os.urandom(32)
    data = b"sample payment"
    cipher,n = encrypt_binary(data,initial(a))
    assert decrypt_binary(cipher,initial(b),n)!=data
    assert decrypt_binary(cipher[:-1]+bytes([cipher[-1]^1]),initial(a),n)!=data
    blob = seal(a,data,b"id")
    for key,c,ctx in [(b,blob,b"id"),(a,blob[:-1]+bytes([blob[-1]^1]),b"id"),(a,blob,b"other")]:
        with pytest.raises(InvalidTag):
            reveal(key,c,ctx)
