# Career Day 26–27 – grondplannen (AutoCAD)

Twee tenten van **20 m × 90 m** op het Sint-Pietersplein (Gent) met een **tussengang van 2 m**.
Indeling en standposities komen van het grondplan **Career Day 25–26** (stad Gent, 17/02/2026), aangepast
voor 26–27: **fastlanes**, **koffiecorners** en doorgangen enkel aan de uiteinden → **124 stands**.

## Bestanden

| Bestand | Inhoud |
|---|---|
| `Careerday_grondplannen.dxf` | **Hoofdbestand**: alles in één tekening, 5 layouts (A1, 1:150) |
| `Careerday_01` … `_05_*.dxf` | Elk plan als apart bestand |
| `preview/*.pdf` | Voorbeeldafdruk van elk blad |
| `materiaallijst_elektriciteit.csv` | Paddenstoelen, kattekoppen, kabels per lengte, kabelbruggen + detail per kabel |
| `controlerapport.txt` | Automatische controle van alle maten (zie onder) |
| `genereer_grondplannen.py` | Maakt alle plannen (`pip install ezdxf`) |
| `elek_routing.py` | Kabeltracés rond de loper, plaatsing van de paddenstoelen |
| `regulariseer_stands.py` | Maakt nette uitzetmaten van de standen van vorig jaar |
| `data/stands.json` · `data/indeling.json` | Gedeelde data (ook gebruikt door de partnersite) |

Openen: de `.dxf` gewoon openen in AutoCAD, daarna `SAVEAS` → `.dwg`.

## De 5 bladen (layouts)

| Blad | Voor wie | Wat staat erop |
|---|---|---|
| 01 Algemeen grondplan | iedereen | stands, zones met afmetingen, fastlanes, koffiecorners, doorgangen, hoofdmaten |
| 02 Elektriciteitsplan | elektricien | 4 hoofdborden, paddenstoelen (+ tabel), kattekoppen, kabels in kleur per lengte, kabellengte in elke stand, kabelbruggen |
| 03 Noodplan | veiligheid | uitgangen + breedte, vluchtpijlen langs de gangen, blussers, EHBO/AED, verzamelplaats |
| 04 Groene loper | opbouwploeg | 35 genummerde stroken met snijlengte + snijlijst + legvolgorde |
| 05 Uitzetplan stands | opbouwploeg | rode uitzethoek + maten in elke stand, maatlat langs de wanden, tabel met alle 124 stands |

**Maten op de bouwplaats**: `X` = afstand vanaf de kopgevel aan de ingangszijde, `W` = afstand vanaf
de buitenwand van de eigen tent (tent 1: noordwand/kerkzijde, tent 2: zuidwand).

## Controles (`controlerapport.txt`, bij elke run)

- geen overlappende stands, alle stands binnen de tent, wandstands exact 0,30 m van de wand
- groene loper: overal **min. 0,50 m** van de stands, niet in zones, door de tussengang alleen via de doorgang
- loper: 35 stroken = **334,9 m × 2,00 m = 669,8 m²** (+ ± 5 % snijverlies)
- fastlanes: 1,40 m vrij, geen stands of loper erin (enkel kruising aan de oostelijke doorgang)
- geen enkele kabel op de loper of in/voor een deur; alle 143 aansluitingen met kabel ≤ 15 m; 4 kabelbruggen over de fastlanes
- uitgangen niet geblokkeerd; langste loopafstand vanaf een stand tot een uitgang ± 28 m
- blussers zo geplaatst dat elke plek binnen 15 m van een blusser ligt

Wat ik heb rechtgezet tegenover de vorige versie:

- **Standposities**: afleesfouten van 3 tot 37 cm uit de PDF zijn rechtgezet. Een stand verschuift
  daardoor maximaal 16 cm.
