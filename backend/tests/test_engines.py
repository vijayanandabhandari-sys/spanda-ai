import io

import pytest
from PIL import Image

from app import complaint, geo, nlp, routing, security, submission, vision
from app.models import now
from .conftest import DEMO

PACK = geo.city()
CITY = {"municipal": "likely"}


@pytest.mark.parametrize("text,cat", [
    ("There is a huge pothole near the crossing", "road_damage"), ("सड़क पर बड़ा गड्ढा है", "road_damage"), ("sadak pe bada gaddha hai", "road_damage"),
    ("garbage has not been collected for a week", "garbage"), ("यहाँ कूड़े का ढेर लगा है", "garbage"), ("kachra pada hai", "garbage"),
    ("No water supply since morning", "no_water"), ("सुबह से पानी नहीं आ रहा है", "no_water"), ("subah se paani nahi aa raha", "no_water"),
    ("बिजली चली गई है", "power_outage"), ("power cut in our area since 3 hours", "power_outage"), ("bijli nahi hai", "power_outage"),
    ("street light not working on our lane", "streetlight"), ("स्ट्रीट लाइट खराब है", "streetlight"), ("नाली जाम है और गंदा पानी सड़क पर है", "drainage"),
    ("water pipeline burst near the school", "water_leak"), ("पाइप लाइन फट गई है", "water_leak"), ("नल में गंदा पानी आ रहा है", "irregular_water"),
    ("the park bench is broken", "infrastructure"), ("hello how are you", None)])
def test_language(text, cat):
    assert nlp.understand(text)["category"] == cat


def test_severity_is_explained():
    level, why = nlp.severity("road_damage", "A boy fell here, near the school", {"blocking": True})
    assert level == "high" and {"danger", "sensitive_place", "blocking"} <= set(why)
    assert nlp.severity("garbage", "", {})[0] == "low"


@pytest.mark.skipif(not vision.available(), reason="model not downloaded")
@pytest.mark.parametrize("name,cat", [("garbage", "garbage"), ("pothole", "road_damage"), ("streetlight", "streetlight")])
def test_vision_demo_photos(name, cat):
    r = vision.classify(vision.embed(Image.open(DEMO / f"{name}.jpg")))
    assert (r["category"], r["certainty"]) == (cat, "clear")


@pytest.mark.skipif(not vision.available(), reason="model not downloaded")
def test_vision_rejects_blank():
    assert vision.classify(vision.embed(Image.new("RGB", (400, 300), "white")))["category"] is None


def test_locate():
    p = geo.locate(26.8467, 80.9462)
    assert p["in_area"] and p["municipal"] == "likely" and p["locality_hi"] and p["ward"] is None
    assert geo.locate(28.61, 77.20) == {"in_area": False}


def road(ref=None, cls="primary", name="X Road"):
    return {**CITY, "major_road": {"ref": ref, "name": name, "class": cls, "distance_m": 3}}


@pytest.mark.parametrize("place,top,ask", [(road("NH27"), "nhai", True), (road("MDR77C"), "uppwd", False), (road("SH25"), "uppwd", False), (road(), "uppwd", True), (CITY, "lnn", True)])
def test_road_owner(place, top, ask):
    r = routing.route(PACK, "road_damage", place)
    assert (r["authority"], r["needs_confirmation"]) == (top, ask)


def test_road_answer_wins():
    r = routing.route(PACK, "road_damage", road("NH27"), {"road_owner": "lda"})
    assert r["authority"] == "lda" and not r["needs_confirmation"] and r["certainty"] == "confirmed_by_you"
    assert routing.route(PACK, "road_damage", CITY, {"road_owner": "unknown"})["authority"] == "igrs"


@pytest.mark.parametrize("cat,top", [("garbage", "lnn"), ("no_water", "jalkal"), ("water_leak", "jalkal"), ("power_outage", "mvvnl"), ("streetlight", "lnn"), ("other_service", "igrs")])
def test_routes(cat, top):
    r = routing.route(PACK, cat, CITY)
    assert r["authority"] == top and not r["needs_confirmation"]


def test_rural_point_is_not_assumed_municipal():
    r = routing.route(PACK, "garbage", {"municipal": "uncertain"})
    assert r["needs_confirmation"] and r["warning"] == "outside_city_limits"
    assert not routing.route(PACK, "power_outage", {"municipal": "uncertain"})["needs_confirmation"]


def test_cantonment_is_not_sent_to_nagar_nigam():
    place = geo.locate(26.8100, 80.9550)
    r = routing.route(PACK, "garbage", place)
    assert place["municipal"] == "cantonment" and r["authority"] == "cantt" and r["needs_confirmation"]
    assert routing.route(PACK, "power_outage", place)["authority"] == "mvvnl"


def test_registry_integrity():
    cats = set(nlp.BASE)
    assert set(PACK.data["routing"]) == cats
    for rule in PACK.data["routing"].values():
        for c in rule["candidates"] + rule.get("question", {}).get("options", []):
            assert c["authority"] in PACK.authorities
    ids = [c["id"] for a in PACK.authorities.values() for c in a["channels"]]
    assert len(ids) == len(set(ids))
    for a in PACK.authorities.values():
        for c in a["channels"]:
            assert c["source_url"].startswith("https://") and c["last_verified"] and c["verification"] in ("official_source", "secondary_source")


def test_complaint_states_only_known_facts():
    place = {"road": None, "locality_en": "Hazratganj", "locality_hi": "हज़रतगंज"}
    c = complaint.build("garbage", place, 26.8467, 80.9462, "Smells bad", "low", ["base_1"], PACK.authorities["lnn"], None, now(), False, PACK.data)
    assert "Smells bad" in c["en"]["body"] and "“Smells bad”" in c["hi"]["body"] and "लखनऊ नगर निगम" in c["hi"]["body"]
    assert "photograph" not in c["en"]["body"] and "Ward" not in c["en"]["body"] and "None" not in c["en"]["body"] + c["hi"]["body"]


def test_handoff_never_claims_success():
    text = {"subject": "S & S", "body": "a\nb"}
    for a in PACK.authorities.values():
        for c in a["channels"]:
            r = submission.connector_for(c, False).submit(c, text)
            assert r["state"] == "manual_action_required" and r["reference"] is None
    wa = submission.HandoffConnector().submit(PACK.channels["lnn-whatsapp"][1], text)
    assert wa["action"]["url"] == "https://wa.me/919219902911?text=S%20%26%20S%0A%0Aa%0Ab"


def test_image_cleaning_strips_metadata_and_reads_gps():
    im, exif = Image.new("RGB", (300, 200), "red"), Image.Exif()
    exif.get_ifd(0x8825).update({1: "N", 2: (26.0, 50.0, 48.12), 3: "E", 4: (80.0, 56.0, 46.32)})
    buf = io.BytesIO()
    im.save(buf, "JPEG", exif=exif)
    _, out, gps = security.clean_image(buf.getvalue() + b"<script>alert(1)</script>")
    assert gps == (26.8467, 80.9462) and b"script" not in out and not Image.open(io.BytesIO(out)).getexif()


@pytest.mark.parametrize("raw", [b"", b"<svg onload=alert(1)>", b"GIF89a" + b"0" * 50, b"\xff\xd8\xff\xe0broken"])
def test_bad_images(raw):
    with pytest.raises(security.BadImage):
        security.clean_image(raw)
