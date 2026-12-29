"""City packs and location intelligence. Adding a city means adding a folder under data/."""
import functools
import json
import math
import threading
import time

import httpx
from shapely import STRtree
from shapely.geometry import Point, shape
from shapely.ops import nearest_points

from .config import DATA, settings


def distance_m(lat1, lon1, lat2, lon2):
    k = math.cos(math.radians((lat1 + lat2) / 2))
    return 111_195 * math.hypot(lat2 - lat1, (lon2 - lon1) * k)


class CityPack:
    def __init__(self, city_id):
        root = DATA / city_id
        self.data = json.loads((root / "city.json").read_text("utf-8"))
        self.wards = json.loads((root / "wards.json").read_text("utf-8"))
        layers = {k: json.loads((root / f).read_text("utf-8")) for k, f in self.data["layers"].items()}
        self.boundaries = [(f["properties"], shape(f["geometry"]), f["geometry"]) for f in layers["boundaries"]["features"]]
        self.district = next(g for p, g, _ in self.boundaries if p["kind"] == "district")
        self.cantonment = next((g for p, g, _ in self.boundaries if p["kind"] == "cantonment"), None)
        self.places = [(f["properties"], shape(f["geometry"])) for f in layers["places"]["features"]]
        self.roads = [(f["properties"], shape(f["geometry"])) for f in layers["roads"]["features"]]
        self.place_tree = STRtree([g for _, g in self.places])
        self.road_tree = STRtree([g for _, g in self.roads])
        self.authorities = {a["id"]: a for a in self.data["authorities"]}
        self.channels = {c["id"]: (a, c) for a in self.data["authorities"] for c in a["channels"]}

    def nearest_place(self, lat, lon):
        p = Point(lon, lat)
        near = [self.places[i] for i in self.place_tree.query(p.buffer(0.03))]
        if not near:
            return None
        props, g = min(near, key=lambda x: distance_m(lat, lon, x[1].y, x[1].x))
        return {**props, "distance_m": round(distance_m(lat, lon, g.y, g.x))}

    def city_neighbourhood_within(self, lat, lon, limit_m):
        near = (self.places[i] for i in self.place_tree.query(Point(lon, lat).buffer(0.03)))
        return any(p["place"] in ("suburb", "neighbourhood", "quarter") and distance_m(lat, lon, g.y, g.x) <= limit_m for p, g in near)

    def nearest_road(self, lat, lon, limit_m):
        p, best = Point(lon, lat), None
        for i in self.road_tree.query(p.buffer(limit_m / 90_000)):
            props, g = self.roads[i]
            q = nearest_points(p, g)[1]
            d = distance_m(lat, lon, q.y, q.x)
            if d <= limit_m and (best is None or d < best["distance_m"]):
                best = {**props, "distance_m": round(d, 1)}
        return best


@functools.lru_cache
def city(city_id=None) -> CityPack:
    return CityPack(city_id or settings.city)


class Nominatim:
    """Street names from OpenStreetMap's public geocoder: at most 1 request a second, cached, optional."""
    def __init__(self):
        self.lock, self.last, self.cache = threading.Lock(), 0.0, {}

    def reverse(self, lat, lon):
        key = (round(lat, 4), round(lon, 4))
        with self.lock:
            if key in self.cache:
                return self.cache[key]
            time.sleep(max(0, self.last + 1.05 - time.monotonic()))
            self.last = time.monotonic()
            try:
                r = httpx.get("https://nominatim.openstreetmap.org/reverse", timeout=4,
                              params={"lat": key[0], "lon": key[1], "format": "jsonv2", "zoom": 17, "accept-language": "en"},
                              headers={"User-Agent": "SpandaAI/0.1 (civic reporting pilot, Lucknow)"})
                r.raise_for_status()
                a = r.json().get("address", {})
            except (httpx.HTTPError, ValueError):
                return None
            out = {"road": a.get("road"), "locality": a.get("neighbourhood") or a.get("suburb") or a.get("village")}
            if len(self.cache) > 5000:
                self.cache.clear()
            self.cache[key] = out
            return out


nominatim = Nominatim()


def locate(lat, lon, accuracy=None, city_id=None):
    """Everything known about a point, with what is inferred kept apart from what is mapped."""
    pack = city(city_id)
    if not pack.district.contains(Point(lon, lat)):
        return {"in_area": False}
    place = pack.nearest_place(lat, lon)
    major = pack.nearest_road(lat, lon, 25 + min(accuracy or 0, 25))
    remote = nominatim.reverse(lat, lon) if settings.geocoder == "nominatim" else None
    urban = bool(place and place["place"] != "village" and pack.city_neighbourhood_within(lat, lon, 2000))
    locality = (remote or {}).get("locality") or (place or {}).get("name")
    same = place and locality == place["name"]
    return {
        "in_area": True, "city": pack.data["name_en"], "city_hi": pack.data["name_hi"],
        "locality_en": locality, "locality_hi": (place.get("name_hi") if same else None) or locality,
        "locality_basis": "geocoder" if (remote or {}).get("locality") else "nearest_mapped_place",
        "road": (remote or {}).get("road") or (major or {}).get("name"),
        "major_road": major,
        "municipal": "cantonment" if pack.cantonment and pack.cantonment.contains(Point(lon, lat)) else "likely" if urban else "uncertain",
        "ward": None, "ward_status": pack.data["boundary_status"]["ward"],
        "geocoder": "nominatim" if remote else "offline",
    }
