"""Score the classifier on folders of labelled photos: DIR/<label>/*.jpg.

Labels: garbage, pothole, manhole, water_leak, infrastructure, unknown. Even-numbered files form the
first half and odd-numbered files the second, to show how stable the result is.
"""
import collections, pathlib, resource, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from PIL import Image
from app import vision

OK = {"garbage": {"garbage"}, "pothole": {"road_damage"}, "manhole": {"drainage", "road_damage", "infrastructure"}, "water_leak": {"water_leak"},
      "infrastructure": {"infrastructure"}, "unknown": {None}}
res = {h: collections.defaultdict(collections.Counter) for h in ("first half", "second half")}
ms = []
for label in OK:
    for n, f in enumerate(sorted(p for d in sys.argv[1:] for p in pathlib.Path(d, label).glob("*.jpg"))):
        t = time.perf_counter()
        r = vision.classify(vision.embed(Image.open(f)))
        ms.append((time.perf_counter() - t) * 1000)
        c = res["second half" if n % 2 else "first half"][label]
        c["n"] += 1
        c[f"{'right' if r['category'] in OK[label] else 'missed' if r['category'] is None else 'wrong'}"] += 1
        c["clear_wrong"] += r["certainty"] == "clear" and r["category"] not in OK[label]
        c["clear"] += r["certainty"] == "clear"
for half, d in res.items():
    print(half)
    for label, c in d.items():
        print(f"  {label:15} n={c['n']:3} right={c['right']:3} unsure={c['missed']:3} wrong={c['wrong']:3} | shown as clear={c['clear']:3} of which wrong={c['clear_wrong']}")
    n = sum(c["n"] for c in d.values())
    print(f"  overall right {sum(c['right'] for c in d.values())}/{n}, wrong {sum(c['wrong'] for c in d.values())}/{n}")
print(f"median {sorted(ms)[len(ms)//2]:.0f} ms per photo, peak memory {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024:.0f} MB (Linux units)")
