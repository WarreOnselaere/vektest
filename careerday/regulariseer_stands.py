"""
Maakt van de uit de PDF afgelezen standposities (data/stands_2526_ruw.json) een nette,
uitzetbare set (data/stands.json). Regels (zoals op het plan van vorig jaar):
  * alle maten op 10 cm
  * wandstands exact 30 cm van de tentwand
  * stands in een stapel (eiland, zelfde kolom) staan 30 cm uit elkaar
  * stands naast elkaar in een rij en rug-aan-rug-paren sluiten aan (0 cm)
    (alleen waar vorig jaar al ± 30 cm tussen zat, blijft 30 cm)
Gebruik: python3 regulariseer_stands.py
"""
import json
from pathlib import Path

D = Path(__file__).resolve().parent / "data"
TENT = {"A": (22.0, 42.0), "B": (0.0, 20.0)}


def r1(v):
    return round(round(v * 10) / 10, 1)


RUW = {s["nr"]: s for s in json.loads((D / "stands_2526_ruw.json").read_text())}
S = {n: dict(s, x=r1(s["x"]), y=r1(s["y"])) for n, s in RUW.items()}


def ruwe_gap(a, b, as_, maat):
    return RUW[b["nr"]][as_] - (RUW[a["nr"]][as_] + RUW[a["nr"]][maat])


def ketens(as_, maat, dwars, dmaat, stapel_gap):
    """Zoek ketens van buren langs `as_` en zet de tussenruimte vast."""
    lijst = sorted(S.values(), key=lambda s: (s[dwars], s[as_]))
    for a in lijst:
        for b in lijst:
            if b is a or b[dmaat] != a[dmaat] or abs(RUW[b["nr"]][dwars] - RUW[a["nr"]][dwars]) > 0.2:
                continue
            g = ruwe_gap(a, b, as_, maat)
            if -0.2 < g < 0.5:
                nieuw = stapel_gap if g >= 0.2 else 0.0
                b[as_] = r1(a[as_] + a[maat] + nieuw)
                b[dwars] = a[dwars]


# 1) wandstands op 30 cm
for s in S.values():
    y0, y1 = TENT[s["tent"]]
    if RUW[s["nr"]]["y"] - y0 < 0.7:
        s["y"] = y0 + 0.3
    if y1 - (RUW[s["nr"]]["y"] + s["h"]) < 0.7:
        s["y"] = r1(y1 - 0.3 - s["h"])

# 2) stapels (langs y, stands van 3 m hoog) met 30 cm; rijen (langs x) aansluitend of 30 cm
for _ in range(3):
    ketens("y", "h", "x", "w", 0.3)
    ketens("x", "w", "y", "h", 0.3)

# 3) rug-aan-rug: kolompartners krijgen dezelfde y-lijnen als hun buur
for a in S.values():
    for b in S.values():
        if b is a or a["w"] != 2.0 or b["w"] != 2.0:
            continue
        if abs(b["x"] - (a["x"] + a["w"])) < 0.05 and abs(RUW[b["nr"]]["y"] - RUW[a["nr"]]["y"]) < 0.3:
            b["y"] = a["y"]

# 4) kleine correcties (max. 10 cm) zodat alle gangen tussen de eilanden 3,00 m zijn
for s in S.values():
    if s["x"] in (61.9, 63.9) and s["w"] == 2.0:          # kolommen 39-41/51-53, 106-108/94-96
        s["x"] = r1(s["x"] + 0.1)
    if s["nr"] in (73, 74):                                  # in lijn met kolom 70-72 / 75-77
        s["x"] = 78.5
    if s["nr"] in (36, 37, 38):                              # in lijn met 109-111
        s["x"] = r1(s["x"] + 0.1)
    if s["nr"] in (6, 7, 8):                                 # zelfde lijnen als kolom 12-14
        s["y"] = r1(s["y"] - 0.1)

# 5) indeling 26-27 (feedback 27/11): fastlane langs de tussengang in beide tenten,
#    koffiecorner op de plaats van stands 38 + 54 (tent 1) en 93 + 109 (tent 2)
VERVALLEN = [38, 54, 93, 109]
FASTLANE = 1.4                      # vrije breedte tussen tentwand en standrij
for n in VERVALLEN:
    S.pop(n, None)
for s in S.values():
    if s["tent"] == "A":
        if s["y"] in (22.3, 23.2):                     # rij langs de tussengang (tent 1)
            s["y"] = 22.0 + FASTLANE
        if s["x"] in (76.5, 78.5) and s["w"] == 2.0:   # kolom 57-59 / 70-73 schuift mee op
            s["y"] = r1(s["y"] + 0.5)
    else:
        if s["w"] == 3.0 and s["y"] + s["h"] > 18.5:   # rij langs de tussengang (tent 2)
            s["y"] = r1(20.0 - FASTLANE - s["h"])
        if s["x"] in (76.5, 78.5) and s["w"] == 2.0:   # kolom 74-77 / 85-87 schuift mee op
            s["y"] = r1(s["y"] - 0.5)

out = sorted(S.values(), key=lambda s: s["nr"])
(D / "stands.json").write_text(json.dumps(out, indent=1))
d = max(max(abs(RUW[s["nr"]]["x"] - s["x"]), abs(RUW[s["nr"]]["y"] - s["y"])) for s in out)
print(f"data/stands.json geschreven: {len(out)} stands (vervallen: {VERVALLEN}), "
      f"max. verschuiving t.o.v. plan 25-26: {d:.2f} m")
