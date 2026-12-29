"""SPANDA AI HTTP API."""
import collections
import datetime as dt
import hashlib
import json
import secrets
from contextlib import asynccontextmanager
from typing import Annotated, Literal

import numpy as np
from fastapi import Cookie, Depends, FastAPI, File, Form, HTTPException, Request, Response, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from . import complaint as complaints
from . import geo, nlp, registry, routing, security, submission, vision
from .config import BASE, DATA, settings
from .models import AuditLog, Duplicate, Evidence, Issue, Location, Session_, SessionLocal, StatusHistory, Submission, Support, User, Ward, now

CATEGORIES = {c["id"]: c for c in json.loads((DATA / "categories.json").read_text("utf-8"))}
DIST = BASE.parent / "frontend" / "dist"
OPEN = ("submitted", "acknowledged", "in_progress", "needs_attention")


@asynccontextmanager
async def lifespan(_):
    registry.sync()
    yield


app = FastAPI(title="SPANDA AI", version="0.1.0", lifespan=lifespan, docs_url="/api/docs", openapi_url="/api/openapi.json", redoc_url=None)


def fail(status, code):
    """Errors are codes; the interface turns them into Hindi or English."""
    raise HTTPException(status, code)


# ---------- middleware ----------

@app.middleware("http")
async def guard(request: Request, call_next):
    if request.method not in ("GET", "HEAD", "OPTIONS"):
        # A custom header cannot be sent cross-site without CORS permission, which is never granted.
        if request.headers.get("x-spanda") != "1":
            return JSONResponse({"detail": "bad_origin"}, 403)
        length = request.headers.get("content-length", "0")
        if "transfer-encoding" in request.headers or not length.isdigit():
            return JSONResponse({"detail": "length_required"}, 411)  # size must be known before reading the body
        if int(length) > settings.max_upload_mb * 1024 * 1024 + 100_000:
            return JSONResponse({"detail": "file_too_large"}, 413)
    r = await call_next(request)
    r.headers["X-Content-Type-Options"] = "nosniff"
    r.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    r.headers["Permissions-Policy"] = "camera=(self), geolocation=(self), microphone=(self)"
    if not request.url.path.startswith("/api/docs"):
        r.headers["Content-Security-Policy"] = (
            "default-src 'self'; font-src 'self' data:; img-src 'self' data: blob: https://tile.openstreetmap.org; style-src 'self' 'unsafe-inline'; "
            "object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'")
    if request.url.path.startswith("/api/"):
        r.headers.setdefault("Cache-Control", "no-store")
    return r


# ---------- dependencies ----------

def database():
    with SessionLocal() as db:
        yield db


DB = Annotated[Session, Depends(database)]


def session_user(db: DB, spanda_session: Annotated[str | None, Cookie()] = None):
    if not spanda_session:
        return None
    s = db.get(Session_, security.token_hash(spanda_session))
    return db.get(User, s.user_id) if s and s.expires_at > now() else None


Maybe = Annotated[User | None, Depends(session_user)]


def require_user(user: Maybe):
    return user or fail(401, "no_session")


def require_staff(user: Maybe):
    if not user or user.role not in ("staff", "admin"):
        fail(403, "staff_only")
    return user


Me = Annotated[User, Depends(require_user)]
Staff = Annotated[User, Depends(require_staff)]


def audit(db, user, action, target=None, **detail):
    db.add(AuditLog(user_id=user.id if user else None, action=action, target=target, detail=detail))


def limit(request, name, count, seconds, extra=""):
    if not security.limiter.allow(f"{name}:{extra or request.client.host}", count, seconds):
        fail(429, "too_many_requests")


def open_session(db, response, user):
    token, hashed = security.new_token()
    db.add(Session_(token_hash=hashed, user_id=user.id, expires_at=now() + dt.timedelta(days=settings.session_days)))
    response.set_cookie("spanda_session", token, max_age=settings.session_days * 86400, httponly=True, samesite="lax", secure=settings.secure_cookies)


