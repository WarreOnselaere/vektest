"""
Career Day 26-27 – grondplannen voor AutoCAD (DXF)
==================================================

Eén script maakt alle plannen, netjes op lagen, met 5 layouts (A1, schaal 1:150):

  01 Algemeen grondplan   – stands, zones, fastlanes, koffiecorners, doorgangen, hoofdmaten
  02 Elektriciteitsplan   – hoofdborden, paddenstoelen, kattekoppen, kabels per lengte
  03 Noodplan             – uitgangen, vluchtrichting (langs de gangen), blussers, EHBO
  04 Groene loper         – stroken met nummer en snijlengte, legvolgorde
  05 Uitzetplan stands    – hoekpunt en maten van elke stand + tabel

Coördinaten (alles in meter, modelruimte 1:1)
  X = afstand vanaf de kopgevel aan de INGANGSZIJDE (0 → 90 m)
  Y = dwars, 0 = buitenwand tent 2  |  tent 2: Y 0-20  |  tussengang: Y 20-22  |  tent 1: Y 22-42
  W = op de bouwplaats: afstand vanaf de BUITENWAND van de eigen tent
      (tent 1: W = 42 - Y, tent 2: W = Y)

Bronnen: grondplan Career Day 25-26 (stad Gent, 17/02/2026) → data/stands.json
(standposities geregulariseerd met regulariseer_stands.py, max. 16 cm verschil).

Gebruik:   python3 genereer_grondplannen.py
"""
from __future__ import annotations

import json
import math
from collections import Counter
from pathlib import Path

import ezdxf
from ezdxf import units
from ezdxf.enums import TextEntityAlignment as TA, MTextEntityAlignment as MA

OUT = Path(__file__).resolve().parent
DATUM = "27/11/2026"
REVISIE = "B – herwerkt"
EDITIE = "CAREER DAY 26–27"

# ---------------------------------------------------------------------------
# Afmetingen en indeling
# ---------------------------------------------------------------------------
L, B, GANG = 90.0, 20.0, 2.0
T2 = (0.0, 20.0)            # tent 2
T1 = (22.0, 42.0)           # tent 1
BT = 42.0
TENTEN = {"1": T1, "2": T2}
PAAL_STAP = 5.0

STANDEN_JSON = OUT / "data" / "stands.json"

# Zones: code, label, x0, y0, x1, y1, laag, loopbaar (voor evacuatie)
ZONES = [
    dict(code="INKOM", label="INKOM", r=(0.0, 22.0, 5.0, 42.0), laag="ALG-ONTHAAL", loop=True),
    dict(code="VEST1", label="VESTIAIRE", r=(5.0, 22.0, 14.0, 32.0), laag="ALG-ONTHAAL", loop=False),
    dict(code="VEST2", label="", r=(14.0, 22.0, 20.9, 25.5), laag="ALG-ONTHAAL", loop=False),
    dict(code="CVC", label="CV-CHECK", r=(5.0, 34.0, 11.0, 42.0), laag="ALG-ONTHAAL", loop=False),
    dict(code="LAN", label="LANYARDS", r=(16.0, 34.0, 23.0, 35.2), laag="ALG-ONTHAAL", loop=False),
    dict(code="GOOD", label="GOODIES", r=(26.6, 30.8, 28.2, 33.6), laag="ALG-ONTHAAL", loop=False),
    dict(code="EHBO", label="EHBO", r=(0.5, 27.0, 4.5, 31.0), laag="ALG-ONTHAAL", loop=False),
    dict(code="LB1", label="LOADING BAY", r=(86.5, 22.0, 90.0, 42.0), laag="ALG-LOGISTIEK", loop=True),
    dict(code="LOG", label="LOGISTIEKE ZONE", r=(0.0, 0.0, 10.0, 20.0), laag="ALG-LOGISTIEK", loop=True),
    dict(code="BAR", label="BAR", r=(10.5, 3.9, 13.5, 15.0), laag="ALG-CATERING", loop=False),
    dict(code="LB2", label="LOADING BAY", r=(14.2, 0.0, 17.7, 20.0), laag="ALG-LOGISTIEK", loop=True),
    dict(code="CVS", label="CV-SCREENING", r=(20.6, 15.6, 27.6, 18.6), laag="ALG-ZONES", loop=False),
    dict(code="PB", label="PHOTOBOOTH", r=(29.7, 15.6, 35.7, 18.6), laag="ALG-ZONES", loop=False),
    # --- partners en medewerkers (feedback 27/11)
    dict(code="KC1", label="KOFFIECORNER", r=(58.5, 23.4, 69.4, 25.4), laag="ALG-RECRUITER", loop=True),
    dict(code="KC2", label="KOFFIECORNER", r=(58.5, 16.6, 69.4, 18.6), laag="ALG-RECRUITER", loop=True),
    dict(code="LOUNGE", label="PARTNER LOUNGE", r=(19.0, 1.0, 30.5, 7.5), laag="ALG-RECRUITER", loop=True),
    dict(code="FL1", label="FASTLANE", r=(20.9, 22.0, 80.0, 23.4), laag="ALG-FASTLANE", loop=True),
    dict(code="FL2", label="FASTLANE", r=(17.7, 18.6, 80.0, 20.0), laag="ALG-FASTLANE", loop=True),
]

# Doorgangen tussen tent 1 en tent 2 (enkel aan de uiteinden): x0, x1, omschrijving
DOORGANGEN = [(0.5, 4.5, "west"), (80.0, 85.0, "oost: bezoekers + loper")]

# Groene loper: as (punten), 2,00 m breed; elke as ligt in het midden van de gang
LOPER_B = 2.0
LOPER = [(0, 39.5), (2.5, 39.5), (2.5, 33), (14.6, 33), (14.6, 37.3), (25, 37.3), (25, 26.9),
         (32.3, 26.9), (32.3, 37.75), (39.5, 37.75), (39.5, 26.9), (46.5, 26.9), (46.5, 37.75),
         (53.5, 37.75), (53.5, 27.3), (60.5, 27.3), (60.5, 37.75), (67.5, 37.75), (67.5, 26.9),
         (74.75, 26.9), (74.75, 38.0), (82.5, 38.0), (82.5, 4.0), (74.75, 4.0), (74.75, 15.1),
         (67.5, 15.1), (67.5, 4.25), (60.5, 4.25), (60.5, 14.7), (53.5, 14.7), (53.5, 4.25),
         (46.5, 4.25), (46.5, 15.1), (39, 15.1), (39, 9.5), (20, 9.5)]

# Uitgangen: code, wand (S = y 0, N = y 42, W = x 0, O = x 90), midden, breedte, naam
UITGANGEN = [
    ("IN", "W", 39.5, 3.0, "INGANG"),
    ("UIT", "W", 24.5, 3.0, "UITGANG"),
    ("UIT2", "S", 33.0, 3.0, "UITGANG 2"),
    ("NU1", "N", 28.0, 2.4, ""),
    ("NU2", "N", 57.5, 2.4, ""),
    ("NU3", "S", 57.0, 2.4, ""),
    ("NU4", "S", 82.5, 2.4, ""),
    ("NU5", "O", 32.0, 2.4, ""),
    ("NU6", "O", 10.0, 2.4, ""),
    ("NU7", "W", 10.0, 2.4, ""),
]

# Elektriciteit
HVBS = [("HVB-N", (50.0, 43.6)), ("HVB-Z", (50.0, -1.6)), ("HVB-W", (-2.0, 21.0)), ("HVB-M", (45.0, 21.0))]
HOOFDKABELS = [("HVB-W", "HVB-M")]
BRON = {"HVB-N": "ELEK+W plein (stad Gent)", "HVB-Z": "ELEK-doorsteek plein",
        "HVB-W": "ELEK-doorsteek kop tussengang", "HVB-M": "tussenbord, gevoed door HVB-W"}
KABEL_LAAG = {5: "ELEK-KABEL-05M", 10: "ELEK-KABEL-10M", 15: "ELEK-KABEL-15M", 40: "ELEK-KABEL-40M"}
KABEL_KLEUR = {5: "blauw", 10: "oranje", 15: "paars", 40: "rood"}
EXTRA_AANSLUITINGEN = [
    ("BAR 1", (11.0, 13.0)), ("BAR 2", (11.0, 6.0)), ("LOGISTIEK", (8.0, 18.0)),
    ("VESTIAIRE", (8.0, 24.0)), ("CV-CHECK", (8.0, 36.0)), ("LANYARDS", (19.5, 34.6)),
    ("GOODIES", (27.4, 31.2)), ("CV-SCREENING", (24.0, 16.1)), ("PHOTOBOOTH", (32.7, 16.1)),
    ("INKOM / TV", (0.4, 35.5)), ("EHBO", (1.0, 30.4)),
    ("KOFFIECORNER 1", (64.0, 25.0)), ("KOFFIECORNER 2", (64.0, 17.0)),
    ("LOUNGE 1", (21.0, 1.3)), ("LOUNGE 2", (29.0, 1.3)),
    ("HEAT Z1", (39.45, -0.6)), ("HEAT Z2", (71.05, -0.6)), ("HEAT N1", (71.05, 42.6)),
    ("HEAT N2", (17.15, 42.6)),
]
HEAT_UNITS = [(37.7, -3.45), (69.3, -3.45), (69.3, 42.1), (15.4, 42.1)]

# ---------------------------------------------------------------------------
# Lagen: naam -> (kleur ACI, linetype, lijndikte [1/100 mm], omschrijving, plot)
# ---------------------------------------------------------------------------
LAGEN = {
    "BASIS-TENT":              (7,   "Continuous", 50, "Tentwanden (openingen in de tussengang uitgespaard)", True),
    "BASIS-TENT-DOORGANG":     (3,   "Continuous", 18, "Doorgangen in de tussengang (tekst + maat)", True),
    "BASIS-TENT-PALEN":        (7,   "Continuous", 35, "Staanders tentstructuur (h.o.h. 5 m, indicatief)", True),
    "BASIS-STRAMIEN":          (9,   "CENTER",     13, "Stramienassen (elke 5 m)", True),
    "BASIS-STRAMIEN-TEKST":    (9,   "Continuous", 18, "Stramienbollen en -nummers", True),
    "BASIS-OMGEVING":          (8,   "Continuous", 18, "Omgeving plein (indicatief)", True),
    "BASIS-OMGEVING-TEKST":    (8,   "Continuous", 18, "Tekst omgeving en tentbenaming", True),
    "ALG-STANDS":              (5,   "Continuous", 35, "Standcontouren 2 x 3 m", True),
    "ALG-STANDS-ARCERING":     (151, "Continuous", 0,  "Vulling stands", True),
    "ALG-STANDNUMMERS":        (7,   "Continuous", 18, "Standnummers (1-128, 38/54/93/109 vervallen)", True),
    "ALG-ONTHAAL":             (132,  "Continuous", 35, "Inkom, vestiaire, CV-check, lanyards, goodies, EHBO", True),
    "ALG-CATERING":            (30,  "Continuous", 35, "Bar", True),
    "ALG-ZONES":               (170,  "Continuous", 25, "CV-screening, photobooth", True),
    "ALG-RECRUITER":           (32,  "Continuous", 35, "Koffiecorners en partner lounge (enkel partners)", True),
    "ALG-FASTLANE":            (1,   "DASHED",     35, "Fastlane partners en medewerkers (1,40 m, langs de tussengang)", True),
    "ALG-LOGISTIEK":           (8,   "Continuous", 25, "Logistieke zone, loading bays, heat-units", True),
    "ALG-SANITAIR":            (4,   "Continuous", 35, "Toiletten", True),
    "ALG-ZONES-TEKST":         (7,   "Continuous", 25, "Benaming en afmetingen zones", True),
    "ALG-INGANGEN-TEKST":      (3,   "Continuous", 25, "Benaming ingang / uitgangen (algemeen plan)", True),
    "ALG-MAATVOERING":         (7,   "Continuous", 18, "Hoofdmaten", True),
    "ELEK-HOOFDVOEDING":       (1,   "Continuous", 50, "Hoofdverdeelborden 125 A + hoofdkabel", True),
    "ELEK-PADDENSTOELEN":      (1,   "Continuous", 35, "Paddenstoelen 32 A (P1 ...)", True),
    "ELEK-KATTEKOPPEN":        (7,   "Continuous", 25, "Kattekoppen: 2 stopcontacten per stand / verbruiker", True),
    "ELEK-KABEL-05M":          (5,   "Continuous", 25, "Kabels 5 m (blauw)", True),
    "ELEK-KABEL-10M":          (30,  "Continuous", 25, "Kabels 10 m (oranje)", True),
    "ELEK-KABEL-15M":          (6,   "Continuous", 25, "Kabels 15 m (paars)", True),
    "ELEK-KABEL-40M":          (1,   "Continuous", 35, "Kabels 40 m (rood)", True),
    "ELEK-KABELLENGTE":        (7,   "Continuous", 13, "Kabellengte per stand (tekst in de stand)", True),
    "ELEK-KABELBRUGGEN":       (8,   "Continuous", 25, "Kabelbruggen over looppaden", True),
    "ELEK-VERLICHTING":        (40,  "Continuous", 18, "Verlichtingsarmaturen tent (bovengronds)", True),
    "ELEK-TEKST":              (7,   "Continuous", 18, "Benaming borden en paddenstoelen", True),
    "LOPER-GROENE-LOPER":      (94,  "Continuous", 0,  "Groene loper 2,00 m (vulling)", True),
    "LOPER-RAND":              (3,   "Continuous", 25, "Groene loper: stroken (contour + naden)", True),
    "LOPER-AS":                (3,   "DASHDOT",    13, "As van de groene loper (midden van de gang)", True),
    "LOPER-STROKEN":           (7,   "Continuous", 18, "Stroknummer en snijlengte", True),
    "LOPER-TEKST":             (3,   "Continuous", 18, "Start, einde en looprichting", True),
    "NOOD-UITGANGEN":          (3,   "Continuous", 50, "Uitgangen en nooduitgangen", True),
    "NOOD-VLUCHTWEGEN":        (3,   "Continuous", 35, "Vluchtrichting (langs de gangen)", True),
    "NOOD-NOODVERLICHTING":    (94,  "Continuous", 25, "Nood- en evacuatieverlichting", True),
    "NOOD-BLUSMIDDELEN":       (1,   "Continuous", 25, "Brandblussers en blusdeken", True),
    "NOOD-EHBO":               (3,   "Continuous", 35, "EHBO-post en AED", True),
    "NOOD-VERZAMELPLAATS":     (3,   "Continuous", 35, "Verzamelplaats", True),
    "NOOD-HULPDIENSTEN":       (1,   "DASHED",     35, "Toegang hulpdiensten", True),
    "NOOD-HOOFDSCHAKELAAR":    (1,   "Continuous", 35, "Hoofdschakelaar elektriciteit", True),
    "NOOD-TEKST":              (7,   "Continuous", 18, "Tekst noodplan", True),
    "UITZET-HOEKPUNT":         (1,   "Continuous", 25, "Uitzethoek per stand (rode stip)", True),
    "UITZET-MATEN":            (1,   "Continuous", 13, "Uitzetmaten per stand (X / W)", True),
    "UITZET-MAATLAT":          (7,   "Continuous", 18, "Maatlat langs de buitenwanden en kopgevel", True),
    "KADER-TITELBLOK":         (7,   "Continuous", 35, "Kader en titelblok", True),
    "KADER-LEGENDE":           (7,   "Continuous", 18, "Legende, notities, tabellen", True),
    "KADER-VIEWPORT":          (8,   "Continuous", 13, "Viewportkaders (niet plotten)", False),
}
GROEPEN = {g: [n for n in LAGEN if n.startswith(g + "-")]
           for g in ("BASIS", "ALG", "ELEK", "LOPER", "NOOD", "UITZET")}
