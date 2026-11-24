#!/usr/bin/env python3
"""Build data/map.json: the outlines of Algeria's 48 provinces, ready for the page to colour in.

    python3 make_map.py

Downloads the province boundaries from geoBoundaries (open data, CC BY 4.0),
matches each one to the code Google Trends uses (DZ-01 to DZ-48), simplifies
the outlines and saves them as compact SVG paths. Run it once; outlines do not change.
"""
import difflib
import json
import math
import os
import re
import sys
import unicodedata
import urllib.request

API = "https://www.geoboundaries.org/api/current/gbOpen/DZA/ADM1/"
WIDTH = 640          # width of the drawing, in SVG units
TOLERANCE = 0.35     # how far, in those units, a simplified outline may stray from the original
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "map.json")

# Province numbers are the official wilaya numbers, which are also Google's codes (DZ-16 is Algiers).
PROVINCES = {
    1: ["Adrar"], 2: ["Chlef"], 3: ["Laghouat"], 4: ["Oum El Bouaghi"], 5: ["Batna"],
    6: ["Béjaïa", "Bgayet"], 7: ["Biskra"], 8: ["Béchar"], 9: ["Blida"], 10: ["Bouira"],
    11: ["Tamanrasset", "Tamanghasset", "Tamenghasset"], 12: ["Tébessa"], 13: ["Tlemcen"],
    14: ["Tiaret"], 15: ["Tizi Ouzou"], 16: ["Alger", "Algiers"], 17: ["Djelfa"], 18: ["Jijel"],
    19: ["Sétif"], 20: ["Saïda"], 21: ["Skikda"], 22: ["Sidi Bel Abbès"], 23: ["Annaba"],
    24: ["Guelma"], 25: ["Constantine"], 26: ["Médéa"], 27: ["Mostaganem"], 28: ["M'Sila"],
    29: ["Mascara"], 30: ["Ouargla"], 31: ["Oran"], 32: ["El Bayadh"], 33: ["Illizi"],
    34: ["Bordj Bou Arréridj"], 35: ["Boumerdès"], 36: ["El Tarf", "El Taref"], 37: ["Tindouf"],
    38: ["Tissemsilt"], 39: ["El Oued"], 40: ["Khenchela"], 41: ["Souk Ahras"],
    42: ["Tipaza", "Tipasa"], 43: ["Mila"], 44: ["Aïn Defla"], 45: ["Naâma"],
    46: ["Aïn Témouchent"], 47: ["Ghardaïa"], 48: ["Relizane", "Ghelizane"],
}
# Provinces created in 2019. Google still reports the 48 older ones, so each new
# province is drawn as part of the one it was split from.
SPLIT_FROM = {
    "Timimoun": 1, "Bordj Badji Mokhtar": 1, "Ouled Djellal": 7, "Béni Abbès": 8,
    "In Salah": 11, "In Guezzam": 11, "Touggourt": 30, "Djanet": 33,
    "El M'Ghair": 39, "El Meghaier": 39, "El Menia": 47, "El Meniaa": 47,
}


def plain(name):
    name = unicodedata.normalize("NFKD", name.lower())
    name = "".join(c for c in name if not unicodedata.combining(c))
    name = re.sub(r"\b(wilaya|province|de|d)\b", " ", re.sub(r"[^a-z0-9]+", " ", name))
    return "".join(name.split())


NAMES = {plain(n): number for number, names in PROVINCES.items() for n in names}
NAMES.update({plain(n): number for n, number in SPLIT_FROM.items()})


def province_number(properties):
    """(number, how) for one boundary: by its ISO code, its name, or the closest known name."""
    iso = re.match(r"^DZ-(\d\d)$", str(properties.get("shapeISO") or "").strip())
    if iso and 1 <= int(iso.group(1)) <= 48:
        return int(iso.group(1)), "code"
    key = plain(str(properties.get("shapeName") or ""))
    if key in NAMES:
        return NAMES[key], "name"
    close = difflib.get_close_matches(key, list(NAMES), n=1, cutoff=0.8)
    return (NAMES[close[0]], "close match to " + close[0]) if close else (None, "no match")