- **Gangen**: alle gangen tussen de eilanden zijn nu 3,00 m breed.
- **Loper**: lag soms op 0,40 m van een stand, nu overal minstens 0,50 m.
- **Doorgang**: de doorgang in de tussengang stond niet getekend.
- **Kabels**: één voedingskabel lag vóór de ingangsdeur.
- **Vluchtpijlen**: wezen in vogelvlucht naar de uitgang, nu volgen ze de gangen.

## Partners en medewerkers (aangepast na feedback 27/11)

- **Fastlanes** (1,40 m): in elke tent langs de wand aan de tussengang. Het is een snelle route voor partners en
  medewerkers, los van de loper.
  - Tent 1: van X 20,9 tot 80,0. Tent 2: van X 17,7 tot 80,0.
  - Om plaats te maken staat de standrij langs de tussengang nu 1,40 m van de wand (was 0,30 m). Meer kan niet
    zonder stands te schrappen: de loper moet tussen die rij en de eilanden blijven passen.
- **Koffiecorners**: in elke tent één, van X 58,5 tot 69,4 (10,9 × 2,0 m), aan de fastlane.
  - Stands 38, 54, 93 en 109 vervallen. De andere stands houden hun nummer.
- **Doorgangen** tussen de tenten: enkel aan de uiteinden.
  - West: X 0,5–4,5 (inkom ↔ logistiek).
  - Oost: X 80–85 (bezoekers + loper).
  - De tussengang zelf is gesloten.
- **Partner lounge** (11,5 × 6,5 m) blijft naast de bar en de logistiek.
- **CV-screening en photobooth** schuiven 1,1 m van de wand, zodat de fastlane in tent 2 doorloopt tot aan de loading bay.

## Lagen

| Groep | Lagen |
|---|---|
| `BASIS-` | TENT, TENT-DOORGANG, TENT-PALEN, STRAMIEN, STRAMIEN-TEKST, OMGEVING, OMGEVING-TEKST |
| `ALG-` | STANDS, STANDS-ARCERING, STANDNUMMERS, ONTHAAL, CATERING, ZONES, RECRUITER (koffiecorners/lounge), FASTLANE, LOGISTIEK, SANITAIR, ZONES-TEKST, INGANGEN-TEKST, MAATVOERING |
| `ELEK-` | HOOFDVOEDING, PADDENSTOELEN, KATTEKOPPEN, KABEL-05M (blauw), KABEL-10M (oranje), KABEL-15M (paars), KABEL-40M (rood), KABELLENGTE, KABELBRUGGEN, VERLICHTING, TEKST |
| `LOPER-` | GROENE-LOPER, RAND, AS, STROKEN, TEKST |
| `NOOD-` | UITGANGEN, VLUCHTWEGEN, NOODVERLICHTING, BLUSMIDDELEN, EHBO, VERZAMELPLAATS, HULPDIENSTEN, HOOFDSCHAKELAAR, TEKST |
| `UITZET-` | HOEKPUNT, MATEN, MAATLAT |
| `KADER-` | TITELBLOK, LEGENDE, VIEWPORT (niet plotten) |

Elke laag heeft een omschrijving in de Layer Properties Manager. Elke layout heeft één vergrendelde viewport.
De lagen van de andere plannen zijn daarin bevroren (VP Freeze) en de ondergrond staat in het grijs (VP-kleuroverride).

## Nog te bevestigen

- de plaats van de pleinaansluitingen (ELEK+W, ELEK-doorsteken)
- de verzamelplaats en de brandkraan, met stad Gent
- de staanders van de tentverhuurder (nu h.o.h. 5 m)
- de voorgestelde **uitgang 2** in tent 2: een bezoekersuitgang bij het einde van de loper

## Aanpassen

- **Posities**: pas `data/stands.json` aan, of de lijsten `ZONES`, `LOPER`, `UITGANGEN` en `DOORGANGEN`
  bovenaan het script.
- **Plannen opnieuw maken**: draai `python3 genereer_grondplannen.py`. Het script stopt als de controle een fout vindt.
- **Voorbeeld-PDF's**: draai `python3 maak_preview.py Careerday_grondplannen.dxf preview`.