TXT = "ARIAL"


# ---------------------------------------------------------------------------
# Hulpfuncties
# ---------------------------------------------------------------------------
def m(v):
    """Maat in meter met decimale komma: 34,0 / 26,35."""
    s = f"{v:.2f}"
    if s.endswith("0"):
        s = s[:-1]
    return s.replace(".", ",")


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def add_rect(sp, x0, y0, x1, y1, layer, **attr):
    return sp.add_lwpolyline(rect(x0, y0, x1, y1), close=True, dxfattribs={"layer": layer, **attr})


def add_fill(sp, pts, layer, color=256, transparency=None, pattern=None, scale=1.0):
    h = sp.add_hatch(color=color, dxfattribs={"layer": layer})
    h.paths.add_polyline_path(pts, is_closed=True)
    if pattern:
        h.set_pattern_fill(pattern, scale=scale)
    if transparency is not None:
        h.transparency = transparency
    return h


def add_txt(sp, text, pos, h, layer, align=TA.MIDDLE_CENTER, rot=0.0, color=256):
    t = sp.add_text(text, height=h, rotation=rot,
                    dxfattribs={"layer": layer, "style": TXT, "color": color})
    t.set_placement(pos, align=align)
    return t


def add_mtxt(sp, text, pos, h, width, layer, attach=MA.TOP_LEFT):
    mt = sp.add_mtext(text, dxfattribs={"layer": layer, "style": TXT, "char_height": h, "width": width})
    mt.set_location(pos, attachment_point=attach)
    return mt


def ins(sp, block, pos, layer, rot=0.0, scale=1.0, xs=None, ys=None):
    return sp.add_blockref(block, pos, dxfattribs={
        "layer": layer, "rotation": rot, "xscale": xs or scale, "yscale": ys or scale})


def dim(sp, base, p1, p2, angle, layer):
    d = sp.add_linear_dim(base=base, p1=p1, p2=p2, angle=angle, dimstyle="CAREERDAY",
                          dxfattribs={"layer": layer})
    d.render()


def tent_van(y):
    return "1" if y > 21 else "2"


def wandafstand(y, tent):
    return BT - y if tent == "1" else y


def afstand_rect(a, b):
    """Kleinste afstand tussen twee rechthoeken (x0, y0, x1, y1); 0 bij overlap."""
    dx = max(b[0] - a[2], a[0] - b[2], 0.0)
    dy = max(b[1] - a[3], a[1] - b[3], 0.0)
    return math.hypot(dx, dy)


def overlap(a, b, tol=0.005):
    return min(a[2], b[2]) - max(a[0], b[0]) > tol and min(a[3], b[3]) - max(a[1], b[1]) > tol


_STANDS = []


def stands():
    if not _STANDS:
        for s in json.loads(STANDEN_JSON.read_text()):
            _STANDS.append(dict(nr=s["nr"], code=str(s["nr"]), x0=s["x"], y0=s["y"],
                                x1=round(s["x"] + s["w"], 2), y1=round(s["y"] + s["h"], 2),
                                tent="1" if s["tent"] == "A" else "2"))
    return _STANDS


def srect(s):
    return (s["x0"], s["y0"], s["x1"], s["y1"])


# ---------------------------------------------------------------------------
# Groene loper: stroken (zonder overlap, stuiknaad in de hoeken)
# ---------------------------------------------------------------------------
def loper_stroken():
    """Strook i loopt van net voorbij hoek i tot en met hoek i+1 (de inkomende strook dekt
    het hoekvierkant van 2 x 2 m). Eerste en laatste strook stoppen vlak op begin/eindpunt."""
    h = LOPER_B / 2
    n = len(LOPER) - 1
    res = []
    for i in range(n):
        (xa, ya), (xb, yb) = LOPER[i], LOPER[i + 1]
        lc = math.hypot(xb - xa, yb - ya)
        dx, dy = (xb - xa) / lc, (yb - ya) / lc
        sx, sy = (xa + dx * h, ya + dy * h) if i > 0 else (xa, ya)
        ex, ey = (xb + dx * h, yb + dy * h) if i < n - 1 else (xb, yb)
        if abs(dx) > 0.5:
            r = (min(sx, ex), ya - h, max(sx, ex), ya + h)
        else:
            r = (xa - h, min(sy, ey), xa + h, max(sy, ey))
        lengte = math.hypot(ex - sx, ey - sy)
        res.append(dict(nr=i + 1, r=tuple(round(v, 3) for v in r), lengte=lengte, as_lengte=lc,
                        langs=abs(dx) > 0.5, van=(sx, sy), naar=(ex, ey), hoek=math.degrees(math.atan2(dy, dx))))
    return res


def loper_lengte():
    return sum(s["lengte"] for s in loper_stroken())


# ---------------------------------------------------------------------------
# Document, lagen, blokken
# ---------------------------------------------------------------------------
def nieuw_document():
    doc = ezdxf.new("R2018", setup=True)
    doc.units = units.M
    doc.header["$INSUNITS"] = 6
    doc.header["$MEASUREMENT"] = 1
    doc.header["$LUNITS"] = 2
    doc.header["$LUPREC"] = 2
    doc.header["$LTSCALE"] = 1.5       # streepjes ± 0,75 m = 5 mm op papier (1:150)
    doc.header["$PSLTSCALE"] = 0
    doc.header["$LWDISPLAY"] = 1
    if TXT not in doc.styles:
        doc.styles.add(TXT, font="arial.ttf")
    for naam, (kleur, lt, lw, oms, plot) in LAGEN.items():
        laag = doc.layers.add(naam, color=kleur, linetype=lt, lineweight=lw if lw else -3)
        laag.description = oms
        if not plot:
            laag.dxf.plot = 0
    doc.dimstyles.new("CAREERDAY", dxfattribs={
        "dimtxt": 0.42, "dimasz": 0.3, "dimexe": 0.25, "dimexo": 0.2, "dimgap": 0.1,
        "dimdec": 2, "dimdsep": ord(","), "dimtad": 1, "dimtxsty": TXT, "dimblk": "ARCHTICK",
        "dimclrd": 256, "dimclre": 256, "dimclrt": 256, "dimzin": 8, "dimpost": "<> m"})
    maak_blokken(doc)
    return doc


def maak_blokken(doc):
    b = doc.blocks
    blk = b.new("PAAL")
    blk.add_lwpolyline(rect(-0.125, -0.125, 0.125, 0.125), close=True)
    add_fill(blk, rect(-0.125, -0.125, 0.125, 0.125), "0")

    blk = b.new("STRAMIENBOL")
    blk.add_circle((0, 0), 0.8)

    blk = b.new("HOOFDVERDEELBORD")
    blk.add_lwpolyline(rect(-0.75, -0.4, 0.75, 0.4), close=True)
    add_fill(blk, rect(-0.75, -0.4, 0.75, 0.4), "0")

    blk = b.new("PADDENSTOEL")                       # koepel op voet
    blk.add_circle((0, 0), 0.55)
    add_fill(blk, [(-0.4, 0.0), (-0.28, 0.28), (0.0, 0.4), (0.28, 0.28), (0.4, 0.0)], "0")
    blk.add_lwpolyline(rect(-0.12, -0.38, 0.12, 0.0), close=True)
    add_fill(blk, rect(-0.12, -0.38, 0.12, 0.0), "0")

    blk = b.new("KATTEKOP")                          # blokje met 2 stopcontacten
    blk.add_lwpolyline(rect(-0.4, -0.18, 0.4, 0.18), close=True)
    for dx in (-0.2, 0.2):
        blk.add_circle((dx, 0), 0.12)
        add_fill(blk, rect(dx - 0.04, -0.04, dx + 0.04, 0.04), "0")

    blk = b.new("ARMATUUR")
    blk.add_circle((0, 0), 0.4)
    r = 0.4 / math.sqrt(2)
    blk.add_line((-r, -r), (r, r))
    blk.add_line((-r, r), (r, -r))

    blk = b.new("KABELBRUG")                          # 0,7 x 1 m, in y geschaald
    blk.add_lwpolyline(rect(-0.35, -0.5, 0.35, 0.5), close=True)
    blk.add_line((-0.12, -0.5), (-0.12, 0.5))
    blk.add_line((0.12, -0.5), (0.12, 0.5))

    blk = b.new("NOODUITGANG")                        # groen vak met pijl naar +x
    blk.add_lwpolyline(rect(-0.8, -0.4, 0.8, 0.4), close=True)
    add_fill(blk, rect(-0.8, -0.4, 0.8, 0.4), "0")
    add_fill(blk, [(-0.55, -0.08), (0.15, -0.08), (0.15, -0.25), (0.6, 0.0),
                   (0.15, 0.25), (0.15, 0.08), (-0.55, 0.08)], "0", color=7)

    blk = b.new("PIJL")                               # 3 m, wijst naar +x
    pts = [(-1.5, -0.15), (0.6, -0.15), (0.6, -0.45), (1.5, 0.0), (0.6, 0.45), (0.6, 0.15), (-1.5, 0.15)]
    blk.add_lwpolyline(pts, close=True)
    add_fill(blk, pts, "0")

    blk = b.new("NOODVERLICHTING")
    blk.add_lwpolyline(rect(-0.35, -0.2, 0.35, 0.2), close=True)
    blk.add_line((-0.35, -0.2), (0.35, 0.2))
    blk.add_line((-0.35, 0.2), (0.35, -0.2))
    blk.add_circle((0, 0), 0.08)

    blk = b.new("BLUSSER")
    blk.add_circle((0, 0), 0.35)
    h = blk.add_hatch(color=256)
    h.paths.add_edge_path().add_arc((0, 0), 0.35, 0, 360)
    blk.add_lwpolyline(rect(-0.07, 0.35, 0.07, 0.6), close=True)

    blk = b.new("BLUSDEKEN")
    blk.add_lwpolyline(rect(-0.35, -0.35, 0.35, 0.35), close=True)
    blk.add_line((-0.35, -0.35), (0.35, 0.35))
    blk.add_line((-0.35, 0.35), (0.35, -0.35))

    blk = b.new("EHBO")
    blk.add_lwpolyline(rect(-0.5, -0.5, 0.5, 0.5), close=True)
    add_fill(blk, rect(-0.5, -0.5, 0.5, 0.5), "0")
    add_fill(blk, [(-0.12, -0.35), (0.12, -0.35), (0.12, -0.12), (0.35, -0.12), (0.35, 0.12),
                   (0.12, 0.12), (0.12, 0.35), (-0.12, 0.35), (-0.12, 0.12), (-0.35, 0.12),
                   (-0.35, -0.12), (-0.12, -0.12)], "0", color=7)

    blk = b.new("AED")
    blk.add_lwpolyline(rect(-0.5, -0.5, 0.5, 0.5), close=True)
    add_fill(blk, rect(-0.5, -0.5, 0.5, 0.5), "0")
    add_fill(blk, [(0, -0.33), (-0.33, 0.02), (-0.3, 0.25), (-0.14, 0.32), (0, 0.2),
                   (0.14, 0.32), (0.3, 0.25), (0.33, 0.02)], "0", color=7)

    blk = b.new("VERZAMELPLAATS")
    blk.add_lwpolyline(rect(-1.5, -1.5, 1.5, 1.5), close=True)
    for ang in (0, 90, 180, 270):
        a = math.radians(ang)
        tri = [(p[0] * math.cos(a) - p[1] * math.sin(a), p[0] * math.sin(a) + p[1] * math.cos(a))
               for p in [(1.35, 0.0), (0.85, 0.3), (0.85, -0.3)]]
        add_fill(blk, tri, "0")
    for dx, dy in [(-0.3, -0.3), (0.3, -0.3), (-0.3, 0.3), (0.3, 0.3)]:
        blk.add_circle((dx, dy), 0.12)

    blk = b.new("NOODSTOP")
    blk.add_circle((0, 0), 0.45)
    add_fill(blk, rect(-0.15, -0.3, 0.15, 0.3), "0")

    blk = b.new("KOFFIE")                             # kopje (koffiecorner)
    blk.add_lwpolyline([(-0.35, 0.25), (-0.28, -0.25), (0.28, -0.25), (0.35, 0.25)], close=True)
    blk.add_arc((0.42, 0.02), 0.14, -90, 90)
    blk.add_line((-0.45, -0.32), (0.45, -0.32))

    blk = b.new("UITZETHOEK")                         # rode stip met kruis
    blk.add_circle((0, 0), 0.16)
    h = blk.add_hatch(color=256)
    h.paths.add_edge_path().add_arc((0, 0), 0.16, 0, 360)

    blk = b.new("NOORDPIJL")                          # papierruimte (mm)
    blk.add_circle((0, 0), 8)
    add_fill(blk, [(0, 7), (-3.2, -5), (0, -2.4)], "0")
    blk.add_lwpolyline([(0, 7), (3.2, -5), (0, -2.4)], close=True)
    blk.add_text("N", height=4, dxfattribs={"style": TXT}).set_placement((0, 11), align=TA.MIDDLE_CENTER)


