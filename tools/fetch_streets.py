"""Download the OSM geometry of Benevento's blue-zone streets (query in overpass.ql)."""
import json, sys, time, urllib.parse, urllib.request

ENDPOINTS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
]
query = open("overpass.ql", encoding="utf-8").read()
data = urllib.parse.urlencode({"data": query}).encode()

for attempt in range(3):
    for ep in ENDPOINTS:
        try:
            req = urllib.request.Request(ep, data=data, headers={"User-Agent": "sosta-bn/1.0 (github.com/emilio2614/sosta-bn)"})
            with urllib.request.urlopen(req, timeout=120) as r:
                j = json.load(r)
            ways = [e for e in j.get("elements", []) if e.get("type") == "way" and e.get("geometry")]
            if len(ways) < 20:
                print(f"{ep}: only {len(ways)} ways, retrying", file=sys.stderr)
                continue
            out = {"generated": time.strftime("%Y-%m-%d"), "elements": [
                {"tags": {k: e["tags"][k] for k in ("name", "highway", "place", "amenity", "area") if k in e.get("tags", {})},
                 "geometry": [{"lat": round(p["lat"], 6), "lon": round(p["lon"], 6)} for p in e["geometry"]]}
                for e in ways]}
            with open("osm-streets.json", "w", encoding="utf-8") as f:
                json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
            print(f"OK from {ep}: {len(ways)} ways")
            sys.exit(0)
        except Exception as exc:
            print(f"{ep}: {exc}", file=sys.stderr)
    time.sleep(20)
sys.exit("All Overpass endpoints failed")
