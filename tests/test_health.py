from fastapi.testclient import TestClient
from webapp import create
from archive import seed

def test_health(tmp_path):
    seed(tmp_path,{})
    app = create(tmp_path)
    assert TestClient(app).get("/health").json() == {"ok": True}