# ---------------------------------------------------------------------------
# Basis: tenten met doorgangen, palen, stramien, omgeving
# ---------------------------------------------------------------------------
def teken_basis(msp):
    lay = "BASIS-TENT"
    # buitenwanden en kopgevels
    for (y_buiten, y_binnen) in ((T1[1], T1[0]), (T2[0], T2[1])):
        msp.add_lwpolyline([(0, y_binnen), (0, y_buiten), (L, y_buiten), (L, y_binnen)],
                           dxfattribs={"layer": lay})
        # wand aan de tussengang, met openingen
        x = 0.0
        for x0, x1, _o in sorted(DOORGANGEN):
            msp.add_line((x, y_binnen), (x0, y_binnen), dxfattribs={"layer": lay})
            x = x1
        msp.add_line((x, y_binnen), (L, y_binnen), dxfattribs={"layer": lay})
    for x0, x1, oms in DOORGANGEN:
        add_fill(msp, rect(x0, T2[1], x1, T1[0]), "BASIS-TENT-DOORGANG", transparency=0.75)
        if x0 >= 80:      # bezoekersdoorgang: loper ligt in het midden, tekst ernaast
            add_txt(msp, f"doorgang {m(x1 - x0)} m", (x1 + 0.4, 21.0), 0.34, "BASIS-TENT-DOORGANG", align=TA.MIDDLE_LEFT)
        else:
            add_txt(msp, f"doorgang {m(x1 - x0)} m", ((x0 + x1) / 2, 21.0), 0.34, "BASIS-TENT-DOORGANG")
    add_txt(msp, "TUSSENGANG 2,00 m  –  gesloten, enkel doorgang aan de uiteinden", (62.0, 21.0), 0.42,
            "BASIS-OMGEVING-TEKST")
    add_txt(msp, "TENT 1   20 x 90 m   (stands 1–73)", (20.0, BT + 1.3), 0.7,
            "BASIS-OMGEVING-TEKST", align=TA.MIDDLE_LEFT)
    add_txt(msp, "TENT 2   20 x 90 m   (stands 74–128)", (1.0, -1.3), 0.7,
            "BASIS-OMGEVING-TEKST", align=TA.MIDDLE_LEFT)

    for i in range(int(L / PAAL_STAP) + 1):
        for y in (T2[0], T2[1], T1[0], T1[1]):
            ins(msp, "PAAL", (i * PAAL_STAP, y), "BASIS-TENT-PALEN")
    for x in (0.0, L):
        for y in (B / 2, T1[0] + B / 2):
            ins(msp, "PAAL", (x, y), "BASIS-TENT-PALEN")

    for i in range(int(L / PAAL_STAP) + 1):
        x = i * PAAL_STAP
        msp.add_line((x, -7.2), (x, BT + 0.5), dxfattribs={"layer": "BASIS-STRAMIEN"})
        ins(msp, "STRAMIENBOL", (x, -8.0), "BASIS-STRAMIEN-TEKST")
        add_txt(msp, str(i + 1), (x, -8.0), 0.6, "BASIS-STRAMIEN-TEKST")
    for y, lbl, xb in ((T2[0], "A", -8.2), (T2[1], "B", -9.9), (T1[0], "C", -8.2), (T1[1], "D", -8.2)):
        msp.add_line((xb + 0.8, y), (L + 0.5, y), dxfattribs={"layer": "BASIS-STRAMIEN"})
        ins(msp, "STRAMIENBOL", (xb, y), "BASIS-STRAMIEN-TEKST")
        add_txt(msp, lbl, (xb, y), 0.6, "BASIS-STRAMIEN-TEKST")

    add_txt(msp, "SINT-PIETERSPLEIN, GENT  –  omgeving indicatief", (-14.5, 51.2), 0.6,
            "BASIS-OMGEVING-TEKST", align=TA.MIDDLE_LEFT)
    add_txt(msp, "← plein met bomen (ingangszijde)", (-14.5, 30.0), 0.5,
            "BASIS-OMGEVING-TEKST", align=TA.MIDDLE_LEFT)


# ---------------------------------------------------------------------------
# 01 Algemeen grondplan
# ---------------------------------------------------------------------------
def teken_algemeen(msp):
    for z in ZONES:
        x0, y0, x1, y1 = z["r"]
        add_rect(msp, x0, y0, x1, y1, z["laag"])
        if z["laag"] in ("ALG-ZONES", "ALG-LOGISTIEK") or z["code"] == "CVC":
            add_fill(msp, rect(x0, y0, x1, y1), z["laag"], pattern="ANSI31", scale=0.06, transparency=0.7)
        if z["laag"] == "ALG-RECRUITER":
            add_fill(msp, rect(x0, y0, x1, y1), z["laag"], transparency=0.8)
        if not z["label"]:
            continue
        br, ho = x1 - x0, y1 - y0
        rot = 90 if ho > br * 1.6 and br < 5 else 0
        hgt = 0.5 if min(br, ho) > 2.5 else 0.38
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        maat = f"{m(br)} x {m(ho)} m"
        if z["code"] in ("KC1", "KC2"):
            add_txt(msp, "KOFFIECORNER partners", (cx - 0.6, cy + 0.3), 0.42, "ALG-ZONES-TEKST")
            add_txt(msp, maat + "  –  aan de fastlane", (cx - 0.6, cy - 0.4), 0.28, "ALG-ZONES-TEKST")
            ins(msp, "KOFFIE", (x1 - 0.7, cy), "ALG-RECRUITER")
            continue
        if z["code"] in ("FL1", "FL2"):
            add_fill(msp, rect(x0, y0, x1, y1), z["laag"], transparency=0.85)
            for xt in (x0 + 9.0, x0 + 38.0, x1 - 8.0):
                add_txt(msp, "FASTLANE partners & medewerkers – 1,40 m", (xt, cy), 0.36, "ALG-ZONES-TEKST")
            continue
        if z["code"] == "INKOM":
            add_txt(msp, "INKOM", (2.5, 41.25), 0.45, "ALG-INGANGEN-TEKST")
            continue
        if z["code"] == "VEST1":
            maat = "L-vorm 9,0 x 10,0 m + 6,9 x 3,5 m"
        dx, dy = (0, 0.32) if rot == 0 else (-0.32, 0)
        add_txt(msp, z["label"], (cx + dx, cy + dy), hgt, "ALG-ZONES-TEKST", rot=rot)
        add_txt(msp, maat, (cx - dx * 1.6, cy - dy * 1.6), 0.28, "ALG-ZONES-TEKST", rot=rot)

    for s in stands():
        add_fill(msp, rect(*srect(s)), "ALG-STANDS-ARCERING", transparency=0.6)
        add_rect(msp, *srect(s), "ALG-STANDS")
        add_txt(msp, s["code"], ((s["x0"] + s["x1"]) / 2, (s["y0"] + s["y1"]) / 2), 0.55, "ALG-STANDNUMMERS")

    add_rect(msp, 78.4, 46.0, 86.4, 49.0, "ALG-SANITAIR")
    add_txt(msp, "TOILETTEN", (82.4, 47.8), 0.5, "ALG-SANITAIR")
    add_txt(msp, "8,0 x 3,0 m", (82.4, 47.0), 0.3, "ALG-SANITAIR")
    for x, y in HEAT_UNITS:
        add_rect(msp, x, y, x + 3.5, y + 3.35, "ALG-LOGISTIEK")
        add_txt(msp, "HEAT", (x + 1.75, y + 1.67), 0.4, "ALG-ZONES-TEKST")
    add_txt(msp, "INGANG", (-1.0, 39.5), 0.55, "ALG-INGANGEN-TEKST", rot=90)
    add_txt(msp, "UITGANG", (-1.0, 24.5), 0.55, "ALG-INGANGEN-TEKST", rot=90)
    add_txt(msp, "UITGANG 2", (33.0, -0.6), 0.45, "ALG-INGANGEN-TEKST")

    lay = "ALG-MAATVOERING"
    dim(msp, (0, -3.0), (0, 0), (L, 0), 0, lay)
    dim(msp, (L + 5.2, 0), (L, 0), (L, BT), 90, lay)
    for a, b_ in ((T2[0], T2[1]), (T2[1], T1[0]), (T1[0], T1[1])):
        dim(msp, (L + 3.2, 0), (L, a), (L, b_), 90, lay)


# ---------------------------------------------------------------------------
# 02 Elektriciteitsplan (routering in elek_routing.py)
# ---------------------------------------------------------------------------
_ONTWERP = {}


def kattekop_pos(s):
    """Kattekop tegen de rug van de stand: de kant die tegen een buur of de wand staat."""
    ty0, ty1 = TENTEN[s["tent"]]
    x0, y0, x1, y1 = srect(s)
    tol = 0.35
    kanten = {}
    for o in stands():
        if o is s:
            continue
        if min(y1, o["y1"]) - max(y0, o["y0"]) > 0.5:
            if abs(o["x1"] - x0) < tol: kanten["W"] = 1
            if abs(o["x0"] - x1) < tol: kanten["O"] = 1
        if min(x1, o["x1"]) - max(x0, o["x0"]) > 0.5:
            if abs(o["y1"] - y0) < tol: kanten["Z"] = 1
            if abs(o["y0"] - y1) < tol: kanten["N"] = 1
    if y0 - ty0 < 0.8: kanten["Z"] = 2
    if ty1 - y1 < 0.8: kanten["N"] = 2
    if x1 > 86.0: kanten["O"] = 2
    k = (sorted(kanten, key=lambda k: -kanten[k]) or ["N" if (y0 + y1) / 2 > (ty0 + ty1) / 2 else "Z"])[0]
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    return {"W": ((x0 + 0.35, cy), 90), "O": ((x1 - 0.35, cy), -90),
            "Z": ((cx, y0 + 0.35), 0), "N": ((cx, y1 - 0.35), 180)}[k]


