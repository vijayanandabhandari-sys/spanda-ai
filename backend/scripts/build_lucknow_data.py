"""Build the Lucknow geographic layers from OpenStreetMap (ODbL).

Usage: python scripts/build_lucknow_data.py [--raw DIR]
With --raw, previously saved Overpass responses (bounds/places/roads.json) are used;
otherwise they are downloaded. Output goes to data/lucknow/*.geojson.
"""
import argparse, json, pathlib, urllib.parse, urllib.request
from shapely.geometry import LineString, Point, mapping
from shapely.ops import linemerge, polygonize, unary_union

OVERPASS = "https://overpass.kumi.systems/api/interpreter"
DISTRICT, TEHSIL, CANTONMENT = 1959018, 10020494, 19925469  # the last is mapped land use, not a legal limit
AREA = 3600000000 + DISTRICT
QUERIES = {
    "bounds": f"[out:json][timeout:90];(relation({DISTRICT});relation({TEHSIL});relation({CANTONMENT}););out geom;",
    "places": f'[out:json][timeout:90];area({AREA})->.a;nwr(area.a)[place~"suburb|neighbourhood|quarter|locality|town|village"][name];out center tags;',
    "roads": f'[out:json][timeout:150];area({AREA})->.a;way(area.a)[highway~"^(motorway|trunk|primary|secondary|motorway_link|trunk_link)$"];out tags geom;',
}
OUT = pathlib.Path(__file__).resolve().parents[1] / "data" / "lucknow"


def load(name, raw):
    if raw:
        return json.loads((pathlib.Path(raw) / f"{name}.json").read_text())
    body = urllib.parse.urlencode({"data": QUERIES[name]}).encode()
    req = urllib.request.Request(OVERPASS, body, {"User-Agent": "SpandaAI/0.1"})
    return json.load(urllib.request.urlopen(req, timeout=180))


def write(name, features, stamp):
    OUT.mkdir(parents=True, exist_ok=True)
    doc = {"type": "FeatureCollection", "attribution": "© OpenStreetMap contributors, ODbL 1.0",
           "osm_timestamp": stamp, "features": features}
    (OUT / name).write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")))
    print(name, len(features))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw")
    raw = ap.parse_args().raw

    data = load("bounds", raw)
    feats = []
    for rel in data["elements"]:
        lines = [LineString([(p["lon"], p["lat"]) for p in m["geometry"]])
                 for m in rel["members"] if m.get("role") == "outer"]
        poly = unary_union(list(polygonize(linemerge(lines)))).simplify(0.0002)
        kind = {DISTRICT: "district", TEHSIL: "tehsil", CANTONMENT: "cantonment"}[rel["id"]]
        assert poly.is_valid and poly.contains(Point(80.9462, 26.8467)) == (kind != "cantonment"), "Hazratganj check failed"
        feats.append({"type": "Feature", "geometry": mapping(poly),
                      "properties": {"kind": kind, "name": rel["tags"]["name"], "osm_relation": rel["id"]}})
    write("boundaries.geojson", feats, data["osm3s"]["timestamp_osm_base"])

    data = load("places", raw)
    feats = []
    for e in data["elements"]:
        t, c = e["tags"], e.get("center", e)
        feats.append({"type": "Feature",
                      "geometry": {"type": "Point", "coordinates": [round(c["lon"], 6), round(c["lat"], 6)]},
                      "properties": {"name": t.get("name:en") or t["name"], "name_hi": t.get("name:hi"), "place": t["place"]}})
    write("places.geojson", feats, data["osm3s"]["timestamp_osm_base"])

    data = load("roads", raw)
    feats = []
    for e in data["elements"]:
        t = e["tags"]
        line = LineString([(p["lon"], p["lat"]) for p in e["geometry"]]).simplify(0.00003)
        feats.append({"type": "Feature",
                      "geometry": {"type": "LineString", "coordinates": [[round(x, 6), round(y, 6)] for x, y in line.coords]},
                      "properties": {"name": t.get("name:en") or t.get("name"), "name_hi": t.get("name:hi"),
                                     "ref": t.get("ref"), "class": t["highway"]}})
    write("roads.geojson", feats, data["osm3s"]["timestamp_osm_base"])


if __name__ == "__main__":
    main()