def own_issue(db, issue_id, user):
    issue = db.scalar(select(Issue).where(Issue.id == issue_id))
    if not issue or issue.user_id != user.id:
        fail(404, "not_found")  # same answer whether it is missing or someone else's
    return issue


# ---------- presentation ----------

def public_user(u):
    return {"role": u.role, "name": security.decrypt(u.name_enc), "email": security.decrypt(u.email_enc)}


def channel_view(c):
    return {k: c.get(k) for k in ("id", "type", "value", "label_en", "label_hi", "note_en", "note_hi", "verification", "source_url", "last_verified", "requires", "issues_reference")}


def authority_view(pack, aid):
    a = pack.authorities.get(aid)
    if not a:
        return None
    return {**{k: a[k] for k in ("id", "name_en", "name_hi", "short", "website", "verification", "source_url", "last_verified")},
            "channels": [channel_view(c) for c in a["channels"]]}


def issue_authority(pack, aid):
    """A state or city office without a verified email also gets the state grievance cell's address.

    NHAI and the Cantonment Board report to the central government, so the state cell cannot help there.
    """
    a = authority_view(pack, aid)
    if a and pack.authorities[aid]["kind"] not in ("national_road_agency", "cantonment_board") and not any(c["type"] == "email" for c in a["channels"]):
        a["channels"] += [channel_view(c) for c in pack.authorities[pack.data["fallback_authority"]]["channels"] if c["type"] == "email"]
    return a


def submission_state(issue):
    """The three states the citizen sees, with simulation flagged separately."""
    if not issue.complaint:
        return None
    s = issue.submissions[-1] if issue.submissions else None
    if not s:
        return {"state": "ready", "simulated": issue.is_demo}
    return {"state": s.state, "simulated": s.simulated, "channel_id": s.channel_id, "reference": s.reference,
            "reference_source": s.reference_source, "consent_at": s.consent_at, "at": s.created_at, "emailed": s.connector == "email"}


def issue_view(issue, full=True):
    pack = geo.city(issue.city_id)
    loc = issue.location
    out = {"id": issue.id, "code": issue.code, "category": issue.category, "status": issue.status, "severity": issue.severity,
           "is_demo": issue.is_demo, "created_at": issue.created_at, "updated_at": issue.updated_at,
           "locality_en": loc and loc.locality_en, "locality_hi": loc and loc.locality_hi,
           "authority": issue_authority(pack, issue.authority_id) if full else
           (lambda a: a and {"id": a["id"], "name_en": a["name_en"], "name_hi": a["name_hi"], "short": a["short"]})(pack.authorities.get(issue.authority_id)),
           "submission": submission_state(issue), "photo": issue.evidence[0].id if issue.evidence else None}
    if full:
        analysis = {k: v for k, v in issue.analysis.items() if k != "scores"}
        out |= {"category_source": issue.category_source, "description": issue.description, "severity_factors": issue.severity_factors,
                "analysis": analysis, "answers": issue.answers, "complaint": issue.complaint, "share_publicly": issue.share_publicly,
                "location": loc and {"lat": loc.lat, "lon": loc.lon, "accuracy_m": loc.accuracy_m, "source": loc.source, "road": loc.road, "ward_id": loc.ward_id, **loc.details},
                "routing": issue.routing and {**issue.routing, "candidates": [
                    {**c, "name_en": pack.authorities[c["authority"]]["name_en"], "name_hi": pack.authorities[c["authority"]]["name_hi"]} for c in issue.routing["candidates"]]},
                "history": [{"status": h.status, "source": h.source, "note": h.note, "at": h.created_at} for h in issue.history],
                "support_count": issue.support_count}
    return out


def set_status(db, issue, status, source, note=None):
    if issue.status != status or note:
        issue.status = status
        issue.history.append(StatusHistory(status=status, source=source, note=note))
    issue.updated_at = now()