def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": "Algeria_Search_Trends map builder"})
    with urllib.request.urlopen(request, timeout=120) as response:
        return json.loads(response.read().decode("utf-8"))


def mercator(lon, lat):
    return math.radians(lon), -math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))


def simplify(points, tolerance):
    """Douglas-Peucker: drop points that sit within `tolerance` of the line through their neighbours."""
    if len(points) < 3:
        return points
    keep = [False] * len(points)
    keep[0] = keep[-1] = True
    stack = [(0, len(points) - 1)]
    while stack:
        a, b = stack.pop()
        (ax, ay), (bx, by) = points[a], points[b]
        dx, dy = bx - ax, by - ay
        length = math.hypot(dx, dy)
        worst, index = 0.0, None
        for i in range(a + 1, b):
            px, py = points[i]
            d = abs(dx * (ay - py) - dy * (ax - px)) / length if length else math.hypot(px - ax, py - ay)
            if d > worst:
                worst, index = d, i
        if index is not None and worst > tolerance:
            keep[index] = True
            stack += [(a, index), (index, b)]
    return [p for p, k in zip(points, keep) if k]


def area(ring):
    return abs(sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]))) / 2


def main():
    print("asking geoBoundaries where the Algeria province file is")
    meta = fetch(API)
    url = meta.get("simplifiedGeometryGeoJSON") or meta["gjDownloadURL"]
    print("downloading", url)
    features = fetch(url)["features"]
    print("%d boundaries (%s)" % (len(features), meta.get("boundarySource") or meta.get("boundarySource-1") or "source not stated"))

    shapes, unmatched = [], []                      # (number, [rings of (lon, lat)])
    for feature in features:
        number, how = province_number(feature.get("properties") or {})
        name = (feature.get("properties") or {}).get("shapeName")
        if number is None:
            unmatched.append(name)
            continue
        if how not in ("code", "name"):
            print("  %s -> %s (%s)" % (name, PROVINCES[number][0], how))
        geometry = feature["geometry"]
        polygons = geometry["coordinates"] if geometry["type"] == "MultiPolygon" else [geometry["coordinates"]]
        shapes.append((number, [ring for polygon in polygons for ring in polygon]))

    projected = [(n, [[mercator(p[0], p[1]) for p in ring] for ring in rings]) for n, rings in shapes]
    xs = [x for _, rings in projected for ring in rings for x, _ in ring]
    ys = [y for _, rings in projected for ring in rings for _, y in ring]
    scale = WIDTH / (max(xs) - min(xs))
    height = (max(ys) - min(ys)) * scale
    paths = {}
    for number, rings in projected:
        rings = [[((x - min(xs)) * scale, (y - min(ys)) * scale) for x, y in ring] for ring in rings]
        rings = [simplify(ring, TOLERANCE) for ring in rings]
        biggest = max(rings, key=area)
        for ring in rings:
            if ring is biggest or (len(ring) >= 4 and area(ring) >= 1.5):   # skip specks
                d = "M" + "L".join("%.1f %.1f" % p for p in ring) + "Z"
                paths["DZ-%02d" % number] = paths.get("DZ-%02d" % number, "") + d

    missing = ["%02d %s" % (n, PROVINCES[n][0]) for n in PROVINCES if "DZ-%02d" % n not in paths]
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump({"width": WIDTH, "height": round(height, 1),
                   "credit": "Province outlines: geoBoundaries (CC BY 4.0)",
                   "provinces": [{"code": code, "name": PROVINCES[int(code[3:])][0], "d": paths[code]}
                                 for code in sorted(paths)]}, f, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")
    print("wrote %s: %d of 48 provinces, %d kB" % (os.path.relpath(OUT), len(paths), os.path.getsize(OUT) // 1024))
    if unmatched:
        print("NOT MATCHED (tell Claude these names):", ", ".join(str(n) for n in unmatched))
    if missing:
        print("MISSING FROM THE MAP:", ", ".join(missing))
    print("RESULT: ok" if not unmatched and not missing else "RESULT: incomplete")


if __name__ == "__main__":
    main()