def deurzones():
    """Geen kabels in of voor een deur: 1 m binnen en 2 m buiten, 0,3 m breder dan de deur."""
    res = []
    for code, wand, mid, br, _n in UITGANGEN:
        a, b_ = mid - br / 2 - 0.3, mid + br / 2 + 0.3
        res.append({"S": (a, -2.0, b_, 1.0), "N": (a, BT - 1.0, b_, BT + 2.0),
                    "W": (-2.0, a, 1.0, b_), "O": (L - 1.0, a, L + 2.0, b_)}[wand])
    return res


def elek_ontwerp():
    if _ONTWERP:
        return _ONTWERP
    from elek_routing import Rooster, ontwerp
    zones = [(z["label"] or z["code"], *z["r"], z["laag"]) for z in ZONES]
    doorg = [(x0, T2[1], x1, T1[0]) for x0, x1, _o in DOORGANGEN]
    rooster = Rooster(stands(), zones, [(0, T2[0], L, T2[1]), (0, T1[0], L, T1[1])],
                      (0, T2[1], L, T1[0]), LOPER, LOPER_B, doorgangen=doorg,
                      loper_vakken=[s["r"] for s in loper_stroken()], verboden=deurzones())
    aans = []
    for s in stands():
        pos, rot = kattekop_pos(s)
        aans.append(dict(naam=s["code"], pos=pos, rot=rot, stand=s))
    for naam, pos in EXTRA_AANSLUITINGEN:
        aans.append(dict(naam=naam, pos=pos, rot=0, stand=None))
    ps, kabels, voeding, bezetting = ontwerp(rooster, aans, HVBS)
    _ONTWERP.update(rooster=rooster, aans=aans, ps=ps, kabels=kabels, voeding=voeding, bezetting=bezetting)
    return _ONTWERP


def ligging(p):
    """Leesbare plaatsbeschrijving van een punt: X, W en dichtste stand."""
    x, y = p
    if T2[1] < y < T1[0]:
        waar = "tussengang"
    elif y > BT or y < 0 or x < 0 or x > L:
        waar = "buiten"
    else:
        t = tent_van(y)
        waar = f"tent {t}, {m(round(wandafstand(y, t), 1))} m v. buitenwand"
    best = min(stands(), key=lambda s: afstand_rect(srect(s), (x, y, x, y)))
    d = afstand_rect(srect(best), (x, y, x, y))
    bij = f", naast stand {best['code']}" if d < 1.6 else ""
    return f"X {m(round(x, 1))} · {waar}{bij}"


def materiaal():
    o = elek_ontwerp()
    kab = Counter()
    for k in o["kabels"] + o["voeding"]:
        for stuk in k["klasse"]:
            kab[stuk] += 1
    bruggen = {(round(c[0]), round(c[1]), horiz) for k in o["kabels"] + o["voeding"] for (c, horiz, _l) in k["bruggen"]}
    pos = dict(HVBS)
    extra = sum(1 for van, naar in HOOFDKABELS for d0, d1, _o in DOORGANGEN
                if min(pos[van][0], pos[naar][0]) < d0 and d1 < max(pos[van][0], pos[naar][0]))
    return dict(paddenstoelen=len(o["ps"]), kattekoppen=len(o["aans"]), stopcontacten=2 * len(o["aans"]),
                kabels=dict(sorted(kab.items())), kabelbruggen=len(bruggen) + extra, hvb=len(HVBS))


def teken_elektriciteit(msp):
    lay = "ELEK-TEKST"
    o = elek_ontwerp()
    pos_hvb = dict(HVBS)
    for naam, pos in HVBS:
        ins(msp, "HOOFDVERDEELBORD", pos, "ELEK-HOOFDVOEDING")
        if naam == "HVB-M":
            add_txt(msp, f"{naam}  125 A", (pos[0] - 1.0, pos[1] + 0.45), 0.4, lay, align=TA.MIDDLE_RIGHT)
            add_txt(msp, "tussenbord (afschermen)", (pos[0] - 1.0, pos[1] - 0.45), 0.28, lay, align=TA.MIDDLE_RIGHT)
            continue
        add_txt(msp, f"{naam}  125 A", (pos[0] + 1.1, pos[1] + 0.25), 0.45, lay, align=TA.MIDDLE_LEFT)
        add_txt(msp, BRON[naam], (pos[0] + 1.1, pos[1] - 0.4), 0.3, lay, align=TA.MIDDLE_LEFT)
    for van, naar in HOOFDKABELS:
        (xa, ya), (xb, yb) = pos_hvb[van], pos_hvb[naar]
        msp.add_lwpolyline([(xa, ya), (xb, yb)], dxfattribs={"layer": "ELEK-HOOFDVOEDING", "lineweight": 70})
        for d0, d1, _o in DOORGANGEN:
            if min(xa, xb) < d0 and d1 < max(xa, xb):
                ins(msp, "KABELBRUG", ((d0 + d1) / 2, ya), "ELEK-KABELBRUGGEN", rot=90, xs=1.0, ys=d1 - d0 + 0.6)
        add_txt(msp, f"hoofdkabel 125 A  {van} → {naar}  (± {abs(xb - xa) + 3:.0f} m)",
                (14.0, ya + 0.15), 0.32, lay, align=TA.BOTTOM_CENTER)
    for k in o["voeding"] + o["kabels"]:
        laag = KABEL_LAAG[max(k["klasse"])]
        msp.add_lwpolyline(k["poly"], dxfattribs={"layer": laag, "lineweight": 50 if k in o["voeding"] else 25})
    gezien = set()
    for k in o["kabels"] + o["voeding"]:
        for (c, horiz, l) in k["bruggen"]:
            key = (round(c[0]), round(c[1]), horiz)
            if key in gezien:
                continue
            gezien.add(key)
            ins(msp, "KABELBRUG", c, "ELEK-KABELBRUGGEN", rot=90 if horiz else 0, xs=1.0, ys=max(1.0, l))
    for i, p in enumerate(o["ps"], start=1):
        ins(msp, "PADDENSTOEL", p, "ELEK-PADDENSTOELEN")
        v = o["voeding"][i - 1]
        add_txt(msp, f"P{i}", (p[0] + 0.6, p[1] + 0.45), 0.45, lay, align=TA.MIDDLE_LEFT)
        add_txt(msp, f"← {v['van']} {'+'.join(str(x) for x in v['klasse'])} m", (p[0] + 0.6, p[1] - 0.15),
                0.26, lay, align=TA.MIDDLE_LEFT)
    for a in o["aans"]:
        ins(msp, "KATTEKOP", a["pos"], "ELEK-KATTEKOPPEN", rot=a["rot"])
        if a["stand"] is None:
            add_txt(msp, a["naam"].lower(), (a["pos"][0], a["pos"][1] - 0.55), 0.28, lay)
    for k in o["kabels"]:
        a = next(x for x in o["aans"] if x["naam"] == k["naar"])
        if a["stand"] is not None:
            s = a["stand"]
            add_txt(msp, "+".join(str(x) for x in k["klasse"]) + " m",
                    ((s["x0"] + s["x1"]) / 2, (s["y0"] + s["y1"]) / 2 - 0.62), 0.3, "ELEK-KABELLENGTE")
    for y in (5.0, 15.0, 27.0, 37.0):
        for x in [5.0 + 10.0 * i for i in range(9)]:
            ins(msp, "ARMATUUR", (x, y), "ELEK-VERLICHTING", scale=0.8)


def schrijf_materiaallijst():
    o = elek_ontwerp()
    mt = materiaal()
    r = ["soort;aantal;opmerking",
         f"hoofdverdeelbord 125 A;{mt['hvb']};" + ", ".join(f"{n}: {BRON[n]}" for n, _p in HVBS),
         f"paddenstoel 32 A;{mt['paddenstoelen']};max. 9 aansluitingen, max. 3 per doorgeluste streng",
         f"kattekop (2 stopcontacten);{mt['kattekoppen']};1 per stand + vaste verbruikers",
         f"stopcontacten totaal;{mt['stopcontacten']};2 per kattekop"]
    for l, n in mt["kabels"].items():
        r.append(f"kabel {l} m ({KABEL_KLEUR[l]});{n};laag {KABEL_LAAG[l]}")
    r.append(f"kabelbrug;{mt['kabelbruggen']};waar een kabel een looppad kruist")
    r += ["", "paddenstoel;plaats;gevoed vanaf;voedingskabel;aantal aansluitingen;aansluitingen"]
    for i, p in enumerate(o["ps"]):
        v = o["voeding"][i]
        naar = [k["naar"] for k in o["kabels"] if k["van"] == i]
        r.append(f"P{i + 1};{ligging(p)};{v['van']};{'+'.join(str(x) for x in v['klasse'])} m;{len(naar)};" + ", ".join(naar))
    r += ["", "aansluiting;paddenstoel;tracé (m);kabel"]
    for k in o["kabels"]:
        r.append(f"{k['naar']};P{k['van'] + 1};{k['lengte']:.1f};" + "+".join(str(x) for x in k["klasse"]) + " m")
    (OUT / "materiaallijst_elektriciteit.csv").write_text("\n".join(r) + "\n", encoding="utf-8")


# ---------------------------------------------------------------------------
# 04 Groene loper
# ---------------------------------------------------------------------------
def teken_loper(msp):
    for s in loper_stroken():
        add_fill(msp, rect(*s["r"]), "LOPER-GROENE-LOPER", transparency=0.45)
        add_rect(msp, *s["r"], "LOPER-RAND")
    msp.add_lwpolyline(LOPER, dxfattribs={"layer": "LOPER-AS"})
    for s in loper_stroken():
        x0, y0, x1, y1 = s["r"]
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        rot = 0 if s["langs"] else 90
        if s["lengte"] >= 3.2:
            add_txt(msp, f"{s['nr']}", (cx, cy), 0.6, "LOPER-STROKEN", rot=rot)
            off = 1.4 if s["lengte"] > 5 else 0.0
            if off:
                ox, oy = (off, 0) if s["langs"] else (0, off)
                add_txt(msp, f"{m(s['lengte'])} m", (cx + ox, cy + oy), 0.32, "LOPER-STROKEN", rot=rot)
                ins(msp, "PIJL", (cx - ox, cy - oy), "LOPER-TEKST", rot=s["hoek"], scale=0.35)
        else:
            add_txt(msp, f"{s['nr']}", (cx, cy), 0.42, "LOPER-STROKEN", rot=rot)
    add_txt(msp, "START LOPER", (0.4, 41.15), 0.42, "LOPER-TEKST", align=TA.MIDDLE_LEFT)
    add_txt(msp, "EINDE LOPER (bar links)", (20.2, 11.0), 0.42, "LOPER-TEKST", align=TA.MIDDLE_LEFT)


# ---------------------------------------------------------------------------
# 03 Noodplan: loopafstanden via een raster langs de gangen
# ---------------------------------------------------------------------------
NR = 0.5


def uitgang_pos(wand, mid, off=0.0):
    """Positie + rotatie (pijl naar buiten); off > 0 = naar binnen."""
    return {"S": ((mid, off), -90), "N": ((mid, BT - off), 90),
            "W": ((off, mid), 180), "O": ((L - off, mid), 0)}[wand]