def refresh(issue):
    """Recompute severity and routing. Any prepared complaint is stale once its facts change."""
    if issue.category:
        issue.severity, issue.severity_factors = nlp.severity(issue.category, issue.description, issue.answers)
    if issue.category and issue.location:
        loc = issue.location
        issue.routing = routing.route(geo.city(issue.city_id), issue.category, {**loc.details, "road": loc.road}, issue.answers)
        issue.authority_id = issue.routing["authority"]
    issue.complaint = None
    issue.updated_at = now()


def find_duplicates(db, issue):
    loc = issue.location
    if not loc or not issue.category:
        return []
    d = 0.0009
    rows = db.scalars(select(Issue).join(Location).where(
        Issue.id != issue.id, Issue.category == issue.category, Issue.is_demo == issue.is_demo, Issue.status.in_(OPEN),
        Issue.created_at > now() - dt.timedelta(days=30), Location.lat.between(loc.lat - d, loc.lat + d), Location.lon.between(loc.lon - d, loc.lon + d)).limit(50)).all()
    mine = next((np.frombuffer(e.embedding, np.float32) for e in issue.evidence if e.embedding), None)
    out = []
    for o in rows:
        dist = geo.distance_m(loc.lat, loc.lon, o.location.lat, o.location.lon)
        if dist > 75:
            continue
        theirs = next((np.frombuffer(e.embedding, np.float32) for e in o.evidence if e.embedding), None)
        sim = float(mine @ theirs) if mine is not None and theirs is not None else None
        out.append((o, round(dist), sim))
    out.sort(key=lambda x: (-(x[2] or 0), x[1]))
    return out[:3]


# ---------- session and accounts ----------

EMAIL = r"^[^@\s,;<>\"]+@[^@\s,;<>\"]+\.[^@\s,;<>\"]+$"


class Credentials(BaseModel):
    email: str = Field(max_length=200, pattern=EMAIL)
    password: str = Field(min_length=10, max_length=200)
    name: str | None = Field(None, max_length=80)


@app.post("/api/session")
def start_session(request: Request, response: Response, db: DB, user: Maybe):
    """Reporting needs no sign-up: a private guest session keeps the citizen's reports on this device."""
    if not user:
        limit(request, "session", 20, 3600)
        user = User(role="guest")
        db.add(user)
        db.flush()
        open_session(db, response, user)
        db.commit()
    return public_user(user)


@app.post("/api/auth/register")
def register(body: Credentials, request: Request, response: Response, db: DB, user: Maybe):
    limit(request, "auth", 10, 900)
    if user and user.role != "guest":
        fail(409, "already_signed_in")
    if not user:
        user = User()
        db.add(user)
    user.role = "citizen"
    user.email_hash, user.email_enc = security.lookup_hash(body.email), security.encrypt(body.email.strip())
    user.name_enc, user.password_hash = security.encrypt(body.name), security.hash_password(body.password)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        fail(409, "email_in_use")
    for s in db.scalars(select(Session_).where(Session_.user_id == user.id)):
        db.delete(s)  # rotate the session when privileges change
    open_session(db, response, user)
    audit(db, user, "register")
    db.commit()
    return public_user(user)


@app.post("/api/auth/login")
def login(body: Credentials, request: Request, response: Response, db: DB, user: Maybe):
    limit(request, "auth", 10, 900)
    limit(request, "auth-email", 10, 900, security.lookup_hash(body.email))
    account = db.scalar(select(User).where(User.email_hash == security.lookup_hash(body.email)))
    if not security.check_password(account.password_hash if account else None, body.password):
        audit(db, None, "login_failed")
        db.commit()
        fail(401, "wrong_credentials")
    if user and user.role == "guest" and account.role == "citizen":
        for i in db.scalars(select(Issue).where(Issue.user_id == user.id)):
            i.user_id = account.id  # reports made before signing in come along
    open_session(db, response, account)
    audit(db, account, "login")
    db.commit()
    return public_user(account)


@app.post("/api/auth/logout")
def logout(response: Response, db: DB, spanda_session: Annotated[str | None, Cookie()] = None):
    s = spanda_session and db.get(Session_, security.token_hash(spanda_session))
    if s:
        db.delete(s)
        db.commit()
    response.delete_cookie("spanda_session")
    return {"ok": True}


