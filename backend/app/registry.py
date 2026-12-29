"""Copies the city pack's registry into the database so issues can reference it."""
from sqlalchemy import delete, select

from . import geo
from .models import Authority, Base, Boundary, Channel, City, Department, RoutingRule, SessionLocal, Ward, engine


def sync():
    Base.metadata.create_all(engine)
    pack = geo.city()
    d, cid = pack.data, pack.data["id"]
    with SessionLocal.begin() as db:
        db.merge(City(id=cid, name_en=d["name_en"], name_hi=d["name_hi"], state_en=d["state_en"]))
        db.flush()
        for a in d["authorities"]:
            db.merge(Authority(id=a["id"], city_id=cid, **{k: a[k] for k in ("name_en", "name_hi", "kind", "website", "verification", "source_url", "last_verified")}))
        db.flush()
        for a in d["authorities"]:
            for x in a["departments"]:
                db.merge(Department(authority_id=a["id"], **x))
            for c in a["channels"]:
                db.merge(Channel(authority_id=a["id"], **{k: c[k] for k in ("id", "type", "value", "verification", "source_url", "last_verified")}))
        db.flush()
        db.execute(delete(RoutingRule).where(RoutingRule.city_id == cid))
        db.execute(delete(Boundary).where(Boundary.city_id == cid))
        for cat, rule in d["routing"].items():
            for c in rule["candidates"]:
                db.add(RoutingRule(city_id=cid, category=cat, authority_id=c["authority"], department_id=c["department"], confidence=c["confidence"]))
        for props, _, raw in pack.boundaries:
            db.add(Boundary(city_id=cid, kind=props["kind"], name=props["name"], geometry=raw, source=f"OpenStreetMap relation {props['osm_relation']}, ODbL"))
        have = set(db.scalars(select(Ward.number).where(Ward.city_id == cid)))
        for w in pack.wards["wards"]:
            if w["number"] not in have:
                db.add(Ward(city_id=cid, number=w["number"], name=w["name"], verification=pack.wards["verification"]))
