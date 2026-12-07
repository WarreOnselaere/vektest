# Van Google Sheets naar Excel / OneDrive: waar moet het veranderen?

Stand van zaken (december 2026): alle inzendingen gaan nog naar een **Google Sheet** via een
Google Apps Script-web-app. Beide pagina's draaien zolang `ENDPOINT` leeg is in **demomodus**,
dus er is nog niets live gekoppeld. Hieronder staat welke stukken code aan Google hangen,
zodat de overstap naar Excel in OneDrive/SharePoint later gericht kan gebeuren.

## Wat nu met Google praat

| Plaats | Wat het doet | Richting |
|---|---|---|
| `matchquiz/apps-script/Code.gs` | `doPost`: bewaart bedrijfsprofielen (tabblad *Bedrijven*) en anonieme studentresultaten (*Studenten*). `doGet?actie=bedrijven`: levert zichtbare bedrijven aan de quiz. `maakStatistiek`: telling per bedrijf. | lezen + schrijven |
| `matchquiz/quiz_template.html`, `CONFIG.ENDPOINT` | `fetch(ENDPOINT + "?actie=bedrijven")` bij het laden; `POST` bij elk studentresultaat en elk bedrijfsformulier | lezen + schrijven |
| `partnersite/apps-script/Code.gs` | `doPost`: bewaart standkeuzes van partners; `doGet`: geeft bezette stands terug; `maakOverzicht` | lezen + schrijven |
| `partnersite/site_template.html`, `CONFIG.ENDPOINT` | `POST` van de standkeuze | schrijven |
| `matchquiz/README.md`, `partnersite/README.md` | De stappen onder "Live zetten" beschrijven de Google Sheet | documentatie |

De grondplannen (`careerday/`) en de gedeelde standdata (`careerday/data/*.json`) hangen **niet** aan Google.

## Mogelijke vervanging in de Microsoft-wereld

1. **Microsoft Forms naar Excel in OneDrive** (geen code): het eenvoudigst voor het bedrijfsformulier en de
   standkeuze, maar je verliest de eigen vormgeving, de matchscore en het grondplan op de pagina.
2. **Power Automate-flow met HTTP-trigger naar een Excel-tabel** ("When an HTTP request is received" en
   "Add a row into a table"). De pagina's blijven zoals ze zijn; alleen `ENDPOINT` wijst naar de flow-URL.
   Voor het lezen (bedrijvenlijst voor de quiz, bezette stands) komt er een tweede flow die de tabel als JSON teruggeeft.
   Let op: de HTTP-trigger vraagt een **Power Automate Premium**-licentie. Na te gaan welke licentie het team heeft.
3. **Microsoft Graph-API** via een kleine eigen backend (bv. Azure Function) die in een Excel-werkmap schrijft.
   Het meest flexibel, maar vraagt een app-registratie in Entra ID en onderhoud.

Wat in elk geval verandert in de pagina's:

- `POST` gebeurt nu met `mode: "no-cors"` en form-data (een eigenaardigheid van Apps Script). Met een flow
  of API wordt dat gewoon JSON met CORS; de controle op het antwoord moet dan mee aangepast worden.
- De `doGet`-functies (bedrijvenlijst, bezette stands) hebben een equivalent nodig, anders werkt de
  quiz enkel in demomodus.
- De kolommen uit `KOP_B` en de tabbladen *Bedrijven* / *Studenten* worden Excel-**tabellen** met dezelfde kolommen.

Nog niets hiervan is omgebouwd: eerst kiezen welke route (1, 2 of 3) past bij de licenties van het team.