@app.delete("/api/me")
def delete_me(response: Response, db: DB, user: Me):
    """Erase the citizen's account, reports and photos."""
    files = [e.filename for i in db.scalars(select(Issue).where(Issue.user_id == user.id)) for e in i.evidence]
    audit(db, None, "account_deleted")
    for i in db.scalars(select(Issue).where(Issue.user_id == user.id)):
        db.delete(i)
    db.flush()
    db.delete(user)
    db.commit()
    for f in files:
        (settings.storage / "evidence" / f).unlink(missing_ok=True)
    response.delete_cookie("spanda_session")
    return {"ok": True}


# ---------- reference data ----------

@app.get("/api/meta")
def meta():
    p = geo.city().data
    return {"city": {k: p[k] for k in ("id", "name_en", "name_hi", "center", "boundary_status")}, "categories": list(CATEGORIES.values()),
            "vision": vision.available(), "demo_mode": settings.demo_mode, "can_email": submission.can_email(), "max_upload_mb": settings.max_upload_mb}


@app.get("/api/wards")
def wards(db: DB):
    return {"verification": geo.city().wards["verification"], "wards": [{"id": w.id, "number": w.number, "name": w.name} for w in
            db.scalars(select(Ward).where(Ward.city_id == settings.city).order_by(Ward.number))]}


@app.get("/api/registry")
def registry_view():
    pack = geo.city()
    return [{**authority_view(pack, a), "departments": pack.authorities[a]["departments"],
             "categories": sorted({c for c, r in pack.data["routing"].items() if any(x["authority"] == a for x in r["candidates"])}
                                  | ({"road_damage"} if a in ("lnn", "uppwd", "nhai", "lda") else set()))} for a in pack.authorities]


@app.get("/api/boundary")
def boundary(response: Response):
    response.headers["Cache-Control"] = "public, max-age=86400"
    return {"type": "FeatureCollection", "features": [{"type": "Feature", "properties": p, "geometry": g} for p, _, g in geo.city().boundaries if p["kind"] == "district"]}


# ---------- reporting ----------

@app.post("/api/issues", status_code=201)
def create_issue(request: Request, db: DB, user: Me, photo: Annotated[UploadFile | None, File()] = None,
                 text: Annotated[str, Form(max_length=1500)] = "", demo: Annotated[bool, Form()] = False):
    limit(request, "report", 30, 3600)
    limit(request, "report-user", 15, 3600, user.id)
    text = text.strip()
    if not photo and not text:
        fail(422, "photo_or_text_needed")
    if demo and not settings.demo_mode:
        fail(403, "demo_disabled")
    said = nlp.understand(text) if text else None
    result, gps, shot = None, None, None
    if photo:
        raw = photo.file.read(settings.max_upload_mb * 1024 * 1024 + 1)
        if len(raw) > settings.max_upload_mb * 1024 * 1024:
            fail(413, "file_too_large")
        try:
            image, jpeg, gps = security.clean_image(raw)
        except security.BadImage:
            fail(422, "bad_image")
        vec = None
        try:
            vec = vision.embed(image)
            result = vision.classify(vec)
            if result["category"] == "streetlight" and result["certainty"] == "clear":
                result["certainty"] = "possible"  # a photo shows the pole, not whether the light works at night
        except vision.ModelUnavailable:
            result = {"category": None, "certainty": "unavailable", "alternatives": []}
        shot = (image.size, jpeg, vec)

    # Words the citizen chose outrank the image model; disagreement is surfaced, never hidden.
    pick = said if said and said["category"] else result or said
    analysis = {**pick, "basis": "text" if pick is said else "photo", "photo_result": result and {k: result[k] for k in ("category", "certainty")},
                "conflict": bool(said and result and said["category"] and result["category"] and said["category"] != result["category"])}
    if gps:
        analysis["photo_location"] = {"lat": gps[0], "lon": gps[1]}
    issue = Issue(code=f"SPD-{secrets.token_hex(4).upper()}", user_id=user.id, city_id=settings.city, category=pick["category"],
                  category_source="ai" if pick["category"] else None, description=text, analysis=analysis, answers={}, is_demo=demo)
    db.add(issue)
    issue.history.append(StatusHistory(status="draft", source="citizen"))
    if shot:
        (w, h), jpeg, vec = shot
        name = secrets.token_hex(16) + ".jpg"
        (settings.storage / "evidence" / name).write_bytes(jpeg)
        issue.evidence.append(Evidence(filename=name, width=w, height=h, sha256=hashlib.sha256(jpeg).hexdigest(), embedding=vec.tobytes() if vec is not None else None))
    refresh(issue)
    db.flush()
    audit(db, user, "issue_created", issue.id, demo=demo, photo=bool(shot))
    db.commit()
    return issue_view(issue)


