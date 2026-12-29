import pytest
from sqlalchemy.exc import IntegrityError

from app import vision
from app.config import settings
from app.models import SessionLocal, Submission, now
from .conftest import DEMO


def upload(c, name="garbage", **data):
    return c.post("/api/issues", files={"photo": (f"{name}.jpg", (DEMO / f"{name}.jpg").read_bytes(), "image/jpeg")}, data=data)


@pytest.mark.skipif(not vision.available(), reason="model not downloaded")
def test_real_report_from_photo_to_reference(client):
    i = upload(client).json()
    assert i["category"] == "garbage" and i["status"] == "draft" and i["location"] is None
    u = f"/api/issues/{i['id']}"
    assert client.post(u + "/prepare").json()["detail"] == "location_needed"
    i = client.put(u + "/location", json={"lat": 26.8467, "lon": 80.9462, "source": "gps", "accuracy_m": 12}).json()
    assert i["authority"]["id"] == "lnn"
    i = client.post(u + "/prepare").json()
    assert i["submission"] == {"state": "ready", "simulated": False} and i["status"] == "awaiting_confirmation"
    assert client.post(u + "/confirm", json={"channel_id": "lnn-whatsapp", "lang": "hi"}).status_code == 422  # no consent
    i = client.post(u + "/confirm", json={"consent": True, "channel_id": "lnn-whatsapp", "lang": "hi"}).json()
    assert i["submission"]["state"] == "manual_action_required" and i["submission"]["reference"] is None
    assert i["status"] == "awaiting_confirmation" and i["action"]["url"].startswith("https://wa.me/919219902911?text=")
    i = client.post(u + "/sent", json={}).json()
    assert i["status"] == "submitted" and i["submission"]["state"] == "manual_action_required"  # sent, not registered
    i = client.post(u + "/sent", json={"reference": "LMC/2026/123"}).json()
    assert i["submission"]["state"] == "successful" and i["submission"]["reference_source"] == "citizen_entered"
    i = client.post(u + "/status", json={"status": "resolved"}).json()
    assert i["status"] == "resolved" and i["history"][-1]["source"] == "citizen"


def test_demo_is_always_labelled(client, make):
    i = make(client, demo=True)
    i = client.post(f"/api/issues/{i['id']}/confirm", json={"consent": True, "channel_id": "lnn-1533", "lang": "hi"}).json()
    s = i["submission"]
    assert s["simulated"] and s["reference"].startswith("DEMO-") and s["reference_source"] == "simulator" and i["is_demo"]


def test_database_refuses_unproven_success(client, make):
    i = make(client)
    for bad in ({"reference": None, "reference_source": None}, {"reference": "X1", "reference_source": "simulator", "simulated": False}):
        with SessionLocal() as db, pytest.raises(IntegrityError):
            db.add(Submission(issue_id=i["id"], connector="x", state="successful", consent_at=now(), **bad))
            db.commit()


def test_uncertain_authority_blocks_until_answered(client, make):
    i = make(client, "सड़क पर गड्ढा है", prepare=False)
    u = f"/api/issues/{i['id']}"
    assert i["routing"]["needs_confirmation"] and i["routing"]["question"]["id"] == "road_owner"
    assert client.post(u + "/prepare").json()["detail"] == "authority_confirmation_needed"
    client.patch(u, json={"answers": {"road_owner": "uppwd"}})
    i = client.post(u + "/prepare").json()
    assert i["authority"]["id"] == "uppwd"
    assert client.post(u + "/confirm", json={"consent": True, "channel_id": "mvvnl-1912", "lang": "en"}).json()["detail"] == "wrong_channel"


def test_moving_the_pin_clears_the_old_answer(client, make):
    i = make(client, "pothole", answers={"road_owner": "lda"})
    i = client.put(f"/api/issues/{i['id']}/location", json={"lat": 26.87, "lon": 80.99, "source": "map"}).json()
    assert "road_owner" not in i["answers"] and i["complaint"] is None


def test_outside_area(client):
    i = client.post("/api/issues", data={"text": "garbage"}).json()
    r = client.put(f"/api/issues/{i['id']}/location", json={"lat": 28.61, "lon": 77.2, "source": "gps"})
    assert (r.status_code, r.json()["detail"]) == (422, "outside_pilot_area")


def test_text_without_a_known_issue_asks(client, make):
    i = client.post("/api/issues", data={"text": "please help"}).json()
    assert i["category"] is None
    client.put(f"/api/issues/{i['id']}/location", json={"lat": 26.85, "lon": 80.95, "source": "map"})
    assert client.post(f"/api/issues/{i['id']}/prepare").json()["detail"] == "category_needed"


