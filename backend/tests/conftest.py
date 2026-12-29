import os, pathlib, sys, tempfile

os.environ["SPANDA_STORAGE"] = tempfile.mkdtemp()
os.environ["SPANDA_GEOCODER"] = "offline"
os.environ["SPANDA_RATE_LIMITS"] = "false"
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import pytest
from fastapi.testclient import TestClient
from app import registry
from app.main import app

registry.sync()
H = {"x-spanda": "1"}
DEMO = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public" / "demo"


@pytest.fixture
def client():
    with TestClient(app, headers=H) as c:
        c.post("/api/session")
        yield c


@pytest.fixture
def other():
    with TestClient(app, headers=H) as c:
        c.post("/api/session")
        yield c


@pytest.fixture
def staff():
    from app import security
    from app.models import SessionLocal, User
    import secrets
    mail = f"{secrets.token_hex(4)}@example.com"
    with SessionLocal.begin() as db:
        db.add(User(role="staff", email_hash=security.lookup_hash(mail), email_enc=security.encrypt(mail), password_hash=security.hash_password("correct horse 1")))
    with TestClient(app, headers=H) as c:
        assert c.post("/api/auth/login", json={"email": mail, "password": "correct horse 1"}).status_code == 200
        yield c


@pytest.fixture
def make():
    """Take a text report as far as a prepared complaint."""
    def go(c, text="कूड़ा पड़ा है", lat=26.8467, lon=80.9462, demo=False, answers=None, prepare=True):
        i = c.post("/api/issues", data={"text": text, "demo": str(demo).lower()}).json()
        r = c.put(f"/api/issues/{i['id']}/location", json={"lat": lat, "lon": lon, "source": "map"})
        assert r.status_code == 200, r.text
        if answers:
            assert c.patch(f"/api/issues/{i['id']}", json={"answers": answers}).status_code == 200
        if prepare:
            r = c.post(f"/api/issues/{i['id']}/prepare")
            assert r.status_code == 200, r.text
        return r.json()
    return go
