# Partner Directory (live app)

Backup of the live team app at https://recuties-partner.web.app (Firebase project `recuties-partner`).

- `index.html` is the full app: one file with all HTML, CSS and JavaScript.
- It loads `vendor/xlsx.full.min.js` (SheetJS) from the hosting folder; that file is not in this repo.
- Data lives in Firestore, login via Firebase Auth, documents in Firebase Storage.
- Open with `?demo` (e.g. `index.html?demo`) to run in local mode without touching the shared database.

The first commit of this folder is an exact copy of the live version saved on 7 Dec 2026.
Nothing is deployed to Firebase from this repo; deploying stays a manual step.