class Place(BaseModel):
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)
    accuracy_m: float | None = Field(None, ge=0, le=100_000)
    source: Literal["gps", "map", "photo"]


def editable(issue):
    if issue.submissions:
        fail(409, "already_confirmed")


@app.put("/api/issues/{issue_id}/location")
def put_location(issue_id: str, body: Place, request: Request, db: DB, user: Me):
    limit(request, "locate", 60, 600)
    issue = own_issue(db, issue_id, user)
    editable(issue)
    found = geo.locate(body.lat, body.lon, body.accuracy_m, issue.city_id)
    if not found["in_area"]:
        fail(422, "outside_pilot_area")
    loc = issue.location or Location()
    loc.lat, loc.lon, loc.accuracy_m, loc.source = body.lat, body.lon, body.accuracy_m, body.source
    loc.locality_en, loc.locality_hi, loc.road, loc.ward_id = found["locality_en"], found["locality_hi"], found["road"], None
    loc.details = {k: found[k] for k in ("municipal", "major_road", "locality_basis", "ward_status", "geocoder")}
    issue.location = loc
    issue.answers = {k: v for k, v in issue.answers.items() if k not in ("authority", "road_owner")}  # these described the old place
    refresh(issue)
    db.commit()
    return issue_view(issue)


class Edit(BaseModel):
    category: str | None = None
    description: str | None = Field(None, max_length=1500)
    answers: dict[str, str | bool] | None = Field(None, max_length=12)
    ward_id: int | None = None
    share_publicly: bool | None = None


@app.patch("/api/issues/{issue_id}")
def edit_issue(issue_id: str, body: Edit, db: DB, user: Me):
    issue = own_issue(db, issue_id, user)
    editable(issue)
    if body.category is not None:
        if body.category not in CATEGORIES:
            fail(422, "unknown_category")
        if body.category != issue.category:
            issue.answers = {k: v for k, v in issue.answers.items() if k in nlp.FACTORS}
        issue.category, issue.category_source = body.category, "citizen"
    if body.description is not None:
        issue.description = body.description.strip()
    if body.answers is not None:
        allowed = {"authority", "road_owner", "drain_type", *nlp.FACTORS}
        if not set(body.answers) <= allowed or any(isinstance(v, str) and len(v) > 40 for v in body.answers.values()):
            fail(422, "unknown_answer")
        issue.answers = {**issue.answers, **body.answers}
    if body.ward_id is not None:
        if not issue.location or not db.get(Ward, body.ward_id):
            fail(422, "unknown_ward")
        issue.location.ward_id = body.ward_id
    if body.share_publicly is not None:
        issue.share_publicly = body.share_publicly
    refresh(issue)
    db.commit()
    return issue_view(issue)