def test_duplicates_and_support(client, other, make):
    a = make(client, "sewer overflow", 26.8800, 80.9100, answers={"drain_type": "sewer"})
    client.post(f"/api/issues/{a['id']}/confirm", json={"consent": True, "channel_id": "jalkal-1", "lang": "en"})
    client.post(f"/api/issues/{a['id']}/sent", json={})
    near = make(other, "sewer overflow", 26.8803, 80.9101, answers={"drain_type": "sewer"})
    far = make(other, "sewer overflow", 26.8850, 80.9100, answers={"drain_type": "sewer"})
    assert [d["code"] for d in near["duplicates"]] == [a["code"]] and far["duplicates"] == []
    assert "lat" not in near["duplicates"][0]
    assert [other.post(f"/api/support/{a['code']}").json()["support_count"] for _ in range(2)] == [1, 1]
    assert client.post(f"/api/support/{a['code']}").status_code == 404


def test_reports_are_private(client, other, make):
    i = make(client)
    p = upload(client).json()["photo"]
    assert other.get(f"/api/issues/{i['id']}").status_code == 404
    assert other.post(f"/api/issues/{i['id']}/status", json={"status": "resolved"}).status_code == 404
    assert client.get(f"/api/evidence/{p}").status_code == 200 and other.get(f"/api/evidence/{p}").status_code == 404
    assert other.get("/api/admin/overview").status_code == 403


def test_public_map_is_opt_in_and_coarse(client, make):
    i = make(client, "transformer sparking", 26.8111, 80.9222, prepare=False)
    u = f"/api/issues/{i['id']}"
    has = lambda: [c for c in client.get("/api/public/map?category=power_outage").json()["cells"] if abs(c["lat"] - 26.811) < .005 and abs(c["lon"] - 80.922) < .005]
    def send():
        client.post(u + "/prepare"); client.post(u + "/confirm", json={"consent": True, "channel_id": "mvvnl-1912", "lang": "en"}); client.post(u + "/sent", json={})
    client.patch(u, json={"share_publicly": True})
    assert not has()  # not submitted yet
    send()
    c = has()
    assert len(c) == 1 and (c[0]["lat"], c[0]["lon"]) != (26.8111, 80.9222) and set(c[0]) == {"lat", "lon", "count", "categories"}


def test_accounts(client, other):
    cred = {"email": "asha@example.com", "password": "long enough pw", "name": "Asha"}
    i = client.post("/api/issues", data={"text": "garbage"}).json()
    assert client.post("/api/auth/register", json=cred).json()["role"] == "citizen"
    assert client.get(f"/api/issues/{i['id']}").status_code == 200  # guest reports are kept
    assert other.post("/api/auth/register", json={**cred, "email": "ASHA@example.com"}).json()["detail"] == "email_in_use"
    assert other.post("/api/auth/login", json={**cred, "password": "wrong password"}).status_code == 401
    j = other.post("/api/issues", data={"text": "bijli nahi hai"}).json()
    assert other.post("/api/auth/login", json=cred).status_code == 200
    assert {i["id"], j["id"]} <= {x["id"] for x in other.get("/api/issues").json()}
    raw = (settings.storage / "spanda.db").read_bytes() + (settings.storage / "spanda.db-wal").read_bytes()
    assert b"asha@example.com" not in raw and b"Asha" not in raw
    client.post("/api/auth/logout")
    assert client.get("/api/issues").status_code == 401


def test_erasure(client):
    i = upload(client).json()
    before = len(list((settings.storage / "evidence").iterdir()))
    assert client.delete("/api/me").json() == {"ok": True}
    assert len(list((settings.storage / "evidence").iterdir())) == before - 1
    assert client.get("/api/issues").status_code == 401


def test_staff_must_give_a_basis(client, staff, make):
    i = make(client)
    a = f"/api/admin/issues/{i['id']}/status"
    assert staff.post(a, json={"status": "resolved", "note": "Site visit 3 Jan"}).json()["detail"] == "not_submitted"
    client.post(f"/api/issues/{i['id']}/confirm", json={"consent": True, "channel_id": "lnn-1533", "lang": "en"})
    client.post(f"/api/issues/{i['id']}/sent", json={})
    assert staff.post(a, json={"status": "resolved"}).json()["detail"] == "note_needed"
    assert staff.post(a, json={"status": "resolved", "note": "Site visit 3 Jan"}).json()["status"] == "resolved"
    o = staff.get("/api/admin/overview").json()
    assert o["by_status"]["resolved"] >= 1 and o["demo"] is False


