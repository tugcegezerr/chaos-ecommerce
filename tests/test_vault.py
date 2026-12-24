import json
import os
import shutil
import subprocess
import pytest
from sqlalchemy.orm import Session
from vault import ROOT, credentials, initial, encrypt_binary, decrypt_binary, seal, reveal, InvalidTag, pack
from archive import seed, database, User, Order, read_payment

def test_one(tmp_path):
    lines = [{"method":"örnek","brl":"14.30","count":1}]
    seed(tmp_path,{"sample":[dict(id="a",status="ok",date="2020",lines=lines)]})
    with Session(database(tmp_path)) as db:
        u = db.get(User,"demo1")
        key,_ = credentials(json.loads((tmp_path/"demo.json").read_text())["demo1"],u.salt)
        assert read_payment(db,key,u,db.get(Order,"a"))==pack(lines)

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

NODE = """
require(process.argv[1]);
const {password,salt,cases} = JSON.parse(require("fs").readFileSync(0,"utf8"));
(async () => {
  const c = await vault.credentials(password,vault.unhex(salt));
  const out = [];
  for (const [key,blob,context] of cases)
    out.push(await vault.reveal(vault.unhex(key),vault.unhex(blob),context).then(vault.hex,() => null));
  console.log(JSON.stringify({key:vault.hex(c.key),proof:c.proof,out}));
})();
"""

@pytest.mark.skipif(not shutil.which("node"),reason="Node.js yok")
def test_browser_matches_python():
    """static/vault.js opens what vault.py seals, byte for byte, and rejects everything else."""
    cases,expected = [],[]
    for size in [0,1,2,255,256,257]+list(range(40,1240,4)):
        key,plain = os.urandom(32),os.urandom(size)
        cases.append((key.hex(),seal(key,plain,b"v1/a/b").hex(),"v1/a/b"))
        expected.append(plain.hex())
    key,blob,_ = cases[-1]
    cases += [(os.urandom(32).hex(),blob,"v1/a/b"),(key,blob[:-2]+f"{int(blob[-2:],16)^1:02x}","v1/a/b"),(key,blob,"v1/a/c")]
    salt = os.urandom(16)
    out = json.loads(subprocess.run(["node","-e",NODE,str(ROOT/"static/vault.js")],check=True,capture_output=True,
        input=json.dumps(dict(password="Örnek-parola",salt=salt.hex(),cases=cases)).encode()).stdout)
    assert out["out"]==expected+[None]*3
    data,proof = credentials("Örnek-parola",salt)
    assert (out["key"],out["proof"])==(data.hex(),proof) and proof!=data.hex()