@app.post("/api/issues/{issue_id}/prepare")
def prepare(issue_id: str, db: DB, user: Me):
    issue = own_issue(db, issue_id, user)
    editable(issue)
    if not issue.category:
        fail(409, "category_needed")
    if not issue.location:
        fail(409, "location_needed")
    if issue.routing["needs_confirmation"]:
        fail(409, "authority_confirmation_needed")
    pack, loc = geo.city(issue.city_id), issue.location
    a = pack.authorities[issue.authority_id]
    dep = next((d for d in a["departments"] if d["id"] == issue.routing["department"]), None)
    ward = loc.ward_id and db.get(Ward, loc.ward_id)
    issue.complaint = complaints.build(
        issue.category, {"road": loc.road, "locality_en": loc.locality_en, "locality_hi": loc.locality_hi}, loc.lat, loc.lon, issue.description,
        issue.severity, issue.severity_factors, a, dep, issue.created_at, bool(issue.evidence), pack.data, ward and f"{ward.number} {ward.name}")
    set_status(db, issue, "awaiting_confirmation", "system")
    dups = find_duplicates(db, issue)
    for old in db.scalars(select(Duplicate).where(Duplicate.issue_id == issue.id)):
        db.delete(old)
    db.flush()
    for o, dist, sim in dups:
        db.add(Duplicate(issue_id=issue.id, other_id=o.id, distance_m=dist, similarity=sim))
    db.commit()
    return {**issue_view(issue), "duplicates": [{"code": o.code, "distance_m": dist, "reported_at": o.created_at, "status": o.status,
            "looks_similar": sim is not None and sim > .85, "support_count": o.support_count, "mine": o.user_id == user.id} for o, dist, sim in dups]}


class Confirm(BaseModel):
    consent: Literal[True]
    channel_id: str = Field(max_length=40)
    lang: Literal["hi", "en"]
    body: str | None = Field(None, min_length=20, max_length=4000)
    reply_email: str | None = Field(None, max_length=200, pattern=EMAIL)


@app.post("/api/issues/{issue_id}/confirm")
def confirm(issue_id: str, body: Confirm, request: Request, db: DB, user: Me):
    """The only path to a submission. It needs explicit consent and a complaint the citizen has seen."""
    limit(request, "confirm", 20, 3600, user.id)
    issue = own_issue(db, issue_id, user)
    if not issue.complaint:
        fail(409, "not_prepared")
    last = issue.submissions[-1] if issue.submissions else None
    if last and last.state == "successful":
        fail(409, "already_registered")
    pack = geo.city(issue.city_id)
    owner, channel = pack.channels.get(body.channel_id, (None, None))
    if not channel or owner["id"] not in (issue.authority_id, pack.data["fallback_authority"]):
        fail(422, "wrong_channel")
    if body.body:
        issue.complaint = {**issue.complaint, body.lang: {**issue.complaint[body.lang], "body": body.body.strip()}}
    photo = settings.storage / "evidence" / issue.evidence[0].filename if issue.evidence else None
    connector = submission.connector_for(channel, issue.is_demo, body.reply_email, photo)
    if connector.name == "email":
        if any(s.connector == "email" and s.channel_id == channel["id"] for s in issue.submissions):
            fail(409, "already_emailed")
        limit(request, "email-user", 5, 86400, user.id)
        limit(request, "email-ip", 10, 86400)
        limit(request, "email-all", 200, 86400, "all")
    res = connector.submit(channel, issue.complaint[body.lang])
    issue.submissions.append(Submission(channel_id=channel["id"], connector=connector.name, state=res["state"], simulated=res["simulated"],
                                        consent_at=now(), reference=res["reference"], reference_source=res["reference_source"]))
    if connector.name == "email":
        set_status(db, issue, "submitted", "system", f"Emailed to {channel['value']}")
    if res["state"] == "successful":
        set_status(db, issue, "submitted", "simulator" if res["simulated"] else "system")
    audit(db, user, "submission", issue.id, channel=channel["id"], state=res["state"], simulated=res["simulated"])
    db.commit()
    return {**issue_view(issue), "action": res["action"], "email_failed": res.get("email_failed", False)}


class Reference(BaseModel):
    reference: str | None = Field(None, min_length=3, max_length=80, pattern=r"^[\w\-/. ]+$")


