"""Download the OSM geometry of Benevento's blue-zone streets.

Tries Overpass first (query in overpass.ql); if it is down, falls back to the
official OSM API (/api/0.6/map) over small tiles and filters the named ways
locally with the same regex.
"""
import json, re, sys, time, urllib.parse, urllib.request
import xml.etree.ElementTree as ET

UA = {"User-Agent": "sosta-bn/1.0 (github.com/emilio2614/sosta-bn)"}
query = open("overpass.ql", encoding="utf-8").read()
NAME_RE = re.compile(re.search(r'"name"~"([^"]+)"', query).group(1), re.I)
KEEP = ("name", "highway", "place", "amenity", "area")


def save(ways, source):
    out = {"generated": time.strftime("%Y-%m-%d"), "source": source, "elements": ways}
    with open("osm-streets.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print(f"OK from {source}: {len(ways)} ways")
    sys.exit(0)


def overpass():
    data = urllib.parse.urlencode({"data": query}).encode()
    for ep in ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter"]:
        try:
            req = urllib.request.Request(ep, data=data, headers=UA)
            with urllib.request.urlopen(req, timeout=120) as r:
                body = r.read()
            j = json.loads(body)
            ways = [{"tags": {k: e["tags"][k] for k in KEEP if k in e.get("tags", {})},
                     "geometry": [{"lat": round(p["lat"], 6), "lon": round(p["lon"], 6)} for p in e["geometry"]]}
                    for e in j.get("elements", []) if e.get("type") == "way" and e.get("geometry")]
            if len(ways) >= 20:
                save(ways, ep)
            print(f"{ep}: only {len(ways)} ways", file=sys.stderr)
        except Exception as exc:
            print(f"{ep}: {exc}", file=sys.stderr)


def osm_api():
    lat0, lat1, lon0, lon1 = 41.110, 41.150, 14.745, 14.815
    step = 0.01
    nodes, ways, allways = {}, {}, {}
    lat = lat0
    while lat < lat1:
        lon = lon0
        while lon < lon1:
            bbox = f"{lon:.3f},{lat:.3f},{min(lon + step, lon1):.3f},{min(lat + step, lat1):.3f}"
            url = f"https://api.openstreetmap.org/api/0.6/map?bbox={bbox}"
            for attempt in range(3):
                try:
                    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
                        root = ET.fromstring(r.read())
                    break
                except Exception as exc:
                    print(f"{bbox}: {exc}", file=sys.stderr)
                    time.sleep(5)
            else:
                sys.exit(f"OSM API failed on {bbox}")
            for n in root.iter("node"):
                nodes[n.get("id")] = (round(float(n.get("lat")), 6), round(float(n.get("lon")), 6))
            for w in root.iter("way"):
                tags = {t.get("k"): t.get("v") for t in w.iter("tag")}
                if tags.get("highway") or tags.get("amenity") == "parking":
                    allways[w.get("id")] = ({k: tags[k] for k in KEEP if k in tags}, [nd.get("ref") for nd in w.iter("nd")])
                if NAME_RE.search(tags.get("name", "")):
                    ways[w.get("id")] = ({k: tags[k] for k in KEEP if k in tags}, [nd.get("ref") for nd in w.iter("nd")])
            time.sleep(1)
            lon += step
        lat += step
    out = []
    for tags, refs in ways.values():
        geom = [{"lat": nodes[r][0], "lon": nodes[r][1]} for r in refs if r in nodes]
        if len(geom) >= 2:
            out.append({"tags": tags, "geometry": geom})
    roads = []
    for wid, (tags, refs) in allways.items():
        geom = [[nodes[r][0], nodes[r][1]] for r in refs if r in nodes]
        if len(geom) >= 2:
            roads.append({"id": int(wid), "tags": tags, "g": geom})
    with open("tools/osm-roads.json", "w", encoding="utf-8") as f:
        json.dump(roads, f, ensure_ascii=False, separators=(",", ":"))
    print(f"roads: {len(roads)}")
    if len(out) < 20:
        sys.exit(f"OSM API: only {len(out)} ways")
    save(out, "api.openstreetmap.org")


osm_api()