def evac_rooster():
    """Loopafstand (m) van elke cel tot de dichtste uitgang, rond stands en vaste zones."""
    import heapq
    nx, ny = int(L / NR), int(BT / NR)
    vrij = [[False] * ny for _ in range(nx)]
    obst = [srect(s) for s in stands()] + [z["r"] for z in ZONES if not z["loop"]]
    for i in range(nx):
        for j in range(ny):
            x, y = (i + 0.5) * NR, (j + 0.5) * NR
            if T2[1] < y < T1[0] and not any(x0 <= x <= x1 for x0, x1, _o in DOORGANGEN):
                continue
            if any(r[0] <= x <= r[2] and r[1] <= y <= r[3] for r in obst):
                continue
            vrij[i][j] = True
    dist = [[math.inf] * ny for _ in range(nx)]
    pq = []
    for code, wand, mid, br, _n in UITGANGEN:
        for k in range(int(br / NR)):
            t = mid - br / 2 + (k + 0.5) * NR
            i, j = {"S": (int(t / NR), 0), "N": (int(t / NR), ny - 1),
                    "W": (0, int(t / NR)), "O": (nx - 1, int(t / NR))}[wand]
            if vrij[i][j]:
                dist[i][j] = 0.0
                heapq.heappush(pq, (0.0, i, j))
    stap = [(1, 0, 1), (-1, 0, 1), (0, 1, 1), (0, -1, 1), (1, 1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (-1, -1, 1.414)]
    while pq:
        d, i, j = heapq.heappop(pq)
        if d > dist[i][j]:
            continue
        for di, dj, c in stap:
            a, b_ = i + di, j + dj
            if 0 <= a < nx and 0 <= b_ < ny and vrij[a][b_]:
                if di and dj and not (vrij[i + di][j] and vrij[i][j + dj]):
                    continue
                nd = d + c * NR
                if nd < dist[a][b_]:
                    dist[a][b_] = nd
                    heapq.heappush(pq, (nd, a, b_))
    return vrij, dist


_EVAC = {}


def evac():
    if not _EVAC:
        vrij, dist = evac_rooster()
        _EVAC.update(vrij=vrij, dist=dist)
    return _EVAC


def max_loopafstand():
    e = evac()
    best = (0, None)
    for s in stands():           # vanaf de voorkant van elke stand
        for i in range(int(s["x0"] / NR) - 1, int(s["x1"] / NR) + 2):
            for j in range(int(s["y0"] / NR) - 1, int(s["y1"] / NR) + 2):
                if 0 <= i < len(e["dist"]) and 0 <= j < len(e["dist"][0]) and e["dist"][i][j] < math.inf:
                    if e["dist"][i][j] > best[0]:
                        best = (e["dist"][i][j], s["code"])
    return best


def vluchtpijlen():
    """Punten in de gangen met richting = 3 m stroomafwaarts langs de kortste loopweg."""
    e = evac()
    vrij, dist = e["vrij"], e["dist"]
    nx, ny = len(vrij), len(vrij[0])
    obst = [srect(s) for s in stands()] + [z["r"] for z in ZONES if not z["loop"]]
    res = []
    for x in [4.0 + 5.0 * i for i in range(18)]:
        for y in [2.5 + 2.5 * k for k in range(17)]:
            i, j = int(x / NR), int(y / NR)
            if not (0 <= i < nx and 0 <= j < ny) or not vrij[i][j] or dist[i][j] in (0, math.inf):
                continue
            if any(afstand_rect(r, (x, y, x, y)) < 1.0 for r in obst):
                continue
            if any(math.hypot(x - px, y - py) < 4.0 for px, py, _a in res):
                continue
            ci, cj = i, j
            for _ in range(int(3.0 / NR)):
                nb = min(((ci + a, cj + b_) for a in (-1, 0, 1) for b_ in (-1, 0, 1)
                          if 0 <= ci + a < nx and 0 <= cj + b_ < ny and vrij[ci + a][cj + b_]),
                         key=lambda c: dist[c[0]][c[1]])
                if dist[nb[0]][nb[1]] >= dist[ci][cj]:
                    break
                ci, cj = nb
            tx, ty = (ci + 0.5) * NR, (cj + 0.5) * NR
            if math.hypot(tx - x, ty - y) < 1.0:
                continue
            res.append((x, y, math.degrees(math.atan2(ty - y, tx - x))))
    return res


def blusser_posities():
    """Blussers aan de staanders langs de wanden, zodat elke plek in de tent binnen 15 m
    (rechte lijn) van een blusser ligt; plus vaste blussers bij bar en hoofdborden."""
    e = evac()
    vrij = e["vrij"]
    kand = []
    for k in range(int(L / PAAL_STAP) + 1):
        x = k * PAAL_STAP
        for y in (0.25, 19.75, 22.25, 41.75):
            if 0 < x < L and not any(afstand_rect(srect(s), (x, y, x, y)) < 0.6 for s in stands()) \
                    and not any(z["r"][0] < x < z["r"][2] and z["r"][1] < y < z["r"][3] for z in ZONES if not z["loop"]):
                if not any(r[0] - 0.2 <= x <= r[2] + 0.2 and r[1] - 0.2 <= y <= r[3] + 0.2 for r in [s["r"] for s in loper_stroken()]):
                    kand.append((x, y))
    punten = [((i + 0.5) * NR, (j + 0.5) * NR) for i in range(0, len(vrij), 4)
              for j in range(0, len(vrij[0]), 4) if vrij[i][j]]
    gekozen = []
    open_ = set(range(len(punten)))
    while open_:
        best = max(kand, key=lambda c: sum(1 for p in open_ if math.hypot(punten[p][0] - c[0], punten[p][1] - c[1]) <= 15))
        gedekt = {p for p in open_ if math.hypot(punten[p][0] - best[0], punten[p][1] - best[1]) <= 15}
        if not gedekt:
            break
        gekozen.append(best)
        open_ -= gedekt
        kand.remove(best)
    return gekozen


def teken_noodplan(msp):
    lay = "NOOD-TEKST"
    for code, wand, mid, br, naam in UITGANGEN:
        if wand in ("S", "N"):
            y = 0.0 if wand == "S" else BT
            msp.add_line((mid - br / 2, y), (mid + br / 2, y), dxfattribs={"layer": "NOOD-UITGANGEN", "lineweight": 100})
        else:
            x = 0.0 if wand == "W" else L
            msp.add_line((x, mid - br / 2), (x, mid + br / 2), dxfattribs={"layer": "NOOD-UITGANGEN", "lineweight": 100})
        pos, rot = uitgang_pos(wand, mid, off=-0.9)
        ins(msp, "NOODUITGANG", pos, "NOOD-UITGANGEN", rot=rot)
        tpos, _ = uitgang_pos(wand, mid, off=-2.3 if wand in ("S", "N") else -2.6)
        lbl = (naam or code) + "  " + m(br) + " m"
        add_txt(msp, lbl, tpos, 0.45, lay, rot=90 if wand in ("W", "O") else 0)
        npos, _ = uitgang_pos(wand, mid, off=0.45)
        ins(msp, "NOODVERLICHTING", npos, "NOOD-NOODVERLICHTING", rot=0 if wand in ("S", "N") else 90)

    pijlen = vluchtpijlen()
    for k, (x, y, hoek) in enumerate(pijlen):
        ins(msp, "PIJL", (x, y), "NOOD-VLUCHTWEGEN", rot=hoek, scale=0.75)
        if k % 2 == 0:
            ins(msp, "NOODVERLICHTING", (x, y + 0.9), "NOOD-NOODVERLICHTING", scale=0.8)

    for x, y in blusser_posities():
        ins(msp, "BLUSSER", (x, y), "NOOD-BLUSMIDDELEN")
    ins(msp, "BLUSDEKEN", (12.0, 16.0), "NOOD-BLUSMIDDELEN")
    ins(msp, "BLUSSER", (12.0, 3.2), "NOOD-BLUSMIDDELEN")
    add_txt(msp, "blusdeken + blusser bar", (12.0, 16.9), 0.3, lay)
    for naam, (hx, hy) in HVBS:
        ins(msp, "NOODSTOP", (hx - 1.5, hy), "NOOD-HOOFDSCHAKELAAR")
        ins(msp, "BLUSSER", (hx + 1.4, hy - 0.9 if hy > 21 else hy + 0.9), "NOOD-BLUSMIDDELEN")
        add_txt(msp, f"hoofdschakelaar {naam}", (hx - 1.5, hy + (0.85 if hy > 21 else -0.85)), 0.3, lay)

    ins(msp, "EHBO", (1.3, 30.2), "NOOD-EHBO", scale=1.0)
    ins(msp, "AED", (3.7, 30.2), "NOOD-EHBO", scale=0.8)
    add_txt(msp, "EHBO-POST + AED", (2.5, 26.5), 0.32, lay)
    add_txt(msp, "veiligheidscoördinator @ inkom", (4.2, 37.0), 0.3, lay, rot=90)

    # verzamelplaats op het plein voor de ingang (af te spreken)
    add_rect(msp, -15.0, 34.0, -7.0, 44.0, "NOOD-VERZAMELPLAATS")
    ins(msp, "VERZAMELPLAATS", (-11.0, 39.5), "NOOD-VERZAMELPLAATS")
    add_txt(msp, "VERZAMELPLAATS", (-11.0, 42.9), 0.45, lay)
    add_txt(msp, "plein, ± 30 m voor de ingang", (-11.0, 35.6), 0.3, lay)
    add_txt(msp, "(i.o.m. stad Gent)", (-11.0, 35.0), 0.3, lay)
    for pts in ([(-3.2, 24.5), (-6.0, 24.5), (-6.0, 36.0), (-7.0, 36.0)],
                [(-3.2, 39.5), (-7.0, 39.5)],
                [(33.0, -3.2), (33.0, -5.5), (-6.0, -5.5), (-6.0, 24.5)],
                [(57.0, -3.2), (57.0, -5.5), (33.0, -5.5)],
                [(82.5, -3.2), (82.5, -5.5), (57.0, -5.5)],
                [(28.0, BT + 3.2), (28.0, 47.0), (-6.0, 47.0), (-6.0, 39.5)],
                [(57.5, BT + 3.2), (57.5, 47.0), (28.0, 47.0)]):
        msp.add_lwpolyline(pts, dxfattribs={"layer": "NOOD-VLUCHTWEGEN", "linetype": "DASHED", "lineweight": 25})
    msp.add_lwpolyline([(-15.5, 50.0), (105.0, 50.0)], dxfattribs={"layer": "NOOD-HULPDIENSTEN"})
    add_txt(msp, "TOEGANG HULPDIENSTEN – VRIJ HOUDEN (min. 4 m)", (40.0, 50.4), 0.45, lay,
            align=TA.BOTTOM_CENTER)
    add_txt(msp, "brandkraan: zie situatieplan stad Gent", (-14.5, 49.3), 0.3, lay, align=TA.MIDDLE_LEFT)


# ---------------------------------------------------------------------------
# 05 Uitzetplan
# ---------------------------------------------------------------------------
def uitzethoek(s):
    """Referentiehoek: kant kopgevel (kleinste X) en kant buitenwand."""
    return (s["x0"], s["y1"]) if s["tent"] == "1" else (s["x0"], s["y0"])


def uitzetmaten(s):
    t = s["tent"]
    w0, w1 = sorted((wandafstand(s["y0"], t), wandafstand(s["y1"], t)))
    return s["x0"], s["x1"], round(w0, 2), round(w1, 2)


def teken_uitzet(msp):
    for s in stands():
        hx, hy = uitzethoek(s)
        ins(msp, "UITZETHOEK", (hx, hy), "UITZET-HOEKPUNT")
        x0, x1, w0, w1 = uitzetmaten(s)
        cx = (s["x0"] + s["x1"]) / 2
        cy = (s["y0"] + s["y1"]) / 2
        add_txt(msp, f"X {m(x0)}", (cx, cy - 0.5), 0.28, "UITZET-MATEN")
        add_txt(msp, f"W {m(w0)}", (cx, cy - 0.85), 0.28, "UITZET-MATEN")
    # maatlat langs de buitenwanden (elke meter, getal elke 5 m) en de kopgevel
    lay = "UITZET-MAATLAT"
    for y, rich in ((BT, 1), (0.0, -1)):
        msp.add_line((0, y + rich * 0.25), (L, y + rich * 0.25), dxfattribs={"layer": lay})
        for k in range(int(L) + 1):
            lang = 0.6 if k % 5 == 0 else 0.3
            msp.add_line((k, y + rich * 0.25), (k, y + rich * (0.25 + lang)), dxfattribs={"layer": lay})
            if k % 5 == 0:
                add_txt(msp, f"{k}", (k, y + rich * 1.3), 0.4, lay)
        add_txt(msp, "X (m) vanaf kopgevel ingang", (L + 0.5, y + rich * 0.8), 0.35, lay, align=TA.MIDDLE_LEFT)
    for t, (ty0, ty1) in TENTEN.items():
        x = -0.25
        msp.add_line((x, ty0), (x, ty1), dxfattribs={"layer": lay})
        for k in range(21):
            y = ty1 - k if t == "1" else ty0 + k
            lang = 0.6 if k % 5 == 0 else 0.3
            msp.add_line((x, y), (x - lang, y), dxfattribs={"layer": lay})
            if k % 5 == 0:
                add_txt(msp, f"{k}", (x - 1.2, y), 0.4, lay)
        add_txt(msp, f"W tent {t}", (-2.0, (ty0 + ty1) / 2), 0.35, lay, rot=90)


# ---------------------------------------------------------------------------
# Controle
# ---------------------------------------------------------------------------
def controleer():
    """Meet alle kritische afstanden na en geeft een lijst bevindingen terug."""
    meld = []
    st = stands()
    for i, a in enumerate(st):
        for b_ in st[i + 1:]:
            if overlap(srect(a), srect(b_)):
                meld.append(f"FOUT: stand {a['code']} overlapt stand {b_['code']}")
        ty0, ty1 = TENTEN[a["tent"]]
        if a["y0"] < ty0 or a["y1"] > ty1 or a["x0"] < 0 or a["x1"] > L:
            meld.append(f"FOUT: stand {a['code']} staat buiten de tent")
    strook = loper_stroken()
    min_l = min((afstand_rect(s["r"], srect(x)), x["code"]) for s in strook for x in st)
    meld.append(f"loper: kleinste afstand tot een stand = {m(round(min_l[0], 2))} m (stand {min_l[1]})")
    if min_l[0] < 0.5 - 1e-6:
        meld.append("FOUT: loper ligt op minder dan 0,50 m van een stand")
    for z in ZONES:
        for s in strook:
            if overlap(s["r"], z["r"]) and z["code"] not in ("INKOM",):
                meld.append(f"FOUT: loperstrook {s['nr']} ligt in zone {z['label'] or z['code']}")
        for x in st:
            if overlap(z["r"], srect(x)):
                meld.append(f"FOUT: zone {z['label'] or z['code']} overlapt stand {x['code']}")
    for s in strook:
        x0, y0, x1, y1 = s["r"]
        if T2[1] < (y0 + y1) / 2 < T1[0] or (y0 < T2[1] < y1 and y0 < T1[0] < y1):
            if not any(d0 <= x0 and x1 <= d1 for d0, d1, _o in DOORGANGEN):
                meld.append(f"FOUT: loperstrook {s['nr']} kruist de tussengang buiten een doorgang")
        if x0 < -0.01 or x1 > L + 0.01 or y0 < -0.01 or y1 > BT + 0.01:
            meld.append(f"FOUT: loperstrook {s['nr']} steekt buiten de tent")
    for z in ZONES:
        if z["laag"] != "ALG-FASTLANE":
            continue
        breedte = min(z["r"][2] - z["r"][0], z["r"][3] - z["r"][1])
        meld.append(f"fastlane {z['code']}: X {m(z['r'][0])}-{m(z['r'][2])}, vrije breedte {m(breedte)} m")
        for x in st:
            if overlap(z["r"], srect(x)):
                meld.append(f"FOUT: stand {x['code']} staat in fastlane {z['code']}")
        for s in strook:
            if overlap(z["r"], s["r"]) and not any(d0 <= s["r"][0] and s["r"][2] <= d1 for d0, d1, _o in DOORGANGEN):
                meld.append(f"FOUT: loperstrook {s['nr']} ligt in fastlane {z['code']}")
    tot = sum(s["lengte"] for s in strook)
    meld.append(f"loper: {len(strook)} stroken, samen {m(round(tot, 2))} m x 2,00 m = {m(round(tot * 2, 1))} m² "
                f"(aslengte {m(round(sum(s['as_lengte'] for s in strook), 2))} m)")
    for code, wand, mid, br, _n in UITGANGEN:
        door = {"S": (mid - br / 2, -0.1, mid + br / 2, 0.8), "N": (mid - br / 2, BT - 0.8, mid + br / 2, BT + 0.1),
                "W": (-0.1, mid - br / 2, 0.8, mid + br / 2), "O": (L - 0.8, mid - br / 2, L + 0.1, mid + br / 2)}[wand]
        for x in st:
            if overlap(door, srect(x)):
                meld.append(f"FOUT: uitgang {code} geblokkeerd door stand {x['code']}")
        for z in ZONES:
            if not z["loop"] and overlap(door, z["r"]):
                meld.append(f"FOUT: uitgang {code} geblokkeerd door {z['label']}")
    o = elek_ontwerp()
    vakken = [s["r"] for s in strook]
    for k in o["kabels"] + o["voeding"]:
        for a, b_ in zip(k["poly"], k["poly"][1:]):
            seg = (min(a[0], b_[0]), min(a[1], b_[1]), max(a[0], b_[0]), max(a[1], b_[1]))
            if any(overlap(seg, v, tol=-1e-9) and afstand_rect(seg, v) == 0 and
                   (min(seg[2], v[2]) - max(seg[0], v[0]) > 0.01 or min(seg[3], v[3]) - max(seg[1], v[1]) > 0.01)
                   for v in vakken):
                meld.append(f"FOUT: kabel naar {k['naar']} raakt de loper")
                break
    for k in o["kabels"] + o["voeding"]:
        for a, b_ in zip(k["poly"], k["poly"][1:]):
            for d in deurzones():
                n = int(max(abs(b_[0] - a[0]), abs(b_[1] - a[1])) / 0.1) + 1
                if any(d[0] + 0.05 < a[0] + (b_[0] - a[0]) * t / n < d[2] - 0.05 and
                       d[1] + 0.05 < a[1] + (b_[1] - a[1]) * t / n < d[3] - 0.05 for t in range(n + 1)):
                    meld.append(f"FOUT: kabel naar {k['naar']} ligt in of voor een deur")
                    break
    for i, p in enumerate(o["ps"], 1):
        if any(afstand_rect(v, (*p, *p)) < 0.6 for v in vakken):
            meld.append(f"FOUT: paddenstoel P{i} te dicht bij de loper")
        if any(afstand_rect(srect(x), (*p, *p)) == 0 for x in st):
            meld.append(f"LET OP: paddenstoel P{i} staat in een stand")
    lang = [k for k in o["kabels"] if max(k["klasse"]) > 15]
    meld.append(f"elektriciteit: {len(o['kabels'])} aansluitingen, {sum(1 for k in o['kabels'] if max(k['klasse']) <= 15)} met kabel <= 15 m"
                + (f"; langer: {', '.join(k['naar'] for k in lang)}" if lang else ""))
    d, s = max_loopafstand()
    meld.append(f"evacuatie: langste loopafstand vanaf een stand tot een uitgang = {d:.0f} m (bij stand {s})")
    br = sum(u[3] for u in UITGANGEN)
    meld.append(f"evacuatie: {len(UITGANGEN)} uitgangen, totale vrije breedte {m(br)} m")
    meld.append(f"blussers: {len(blusser_posities())} aan de staanders + bar + {len(HVBS)} bij de hoofdborden (elke plek binnen 15 m)")
    fouten = [x for x in meld if x.startswith("FOUT")]
    return meld, fouten


# ---------------------------------------------------------------------------
# Papierruimte
# ---------------------------------------------------------------------------
PW, PH = 841.0, 594.0
SCHAAL = 150
MM = 1000.0 / SCHAAL           # mm papier per m model
VIEW = {
    "default": dict(vp=(15.0, 162.0, 826.0, 579.0), centrum=(45.0, 20.8)),
    "UITZET": dict(vp=(15.0, 219.0, 722.0, 579.0), centrum=(44.0, 20.8)),
}
LAYOUTS = {"ALG": "01 Algemeen grondplan", "ELEK": "02 Elektriciteitsplan", "NOOD": "03 Noodplan",
           "LOPER": "04 Groene loper", "UITZET": "05 Uitzetplan stands"}
TITELS = {"ALG": "ALGEMEEN GRONDPLAN", "ELEK": "ELEKTRICITEITSPLAN", "NOOD": "NOODPLAN / EVACUATIE",
          "LOPER": "GROENE LOPER – LEGPLAN", "UITZET": "UITZETPLAN STANDS"}
INHOUD = {"ALG": "Stands, zones, fastlanes, koffiecorners",
          "ELEK": "Hoofdborden, paddenstoelen, kattekoppen, kabels",
          "NOOD": "Uitgangen, vluchtrichting, blussers, EHBO",
          "LOPER": "Stroken, snijlengtes, legvolgorde",
          "UITZET": f"Hoekpunt en maten van alle {len(stands())} stands"}

# zichtbare lagen per plan (de rest wordt in de viewport bevroren)
ZICHTBAAR = {
    "ALG": GROEPEN["BASIS"] + GROEPEN["ALG"] + ["LOPER-GROENE-LOPER", "LOPER-RAND"],
    "ELEK": GROEPEN["BASIS"] + GROEPEN["ALG"] + GROEPEN["ELEK"] + ["LOPER-GROENE-LOPER", "LOPER-RAND"],
    "NOOD": GROEPEN["BASIS"] + GROEPEN["ALG"] + GROEPEN["NOOD"] + ["LOPER-GROENE-LOPER"],
    "LOPER": GROEPEN["BASIS"] + GROEPEN["ALG"] + GROEPEN["LOPER"],
    "UITZET": GROEPEN["BASIS"] + GROEPEN["ALG"] + GROEPEN["UITZET"],
}
NIET_IN = {"ELEK": ["ALG-MAATVOERING", "ALG-ZONES-TEKST"], "NOOD": ["ALG-MAATVOERING", "ALG-INGANGEN-TEKST"],
           "LOPER": ["ALG-MAATVOERING", "BASIS-TENT-PALEN", "ALG-INGANGEN-TEKST"],
           "UITZET": ["ALG-MAATVOERING", "ALG-ZONES-TEKST", "ALG-STANDS-ARCERING", "BASIS-STRAMIEN",
                      "BASIS-STRAMIEN-TEKST", "BASIS-OMGEVING-TEKST", "ALG-SANITAIR", "BASIS-TENT-PALEN"]}
GRIJS = ["ALG-FASTLANE", "ALG-STANDS", "ALG-STANDNUMMERS", "ALG-ONTHAAL", "ALG-CATERING", "ALG-ZONES", "ALG-ZONES-TEKST",
         "ALG-SANITAIR", "ALG-LOGISTIEK", "ALG-RECRUITER", "BASIS-TENT-PALEN"]


def legende_items(plan):
    stand = ("stand", "ALG-STANDS", "Stand 2 x 3 m met standnummer")
    alg = [stand,
           ("rect", "ALG-ONTHAAL", "Inkom, vestiaire, CV-check, lanyards, goodies, EHBO"),
           ("rect", "ALG-ZONES", "CV-screening, photobooth"),
           ("rect", "ALG-RECRUITER", "Koffiecorner / partner lounge (enkel partners)"),
           ("fastlane", "ALG-FASTLANE", "Fastlane partners & medewerkers (1,40 m)"),
           ("KOFFIE", "ALG-RECRUITER", "Koffie & water (enkel partners)"),
           ("rect", "ALG-CATERING", "Bar"),
           ("rect", "ALG-LOGISTIEK", "Logistiek, loading bay, heat-unit"),
           ("rect", "ALG-SANITAIR", "Toiletten"),
           ("loper", "LOPER-RAND", "Groene loper 2,00 m (zie blad 04)"),
           ("doorgang", "BASIS-TENT-DOORGANG", "Doorgang tent 1 - tent 2 (enkel uiteinden)"),
           ("PAAL", "BASIS-TENT-PALEN", "Staander tent (indicatief)"),
           ("line", "BASIS-STRAMIEN", "Stramienas (elke 5 m)")]
    elek = [stand, ("loper", "LOPER-RAND", "Groene loper: GEEN kabels op of over de loper"),
            ("HOOFDVERDEELBORD", "ELEK-HOOFDVOEDING", "Hoofdverdeelbord 125 A"),
            ("PADDENSTOEL", "ELEK-PADDENSTOELEN", "Paddenstoel 32 A (P1 ... , zie tabel)"),
            ("KATTEKOP", "ELEK-KATTEKOPPEN", "Kattekop: 2 stopcontacten (1 per stand)"),
            ("line", "ELEK-KABEL-05M", "Kabel 5 m (blauw)"),
            ("line", "ELEK-KABEL-10M", "Kabel 10 m (oranje)"),
            ("line", "ELEK-KABEL-15M", "Kabel 15 m (paars)"),
            ("line", "ELEK-KABEL-40M", "Kabel 40 m (rood); dik = voeding paddenstoel"),
            ("tekst", "ELEK-KABELLENGTE", "Lengte kabel naar die stand (in de stand)"),
            ("KABELBRUG", "ELEK-KABELBRUGGEN", "Kabelbrug over looppad"),
            ("ARMATUUR", "ELEK-VERLICHTING", "Verlichting tent (bovengronds)")]
    nood = [stand, ("NOODUITGANG", "NOOD-UITGANGEN", "Uitgang / nooduitgang + vrije breedte"),
            ("PIJL", "NOOD-VLUCHTWEGEN", "Vluchtrichting (kortste weg langs de gangen)"),
            ("line", "NOOD-VLUCHTWEGEN", "Route naar verzamelplaats"),
            ("NOODVERLICHTING", "NOOD-NOODVERLICHTING", "Noodverlichting / pictogram ISO 7010"),
            ("BLUSSER", "NOOD-BLUSMIDDELEN", "Blusser 6 kg ABC (CO₂ 5 kg bij hoofdborden)"),
            ("BLUSDEKEN", "NOOD-BLUSMIDDELEN", "Blusdeken (bar)"),
            ("EHBO", "NOOD-EHBO", "EHBO-post"), ("AED", "NOOD-EHBO", "AED"),
            ("NOODSTOP", "NOOD-HOOFDSCHAKELAAR", "Hoofdschakelaar elektriciteit"),
            ("VERZAMELPLAATS", "NOOD-VERZAMELPLAATS", "Verzamelplaats"),
            ("line", "NOOD-HULPDIENSTEN", "Toegang hulpdiensten")]
    loper = [stand, ("loper", "LOPER-RAND", "Strook groene loper 2,00 m"),
             ("tekst", "LOPER-STROKEN", "Stroknummer + snijlengte"),
             ("PIJL", "LOPER-TEKST", "Legrichting / looprichting"),
             ("line", "LOPER-AS", "As = midden van de gang")]
    uitzet = [stand, ("UITZETHOEK", "UITZET-HOEKPUNT", "Uitzethoek van de stand"),
              ("tekst", "UITZET-MATEN", "X = vanaf kopgevel, W = vanaf buitenwand")]
    return {"ALG": alg, "ELEK": elek, "NOOD": nood, "LOPER": loper, "UITZET": uitzet}[plan]


def teken_legende_item(psp, kind, laag, oms, x, y):
    LG = "KADER-LEGENDE"
    cx = x + 9.0
    if kind == "stand":
        add_fill(psp, rect(cx - 6.7, y - 3, cx + 6.7, y + 3), "ALG-STANDS-ARCERING", transparency=0.6)
        add_rect(psp, cx - 6.7, y - 3, cx + 6.7, y + 3, laag)
        add_txt(psp, "23", (cx, y), 2.4, "ALG-STANDNUMMERS")
    elif kind == "rect":
        add_rect(psp, cx - 6.7, y - 2.6, cx + 6.7, y + 2.6, laag)
        if laag == "ALG-RECRUITER":
            add_fill(psp, rect(cx - 6.7, y - 2.6, cx + 6.7, y + 2.6), laag, transparency=0.8)
    elif kind == "loper":
        add_fill(psp, rect(cx - 7, y - 2, cx + 7, y + 2), "LOPER-GROENE-LOPER", transparency=0.45)
        add_rect(psp, cx - 7, y - 2, cx + 7, y + 2, laag)
    elif kind == "fastlane":
        add_fill(psp, rect(cx - 7, y - 1.6, cx + 7, y + 1.6), laag, transparency=0.85)
        add_rect(psp, cx - 7, y - 1.6, cx + 7, y + 1.6, laag, ltscale=0.3)
    elif kind == "doorgang":
        add_fill(psp, rect(cx - 7, y - 2, cx + 7, y + 2), laag, transparency=0.75)
    elif kind == "line":
        lt = LAGEN[laag][1]
        psp.add_line((cx - 8, y), (cx + 8, y), dxfattribs={"layer": laag, "ltscale": 2.5 if lt != "Continuous" else 1})
    elif kind == "tekst":
        add_txt(psp, {"ELEK-KABELLENGTE": "10 m", "LOPER-STROKEN": "7 | 7,3 m", "UITZET-MATEN": "X 34,0"}[laag],
                (cx, y), 2.2, laag)
    elif kind == "KABELBRUG":
        ins(psp, kind, (cx, y), laag, rot=90, xs=6, ys=12)
    else:
        sc = {"PIJL": 4.0, "VERZAMELPLAATS": 2.2, "NOODUITGANG": 4.5, "UITZETHOEK": 7, "HOOFDVERDEELBORD": 5}.get(kind, 6.0)
        ins(psp, kind, (cx, y), laag, scale=sc)
    add_txt(psp, oms, (x + 20.0, y), 2.3, LG, align=TA.MIDDLE_LEFT)


def tabel(psp, x, y_top, kolommen, rijen, rijhoogte=4.6, kop=2.3, tekst=2.1):
    """Eenvoudige tabel: kolommen = [(titel, breedte)], rijen = lijst van lijsten."""
    LG = "KADER-LEGENDE"
    breedte = sum(b for _t, b in kolommen)
    y = y_top
    psp.add_line((x, y), (x + breedte, y), dxfattribs={"layer": LG})
    xx = x
    for titel, b_ in kolommen:
        add_txt(psp, titel, (xx + 1.0, y - rijhoogte / 2), kop, LG, align=TA.MIDDLE_LEFT)
        xx += b_
    y -= rijhoogte
    psp.add_line((x, y), (x + breedte, y), dxfattribs={"layer": LG, "lineweight": 35})
    for k, rij in enumerate(rijen):
        xx = x
        for (titel, b_), cel in zip(kolommen, rij):
            add_txt(psp, str(cel), (xx + 1.0, y - rijhoogte / 2), tekst, LG, align=TA.MIDDLE_LEFT)
            xx += b_
        y -= rijhoogte
        if k % 2 == 1 or k == len(rijen) - 1:
            psp.add_line((x, y), (x + breedte, y), dxfattribs={"layer": LG, "lineweight": 9})
    return y


def notities(plan):
    kop = "{\\fArial|b1;%s}\\P"
    if plan == "ALG":
        return (kop % "LEESWIJZER" +
                "1. Twee tenten van 20 x 90 m met een tussengang van 2,00 m. Tent 1: ingang, stands 1-73. "
                "Tent 2: stands 74-128, bar, logistiek. Totaal " + str(len(stands())) + " stands.\\P"
                "2. Maten in meter. X = vanaf de kopgevel aan de ingangszijde; W = vanaf de buitenwand van "
                "de eigen tent. Exacte plaats van elke stand: blad 05 Uitzetplan.\\P"
                "3. Stand 2 x 3 m. Wandstands op 0,30 m van de tentwand. In een eiland staan stands rug aan "
                "rug; tussen twee stands in dezelfde kolom zit 0,30 m. Gangen tussen de eilanden: 3,00 m "
                "(achteraan 3,40-4,00 m).\\P"
                "4. Tussengang gesloten; enkel 2 doorgangen tussen de tenten, aan de uiteinden: west (4,00 m, "
                "inkom - logistiek) en oost (5,00 m, bezoekers + loper).\\P"
                "5. FASTLANE (1,40 m) in elke tent langs de tussengang: snelle route voor partners en medewerkers, los van "
                "de loper. De standrij langs de tussengang staat daarom 1,40 m van de wand. In elke tent een KOFFIECORNER "
                "(10,9 x 2,0 m) aan de fastlane; stands 38, 54, 93 en 109 vervallen. PARTNER LOUNGE (11,5 x 6,5 m) naast "
                "bar en logistiek.\\P"
                "6. Altijd vrij houden: gangen, uitgangen (blad 03), ventilatieroosters en vaste paaltjes op het plein. "
                "Staanders h.o.h. 5 m indicatief: controleren met het plan van de tentverhuurder.")
    if plan == "ELEK":
        mt = materiaal()
        kab = ", ".join(f"{n} x {l} m ({KABEL_KLEUR[l]})" for l, n in mt["kabels"].items())
        return (kop % "ELEKTRICITEIT – OPBOUW" +
                "1. NOOIT een kabel op of over de groene loper. Alle tracés lopen rond de loper, bij voorkeur "
                "onder of achter de stands. Waar een kabel een looppad kruist: kabelbrug.\\P"
                f"2. Voeding: {len(HVBS)} hoofdborden 125 A. HVB-M staat in de tussengang en krijgt een hoofdkabel van HVB-W. "
                f"Hieruit {mt['paddenstoelen']} paddenstoelen 32 A, max. 3 doorgelust per streng (zie tabel).\\P"
                f"3. Elke stand krijgt 1 kattekop met 2 stopcontacten tegen de achterwand: {mt['kattekoppen']} kattekoppen "
                f"(ook bar, vestiaire, koffiecorners, heat). De lengte van de kabel staat in de stand.\\P"
                f"4. Kabels, kleur = lengte: {kab}. Kabelbruggen: {mt['kabelbruggen']}.\\P"
                "5. Werkwijze: zet paddenstoel P1, P2 ... op de aangeduide plaats, leg de voedingskabel, dan per stand de "
                "kabel met de lengte die in de stand staat. Rest opgerold onder de stand, nooit in de gang.\\P"
                "6. Installatie volgens AREI, keuring voor opening. Lijst per kabel: materiaallijst_elektriciteit.csv.")
    if plan == "NOOD":
        d, s = max_loopafstand()
        br = sum(u[3] for u in UITGANGEN)
        return (kop % "NOODPLAN" +
                f"1. {len(UITGANGEN)} uitgangen, samen {m(br)} m vrije breedte: ingang, uitgang en uitgang 2 (3,00 m), "
                "7 nooduitgangen (2,40 m). Uitgangen nooit afsluiten of blokkeren; tentzeilen vastzetten.\\P"
                f"2. Pijlen = kortste weg langs de gangen naar de dichtste uitgang. Langste loopafstand vanaf een stand: "
                f"± {d:.0f} m (stand {s}).\\P"
                "3. Na evacuatie: verzamelen op het plein voor de ingang (verzamelplaats, af te spreken met stad Gent). "
                "Toegang voor hulpdiensten vrij houden.\\P"
                "4. Blussers hangen aan de staanders: elke plek ligt binnen 15 m van een blusser. "
                "CO₂-blusser en hoofdschakelaar bij elk hoofdbord; blusdeken aan de bar.\\P"
                "5. Bij incident: verwittig de veiligheidscoördinator (inkom), bel 112. EHBO-post + AED aan de inkom, "
                "naast de uitgang.\\P"
                "6. Max. bezetting, noodverlichting en blusmiddelen af te stemmen met brandweer / preventiedienst.")
    if plan == "LOPER":
        st = loper_stroken()
        lg = sum(s["lengte"] for s in st)
        return (kop % "GROENE LOPER – LEGGEN" +
                f"1. Loper 2,00 m breed. {len(st)} stroken, samen {m(round(lg, 1))} m = {m(round(lg * 2, 1))} m² "
                "(+ ± 5 % snijverlies). Snijlengtes: zie tabel.\\P"
                "2. Leg in volgorde 1, 2, 3 ... vanaf de INGANG van tent 1. Strook 22 gaat door de doorgang "
                "achteraan in de tussengang naar tent 2. Einde aan de bar.\\P"
                "3. Elke strook ligt in het midden van de gang: overal min. 0,50 m tussen loper en stand.\\P"
                "4. Hoek: de strook die aankomt loopt door tot over de hoek (2 x 2 m); de volgende strook sluit "
                "er stomp tegen aan. Geen overlap.\\P"
                "5. Naden en randen vastkleven met tapijttape. Geen kabels, kabelbruggen of materiaal op de loper.")
    if plan == "UITZET":
        return (kop % "UITZETTEN – WERKWIJZE" +
                "1. Leg een meetlint langs de BUITENWAND van de tent, met 0 aan de kopgevel van de INGANGSZIJDE "
                "(maatlat op het plan).\\P\\P"
                "2. Zoek de stand op het plan of in de tabel. De rode stip is de uitzethoek: de hoek aan de kant van de "
                "kopgevel en de buitenwand.\\P\\P"
                "3. Meet X langs de wand. Meet daar haaks op de wand de afstand W naar binnen. Daar komt de rode hoek.\\P\\P"
                "4. Teken de stand af met de maten uit de tabel (X van-tot langs de tent, W van-tot dwars). "
                "Elke stand is 2 x 3 m.\\P\\P"
                "5. Controle: tussen twee eilanden blijft 3,00 m gang (de loper komt in het midden). "
                "Wandstands aan de buitenwand staan 0,30 m van de wand; de rij langs de tussengang staat 1,40 m "
                "van de wand (fastlane erachter).\\P\\P"
                "6. Tent 1: W vanaf de noordwand (kerkzijde), tent 2: vanaf de zuidwand. Beide tenten "
                "beginnen op X 0 aan de ingangszijde.")
    return ""


def teken_layout(doc, plan, nr, totaal):
    psp = doc.layouts.new(LAYOUTS[plan])
    psp.page_setup(size=(PW, PH), margins=(0, 0, 0, 0), units="mm",
                   name="ISO_full_bleed_A1_(841.00_x_594.00_MM)", device="DWG To PDF.pc3")
    K, LG = "KADER-TITELBLOK", "KADER-LEGENDE"
    add_rect(psp, 0, 0, PW, PH, K, lineweight=13)
    add_rect(psp, 10, 10, PW - 10, PH - 10, K, lineweight=70)
    v = VIEW.get(plan, VIEW["default"])
    x0, y0, x1, y1 = v["vp"]
    vp = psp.add_viewport(center=((x0 + x1) / 2, (y0 + y1) / 2), size=(x1 - x0, y1 - y0),
                          view_center_point=v["centrum"], view_height=(y1 - y0) / MM,
                          dxfattribs={"layer": "KADER-VIEWPORT"})
    zicht = set(ZICHTBAAR[plan]) - set(NIET_IN.get(plan, []))
    vp.frozen_layers = sorted(n for n in LAGEN if n not in zicht and not n.startswith("KADER-"))
    vp.dxf.flags = vp.dxf.flags | 16384
    if plan not in ("ALG", "UITZET"):
        for lnaam in GRIJS:
            ov = doc.layers.get(lnaam).get_vp_overrides()
            ov.set_color(vp.dxf.handle, 8)
            ov.commit()
        ov = doc.layers.get("ALG-STANDS-ARCERING").get_vp_overrides()
        ov.set_color(vp.dxf.handle, 254)
        ov.commit()
        if plan == "NOOD":
            ov = doc.layers.get("LOPER-GROENE-LOPER").get_vp_overrides()
            ov.set_color(vp.dxf.handle, 253)
            ov.commit()
    add_rect(psp, x0, y0, x1, y1, K, lineweight=25)

    # --- titelblok (rechts onderaan)
    tb_top = 214.0 if plan == "UITZET" else 157.0
    tx0, tx1 = 641.0, 826.0
    add_rect(psp, tx0, 15.0, tx1, tb_top, K)
    y = tb_top
    add_txt(psp, EDITIE, (tx0 + 4, y - 8), 6.0, K, align=TA.MIDDLE_LEFT)
    add_txt(psp, "Sint-Pietersplein, 9000 Gent  –  2 tenten 20 x 90 m", (tx0 + 4, y - 15.5), 2.6, K, align=TA.MIDDLE_LEFT)
    y -= 20
    psp.add_line((tx0, y), (tx1, y), dxfattribs={"layer": K})
    add_txt(psp, f"BLAD {nr} / {totaal}", (tx0 + 3, y - 3.2), 2.0, K, align=TA.MIDDLE_LEFT)
    add_txt(psp, TITELS[plan], (tx0 + 4, y - 10.5), 5.0, K, align=TA.MIDDLE_LEFT)
    add_txt(psp, INHOUD[plan], (tx0 + 4, y - 17.5), 2.6, K, align=TA.MIDDLE_LEFT)
    y -= 22
    psp.add_line((tx0, y), (tx1, y), dxfattribs={"layer": K})
    xm = (tx0 + tx1) / 2
    cellen = [("SCHAAL", f"1:{SCHAAL} (A1)", "DATUM", DATUM), ("REVISIE", REVISIE, "GETEKEND", "..............."),
              ("BASIS", "grondplan Career Day 25-26", "", "")]
    for a, av, b_, bv in cellen:
        psp.add_line((xm, y), (xm, y - 13), dxfattribs={"layer": K}) if b_ else None
        add_txt(psp, a, (tx0 + 3, y - 3), 1.8, K, align=TA.MIDDLE_LEFT)
        add_txt(psp, av, (tx0 + 4, y - 9), 2.8, K, align=TA.MIDDLE_LEFT)
        if b_:
            add_txt(psp, b_, (xm + 3, y - 3), 1.8, K, align=TA.MIDDLE_LEFT)
            add_txt(psp, bv, (xm + 4, y - 9), 2.8, K, align=TA.MIDDLE_LEFT)
        y -= 13
        psp.add_line((tx0, y), (tx1, y), dxfattribs={"layer": K})
    # schaalstok 0-20 m + noordpijl
    sx, sy = tx0 + 6, 24.0
    for i in range(4):
        pts = rect(sx + i * 5 * MM, sy, sx + (i + 1) * 5 * MM, sy + 3)
        psp.add_lwpolyline(pts, close=True, dxfattribs={"layer": LG})
        if i % 2 == 0:
            add_fill(psp, pts, LG)
        add_txt(psp, f"{i * 5}", (sx + i * 5 * MM, sy - 3), 2.0, LG)
    add_txt(psp, "20 m", (sx + 20 * MM, sy - 3), 2.0, LG)
    add_txt(psp, f"SCHAAL 1:{SCHAAL}  (op A1)", (sx, sy + 7), 2.2, LG, align=TA.MIDDLE_LEFT)
    ins(psp, "NOORDPIJL", (tx1 - 14, sy + 6), LG)
    add_txt(psp, "noord ≈ kerkzijde", (tx1 - 14, sy - 6), 1.8, LG)

    # --- onderste strook links: notities / tabellen / legende
    top = tb_top - 2 if plan != "UITZET" else 214.0
    if plan == "UITZET":
        add_rect(psp, 727.0, 219.0, 826.0, 579.0, K)
        add_mtxt(psp, notities(plan), (731.0, 574.0), 2.8, 91.0, LG)
        teken_legende_blok(psp, plan, 731.0, 268.0, 1)
        teken_uitzettabel(psp, 15.0, 214.0)
        return psp
    blokken = {"ALG": (300, None), "ELEK": (205, "padd"), "NOOD": (300, None), "LOPER": (205, "snij")}
    w_not, extra = blokken[plan]
    add_rect(psp, 15.0, 15.0, 15.0 + w_not, top, K)
    add_mtxt(psp, notities(plan), (19.0, top - 4), 2.75 if plan != "ELEK" else 2.45, w_not - 8, LG)
    xl = 20.0 + w_not
    if extra == "padd":
        teken_paddenstoeltabel(psp, xl, top)
        xl += 215
    if extra == "snij":
        teken_snijlijst(psp, xl, top)
        xl += 262
    add_rect(psp, xl, 15.0, 636.0, top, K)
    kol = 2 if (636 - xl) > 250 else 1
    teken_legende_blok(psp, plan, xl + 3, top - 4, kol, breedte=636 - xl)
    return psp


def teken_legende_blok(psp, plan, x, y_top, kolommen, breedte=95):
    add_txt(psp, "LEGENDE", (x, y_top - 3), 3.2, "KADER-LEGENDE", align=TA.MIDDLE_LEFT)
    items = legende_items(plan)
    per_kol = math.ceil(len(items) / kolommen)
    stap = min(9.5, (y_top - 30 - 15) / max(1, per_kol)) if kolommen > 1 or plan != "UITZET" else 10
    for k, (kind, laag, oms) in enumerate(items):
        c, r = divmod(k, per_kol)
        teken_legende_item(psp, kind, laag, oms, x + c * (breedte / kolommen), y_top - 13 - r * stap)


def teken_paddenstoeltabel(psp, x, top):
    o = elek_ontwerp()
    add_rect(psp, x, 15.0, x + 210, top, "KADER-TITELBLOK")
    add_txt(psp, "PADDENSTOELEN", (x + 3, top - 4), 3.0, "KADER-LEGENDE", align=TA.MIDDLE_LEFT)
    rijen = []
    for i, p in enumerate(o["ps"]):
        v = o["voeding"][i]
        naar = [k["naar"] for k in o["kabels"] if k["van"] == i]
        kort = ", ".join(n.replace(" koffie", "").replace("LOUNGE ", "L") for n in naar)
        rijen.append([f"P{i + 1}", f"X {m(round(p[0], 1))} / {plaats_kort(p)}",
                      f"{v['van']} {'+'.join(str(x) for x in v['klasse'])}m", kort])
    hoogte = (top - 10 - 18) / (len(rijen) + 1)
    tabel(psp, x + 2, top - 8, [("", 9), ("plaats", 46), ("voeding", 27), ("aansluitingen (stand)", 124)],
          rijen, rijhoogte=min(4.6, hoogte), kop=2.0, tekst=1.85)


def plaats_kort(p):
    x, y = p
    if T2[1] < y < T1[0]:
        return "tussengang"
    if y > BT or y < 0 or x < 0 or x > L:
        return "buiten"
    t = tent_van(y)
    return f"T{t} W {m(round(wandafstand(y, t), 1))}"


def teken_snijlijst(psp, x, top):
    st = loper_stroken()
    add_rect(psp, x, 15.0, x + 257, top, "KADER-TITELBLOK")
    add_txt(psp, "SNIJLIJST GROENE LOPER (2,00 m breed)", (x + 3, top - 4), 3.0, "KADER-LEGENDE", align=TA.MIDDLE_LEFT)
    per = math.ceil(len(st) / 2)
    for c in range(2):
        rijen = []
        for s in st[c * per:(c + 1) * per]:
            x0, y0, x1, y1 = s["r"]
            if y0 < 21 < y1:                      # strook door de tussengang
                t = "1→2"
                lig = f"X {m(round(x0, 2))}-{m(round(x1, 2))}, W {m(round(BT - y1, 2))} (T1) tot W {m(round(y0, 2))} (T2)"
            else:
                t = tent_van((y0 + y1) / 2)
                w = sorted((wandafstand(y0, t), wandafstand(y1, t)))
                lig = f"X {m(round(x0, 2))}-{m(round(x1, 2))}, W {m(round(w[0], 2))}-{m(round(w[1], 2))}"
            rijen.append([str(s["nr"]), f"{m(round(s['lengte'], 2))} m", f"T{t}", lig])
        tabel(psp, x + 2 + c * 128, top - 8, [("nr", 8), ("lengte", 18), ("tent", 12), ("ligging (randen)", 88)],
              rijen, rijhoogte=min(5.0, (top - 26) / (per + 1)), kop=2.0, tekst=1.9)


def teken_uitzettabel(psp, x, top):
    LG = "KADER-LEGENDE"
    add_rect(psp, x, 15.0, 636.0, top, "KADER-TITELBLOK")
    add_txt(psp, "UITZETTABEL  –  X = vanaf kopgevel ingang, W = vanaf buitenwand van de tent (in m)",
            (x + 3, top - 4.5), 3.0, LG, align=TA.MIDDLE_LEFT)
    st = sorted(stands(), key=lambda s: s["nr"])
    per = 16
    for c in range(8):
        rijen = []
        for s in st[c * per:(c + 1) * per]:
            x0, x1, w0, w1 = uitzetmaten(s)
            rijen.append([s["code"], f"{m(x0)}-{m(x1)}", f"{m(w0)}-{m(w1)}"])
        tabel(psp, x + 3 + c * 77.5, top - 11, [("stand", 13), ("X", 31), ("W", 30)], rijen,
              rijhoogte=11.0 if False else (top - 11 - 20) / (per + 1), kop=2.2, tekst=2.3)


# ---------------------------------------------------------------------------
# Opbouw
# ---------------------------------------------------------------------------
PLAN_NR = {"ALG": 1, "ELEK": 2, "NOOD": 3, "LOPER": 4, "UITZET": 5}


def bouw(plannen, bestandsnaam):
    doc = nieuw_document()
    msp = doc.modelspace()
    teken_basis(msp)
    teken_algemeen(msp)
    teken_loper(msp)
    if "ELEK" in plannen:
        teken_elektriciteit(msp)
    if "NOOD" in plannen:
        teken_noodplan(msp)
    if "UITZET" in plannen:
        teken_uitzet(msp)
    for p in plannen:
        teken_layout(doc, p, PLAN_NR[p], len(PLAN_NR))
    if "Layout1" in doc.layouts:
        doc.layouts.delete("Layout1")
    if len(plannen) == 1:
        gebruikt = {e.dxf.layer for e in msp} | {"0", "KADER-VIEWPORT"}
        for lay in doc.layouts:
            gebruikt |= {e.dxf.layer for e in lay}
        for naam in list(LAGEN):
            if naam not in gebruikt and not naam.startswith(("BASIS", "ALG", "KADER", "LOPER")):
                doc.layers.remove(naam)
    doc.set_modelspace_vport(height=70, center=(45, 21))
    pad = OUT / bestandsnaam
    doc.saveas(pad)
    return pad


def schrijf_indeling():
    """Gedeelde indeling voor de partnersite."""
    data = dict(
        zones=[dict(code=z["code"], label=z["label"], r=z["r"], soort=z["laag"]) for z in ZONES],
        doorgangen=DOORGANGEN, loper=LOPER, loper_breedte=LOPER_B,
        uitgangen=[dict(code=u[0], wand=u[1], midden=u[2], breedte=u[3], naam=u[4]) for u in UITGANGEN])
    (OUT / "data" / "indeling.json").write_text(json.dumps(data, indent=1))


if __name__ == "__main__":
    meld, fouten = controleer()
    rapport = "\n".join(["CONTROLERAPPORT " + EDITIE + " – " + DATUM, ""] + meld)
    (OUT / "controlerapport.txt").write_text(rapport + "\n", encoding="utf-8")
    print(rapport)
    if fouten:
        raise SystemExit(f"{len(fouten)} fouten gevonden – plannen niet gemaakt")
    print(bouw(list(PLAN_NR), "Careerday_grondplannen.dxf"))
    for p, f in (("ALG", "01_algemeen_grondplan"), ("ELEK", "02_elektriciteitsplan"), ("NOOD", "03_noodplan"),
                 ("LOPER", "04_groene_loper"), ("UITZET", "05_uitzetplan_stands")):
        print(bouw([p], f"Careerday_{f}.dxf"))
    schrijf_materiaallijst()
    schrijf_indeling()
    print("materiaal:", materiaal())