@app.post("/api/issues/{issue_id}/sent")
def sent(issue_id: str, body: Reference, db: DB, user: Me):
    """The citizen finished the official step. Only a reference number turns it into a registered complaint."""
    issue = own_issue(db, issue_id, user)
    if not issue.submissions or issue.is_demo:
        fail(409, "not_confirmed")
    s = issue.submissions[-1]
    if s.reference_source == "official_api":
        fail(409, "already_registered")
    if body.reference:
        s.reference, s.reference_source, s.state = body.reference.strip(), "citizen_entered", "successful"
    if issue.status in ("draft", "awaiting_confirmation"):
        set_status(db, issue, "submitted", "citizen")
    audit(db, user, "marked_sent", issue.id, has_reference=bool(body.reference))
    db.commit()
    return issue_view(issue)


class StatusUpdate(BaseModel):
    status: Literal["acknowledged", "in_progress", "resolved", "rejected", "needs_attention"]
    note: str | None = Field(None, max_length=500)


def update_status(db, issue, body, source):
    if issue.status not in (*OPEN, "resolved", "rejected"):
        fail(409, "not_submitted")
    set_status(db, issue, body.status, source, body.note)


@app.post("/api/issues/{issue_id}/status")
def citizen_status(issue_id: str, body: StatusUpdate, db: DB, user: Me):
    issue = own_issue(db, issue_id, user)
    update_status(db, issue, body, "citizen")
    audit(db, user, "status", issue.id, status=body.status, by="citizen")
    db.commit()
    return issue_view(issue)


@app.post("/api/support/{code}")
def support(code: str, request: Request, db: DB, user: Me):
    limit(request, "support", 30, 3600, user.id)
    issue = db.scalar(select(Issue).where(Issue.code == code, Issue.status.in_(OPEN)))
    if not issue or issue.user_id == user.id:
        fail(404, "not_found")
    if not db.get(Support, (issue.id, user.id)):
        db.add(Support(issue_id=issue.id, user_id=user.id))
        issue.support_count += 1
        db.commit()
    return {"support_count": issue.support_count}


@app.get("/api/issues")
def my_issues(db: DB, user: Me):
    rows = db.scalars(select(Issue).where(Issue.user_id == user.id).options(selectinload(Issue.location), selectinload(Issue.evidence), selectinload(Issue.submissions)).order_by(Issue.created_at.desc()).limit(200))
    return [issue_view(i, full=False) for i in rows]


@app.get("/api/issues/{issue_id}")
def get_issue(issue_id: str, db: DB, user: Me):
    return issue_view(own_issue(db, issue_id, user))


@app.delete("/api/issues/{issue_id}")
def delete_issue(issue_id: str, db: DB, user: Me):
    issue = own_issue(db, issue_id, user)
    files = [e.filename for e in issue.evidence]
    db.delete(issue)
    audit(db, user, "issue_deleted", issue_id)
    db.commit()
    for f in files:
        (settings.storage / "evidence" / f).unlink(missing_ok=True)
    return {"ok": True}


@app.get("/api/evidence/{evidence_id}")
def evidence(evidence_id: str, db: DB, user: Me):
    e = db.get(Evidence, evidence_id)
    issue = e and db.get(Issue, e.issue_id)
    if not issue or (issue.user_id != user.id and user.role not in ("staff", "admin")):
        fail(404, "not_found")
    if issue.user_id != user.id:
        audit(db, user, "evidence_viewed", evidence_id)
        db.commit()
    return FileResponse(settings.storage / "evidence" / e.filename, media_type="image/jpeg", headers={"Cache-Control": "private, max-age=3600"})


# ---------- public map and staff dashboard ----------

GRID = 0.0045  # about 500 m