def test_request_forgery_and_uploads(client):
    assert client.post("/api/issues", data={"text": "garbage"}, headers={"x-spanda": ""}).status_code == 403
    assert client.post("/api/issues", files={"photo": ("x.jpg", b"<?php", "image/jpeg")}).json()["detail"] == "bad_image"
    big = b"0" * (settings.max_upload_mb * 1024 * 1024 + 200_000)
    assert client.post("/api/issues", files={"photo": ("x.jpg", big, "image/jpeg")}).status_code == 413
    assert client.post("/api/issues").json()["detail"] == "photo_or_text_needed"
    assert client.get("/../backend/storage/secret.key").status_code in (200, 404)
    assert "default-src 'self'" in client.get("/api/health").headers["content-security-policy"]


def test_rate_limit(client, monkeypatch):
    monkeypatch.setattr(settings, "rate_limits", True)
    codes = [client.post("/api/issues", data={"text": "garbage"}).status_code for _ in range(17)]
    assert codes[:15] == [201] * 15 and codes[-1] == 429


def test_email_is_sent_with_photo_but_not_called_registered(client, monkeypatch):
    import smtplib
    sent = []

    class Fake:
        def __init__(self, *a, **k): pass
        def __enter__(self): return self
        def __exit__(self, *a): pass
        def starttls(self, **k): pass
        def login(self, *a): pass
        def send_message(self, m): sent.append(m)
    monkeypatch.setattr(smtplib, "SMTP", Fake)
    for k, v in {"smtp_host": "mail.test", "smtp_from": "spanda@example.org", "smtp_user": "u", "smtp_password": "p"}.items():
        monkeypatch.setattr(settings, k, v)
    i = upload(client, text="garbage").json()
    u = f"/api/issues/{i['id']}"
    client.put(u + "/location", json={"lat": 26.8467, "lon": 80.9462, "source": "map"})
    client.post(u + "/prepare")
    ask = {"consent": True, "channel_id": "lnn-email", "lang": "hi", "reply_email": "asha@example.com"}
    for bad in ("a@b.com\nBcc: x@y.com", "a@b.com, c@d.com"):
        assert client.post(u + "/confirm", json={**ask, "reply_email": bad}).status_code == 422
    r = client.post(u + "/confirm", json=ask).json()
    m = sent[0]
    assert (m["To"], m["Reply-To"]) == ("nnlko@nic.in", "asha@example.com") and [a.get_content_type() for a in m.iter_attachments()] == ["image/jpeg"]
    assert "लखनऊ नगर निगम" in m.get_body().get_content()
    assert r["status"] == "submitted" and r["submission"]["emailed"] and r["submission"]["state"] == "manual_action_required" and r["submission"]["reference"] is None
    assert client.post(u + "/confirm", json=ask).json()["detail"] == "already_emailed" and len(sent) == 1


def test_email_failure_falls_back_to_a_draft(client, make, monkeypatch):
    monkeypatch.setattr(settings, "smtp_host", "127.0.0.1")
    monkeypatch.setattr(settings, "smtp_port", 1)
    monkeypatch.setattr(settings, "smtp_from", "spanda@example.org")
    i = make(client)
    r = client.post(f"/api/issues/{i['id']}/confirm", json={"consent": True, "channel_id": "lnn-email", "lang": "en", "reply_email": "a@example.com"}).json()
    assert r["email_failed"] and r["action"]["url"].startswith("mailto:nnlko@nic.in") and not r["submission"]["emailed"] and r["status"] == "awaiting_confirmation"


def test_demo_never_emails(client, make, monkeypatch):
    monkeypatch.setattr(settings, "smtp_host", "mail.test")
    monkeypatch.setattr(settings, "smtp_from", "spanda@example.org")
    i = make(client, demo=True)
    r = client.post(f"/api/issues/{i['id']}/confirm", json={"consent": True, "channel_id": "lnn-email", "lang": "en", "reply_email": "a@example.com"}).json()
    assert r["submission"]["simulated"] and not r["submission"]["emailed"]


@pytest.mark.parametrize("text,answers", [("garbage", None), ("no water supply", None), ("power cut", None), ("pothole", {"road_owner": "uppwd"}), ("pothole", {"road_owner": "lda"})])
def test_state_and_city_offices_have_an_email_route(client, make, text, answers):
    i = make(client, text, answers=answers)
    c = next(c for c in i["authority"]["channels"] if c["type"] == "email")
    r = client.post(f"/api/issues/{i['id']}/confirm", json={"consent": True, "channel_id": c["id"], "lang": "hi"})
    assert r.json()["action"]["url"].startswith("mailto:" + c["value"])


def test_central_offices_are_not_sent_to_the_state_cell(client, make):
    i = make(client, "pothole", answers={"road_owner": "nhai"})
    assert all(c["type"] != "email" for c in i["authority"]["channels"])
