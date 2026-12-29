"""Fill the dashboard with SIMULATED reports (is_demo = true). They never mix with real ones.

python scripts/seed_demo.py [count] | python scripts/seed_demo.py --clear
"""
import datetime as dt, pathlib, random, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from sqlalchemy import delete
from app import geo, nlp, registry, routing
from app.models import Issue, Location, SessionLocal, StatusHistory, Submission, User, now

registry.sync()
with SessionLocal.begin() as db:
    if "--clear" in sys.argv:
        print("removed", db.execute(delete(Issue).where(Issue.is_demo)).rowcount)
        raise SystemExit
    rnd = random.Random(7)
    pack = geo.city()
    places = [(p, g) for p, g in pack.places if p["place"] in ("suburb", "neighbourhood") and geo.distance_m(26.85, 80.95, g.y, g.x) < 9000]
    user = User(role="guest")
    db.add(user)
    db.flush()
    mix = ["garbage"] * 30 + ["road_damage"] * 22 + ["drainage"] * 14 + ["streetlight"] * 12 + ["power_outage"] * 8 + ["no_water"] * 7 + ["water_leak"] * 5 + ["infrastructure"] * 2
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 120
    weights = [1 / (1 + i) for i in range(len(places))]
    for _ in range(count):
        cat, (p, g) = rnd.choice(mix), rnd.choices(places, weights)[0]
        lat, lon = g.y + rnd.gauss(0, .003), g.x + rnd.gauss(0, .003)
        made = now() - dt.timedelta(hours=rnd.uniform(2, 24 * 45))
        place = {"municipal": "likely", "major_road": pack.nearest_road(lat, lon, 25)}
        r = routing.route(pack, cat, place)
        sev, fac = nlp.severity(cat, "", {f: rnd.random() < .15 for f in nlp.FACTORS})
        status = rnd.choices(["submitted", "acknowledged", "in_progress", "resolved", "needs_attention", "rejected"], [25, 18, 20, 28, 7, 2])[0]
        i = Issue(code=f"DEMO-{rnd.randrange(16**8):08X}", user_id=user.id, city_id=pack.data["id"], category=cat, category_source="ai", status=status, severity=sev, severity_factors=fac,
                  analysis={}, answers={}, routing=r, authority_id=r["authority"], complaint={}, is_demo=True, share_publicly=True, created_at=made, updated_at=made)
        i.location = Location(lat=lat, lon=lon, source="map", locality_en=p["name"], locality_hi=p.get("name_hi") or p["name"], details=place)
        ch = pack.authorities[r["authority"]]["channels"][0]["id"]
        i.submissions.append(Submission(channel_id=ch, connector="simulator", state="successful", simulated=True, consent_at=made, reference=f"DEMO-{rnd.randrange(16**6):06X}", reference_source="simulator", created_at=made))
        i.history.append(StatusHistory(status="submitted", source="simulator", created_at=made))
        if status != "submitted":
            i.history.append(StatusHistory(status=status, source="simulator", created_at=min(now(), made + dt.timedelta(hours=rnd.uniform(4, 240)))))
        db.add(i)
print(f"{count} simulated reports added")