def cell(v):
    return round((int(v // GRID) + .5) * GRID, 5)


@app.get("/api/public/map")
def public_map(db: DB, category: str | None = None, demo: bool = False):
    """Opted-in reports, counted in 500 m squares. No exact points, photos, words or names."""
    q = select(Location.lat, Location.lon, Issue.category, Issue.status).join(Issue).where(
        Issue.share_publicly, Issue.is_demo == demo, Issue.status.in_((*OPEN, "resolved")))
    if category:
        q = q.where(Issue.category == category)
    cells = collections.defaultdict(collections.Counter)
    for lat, lon, cat, _ in db.execute(q.limit(20_000)):
        cells[cell(lat), cell(lon)][cat] += 1
    return {"grid": GRID, "demo": demo, "cells": [{"lat": a, "lon": b, "count": sum(c.values()), "categories": c} for (a, b), c in cells.items()]}


@app.get("/api/admin/overview")
def overview(db: DB, _: Staff, demo: bool = False):
    base = (Issue.is_demo == demo, Issue.status != "draft")

    def counts(col):
        return {k: n for k, n in db.execute(select(col, func.count()).where(*base).group_by(col)) if k}

    issues = db.scalars(select(Issue).where(*base).options(selectinload(Issue.history), selectinload(Issue.location)).order_by(Issue.created_at.desc()).limit(5000)).all()
    hours = sorted((h.created_at - i.created_at).total_seconds() / 3600 for i in issues if i.status == "resolved"
                   for h in [next(h for h in reversed(i.history) if h.status == "resolved")])
    places, cells = collections.Counter(), collections.Counter()
    for i in issues:
        if i.location:
            places[i.location.locality_en] += 1
            cells[cell(i.location.lat), cell(i.location.lon)] += 1
    return {"demo": demo, "total": len(issues), "by_category": counts(Issue.category), "by_status": counts(Issue.status), "by_authority": counts(Issue.authority_id),
            "median_resolution_days": round(hours[len(hours) // 2] / 24, 1) if hours else None, "resolved_count": len(hours),
            "registered": db.scalar(select(func.count(func.distinct(Submission.issue_id))).join(Issue).where(*base, Submission.state == "successful")),
            "localities": places.most_common(8), "grid": GRID, "cells": [{"lat": a, "lon": b, "count": n} for (a, b), n in cells.items()]}


@app.get("/api/admin/issues")
def admin_issues(db: DB, _: Staff, demo: bool = False, category: str | None = None, status: str | None = None, offset: int = 0):
    q = select(Issue).where(Issue.is_demo == demo, Issue.status != "draft")
    if category:
        q = q.where(Issue.category == category)
    if status:
        q = q.where(Issue.status == status)
    total = db.scalar(select(func.count()).select_from(q.subquery()))
    rows = db.scalars(q.options(selectinload(Issue.location), selectinload(Issue.evidence), selectinload(Issue.submissions)).order_by(Issue.created_at.desc()).offset(max(0, offset)).limit(25))
    return {"total": total, "issues": [issue_view(i, full=False) for i in rows]}


@app.post("/api/admin/issues/{issue_id}/status")
def staff_status(issue_id: str, body: StatusUpdate, db: DB, user: Staff):
    issue = db.get(Issue, issue_id) or fail(404, "not_found")
    if not body.note or len(body.note.strip()) < 5:
        fail(422, "note_needed")  # staff must record what the update is based on
    update_status(db, issue, body, "staff")
    audit(db, user, "status", issue.id, status=body.status, by="staff")
    db.commit()
    return issue_view(issue, full=False)


@app.get("/api/health")
def health():
    return {"ok": True, "vision": vision.available()}


@app.get("/{path:path}", include_in_schema=False)
def frontend(path: str):
    if path.startswith("api/"):
        fail(404, "not_found")
    target = (DIST / path).resolve()
    if path and target.is_file() and target.is_relative_to(DIST.resolve()):
        cache = "public, max-age=31536000, immutable" if path.startswith("assets/") else "no-cache"
        return FileResponse(target, headers={"Cache-Control": cache})
    if (DIST / "index.html").exists():
        return FileResponse(DIST / "index.html", headers={"Cache-Control": "no-cache"})
    return JSONResponse({"detail": "Frontend not built. Run npm run build in frontend/."}, 404)
