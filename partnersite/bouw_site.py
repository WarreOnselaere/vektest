"""
Bouwt partnersite/index.html (+ artifact_preview.html) uit site_template.html en de
gedeelde data van de grondplannen:
  ../careerday/data/stands.json    standposities (zelfde als op de AutoCAD-plannen)
  ../careerday/data/indeling.json  zones, recruiter zone, groene loper, uitgangen
                                   (wordt geschreven door careerday/genereer_grondplannen.py)

Gebruik:  python3 bouw_site.py
"""
import json
import math
from collections import Counter
from pathlib import Path

HIER = Path(__file__).resolve().parent
DATA = HIER.parent / "careerday" / "data"
TENTEN = {"1": (22.0, 42.0), "2": (0.0, 20.0)}
TOL = 0.35


def overlap(a0, a1, b0, b1):
    return min(a1, b1) - max(a0, b0)


def afstand_punt_segment(px, py, a, b):
    (ax, ay), (bx, by) = a, b
    dx, dy = bx - ax, by - ay
    t = 0.0 if dx == dy == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    qx, qy = ax + t * dx, ay + t * dy
    return math.hypot(px - qx, py - qy), t


def route_info(s, loper, breedte):
    """Afstand van de stand tot de rand van de loper en positie in de route (m na de ingang)."""
    beste = (1e9, 0.0)
    cum = 0.0
    for a, b in zip(loper, loper[1:]):
        lg = math.hypot(b[0] - a[0], b[1] - a[1])
        # dichtste punt: bemonster de standrand
        for k in range(11):
            for px, py in ((s["x0"] + (s["x1"] - s["x0"]) * k / 10, s["y0"]),
                           (s["x0"] + (s["x1"] - s["x0"]) * k / 10, s["y1"]),
                           (s["x0"], s["y0"] + (s["y1"] - s["y0"]) * k / 10),
                           (s["x1"], s["y0"] + (s["y1"] - s["y0"]) * k / 10)):
                d, t = afstand_punt_segment(px, py, a, b)
                if d < beste[0]:
                    beste = (d, cum + t * lg)
        cum += lg
    rand = beste[0] - breedte / 2
    return rand, beste[1]


def verrijk(stands, indeling):
    loper, lb = indeling["loper"], indeling["loper_breedte"]
    for s in stands:
        s["tent"] = "1" if s["tent"] == "A" else "2"
        s["x0"], s["x1"], s["y0"], s["y1"] = s["x"], s["x"] + s["w"], s["y"], s["y"] + s["h"]
    for s in stands:
        x0, x1, y0, y1 = s["x0"], s["x1"], s["y0"], s["y1"]
        ty0, ty1 = TENTEN[s["tent"]]
        zijden = {"links": True, "rechts": True, "onder": True, "boven": True}
        # rug tegen de wand: buitenwand op 0,30 m, of rij langs de tussengang met de fastlane erachter (1,40 m)
        m_onder = 1.6 if s["tent"] == "1" else 0.8
        m_boven = 1.6 if s["tent"] == "2" else 0.8
        tegen_wand = y0 - ty0 < m_onder or ty1 - y1 < m_boven
        if y0 - ty0 < m_onder:
            zijden["onder"] = False
        if ty1 - y1 < m_boven:
            zijden["boven"] = False
        for o in stands:
            if o is s:
                continue
            if overlap(y0, y1, o["y0"], o["y1"]) > 0.5:
                if abs(o["x1"] - x0) < TOL:
                    zijden["links"] = False
                if abs(o["x0"] - x1) < TOL:
                    zijden["rechts"] = False
            if overlap(x0, x1, o["x0"], o["x1"]) > 0.5:
                if abs(o["y1"] - y0) < TOL:
                    zijden["onder"] = False
                if abs(o["y0"] - y1) < TOL:
                    zijden["boven"] = False
        n_open = sum(zijden.values())
        s["open"] = n_open
        s["soort"] = "Wandstand" if tegen_wand else ("Kopstand" if n_open >= 3 else "Eilandstand")
        rand, pos = route_info(s, loper, lb)
        s["aan_loper"] = 1 if rand <= 1.15 else 0   # voorkant grenst aan de gang met de loper
        s["route"] = int(round(pos / 5.0) * 5)
    return stands


def main():
    indeling = json.loads((DATA / "indeling.json").read_text())
    stands = verrijk(json.loads((DATA / "stands.json").read_text()), indeling)
    compact = [[s["nr"], round(s["x"], 2), round(s["y"], 2), s["w"], s["h"], s["tent"], s["soort"],
                s["open"], s["route"], s["aan_loper"]] for s in stands]
    tpl = (HIER / "site_template.html").read_text()
    html = (tpl.replace("/*__STANDEN__*/[]", json.dumps(compact, separators=(",", ":")))
               .replace("/*__INDELING__*/{}", json.dumps(indeling, separators=(",", ":")))
               .replace("__AANTAL__", str(len(stands))))
    kop = ('<!doctype html>\n<html lang="nl">\n<head>\n<meta charset="utf-8">\n'
           '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n')
    (HIER / "index.html").write_text(kop + html + "\n</html>\n")
    (HIER / "artifact_preview.html").write_text(html)
    print("index.html geschreven:", len(stands), "standen", dict(Counter(s["soort"] for s in stands)),
          )


if __name__ == "__main__":
    main()
