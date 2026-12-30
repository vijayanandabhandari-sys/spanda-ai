# SPANDA AI (स्पन्द)

One photo. One action. Better cities. Pilot city: Lucknow.

A citizen takes a photo or describes a problem. SPANDA recognises the issue, finds the place, works out which office is responsible, writes the complaint in Hindi and English, and takes the citizen to that office's official channel. It then tracks what happens.

## Demo

- Concept film (1 min 49 s): https://drive.google.com/file/d/1qW8pKivMncz6qmE2gayI5MapA5QIQF2g/view. Animated, with some scenes marked as an illustrative future outcome. It is not a screen recording of the app.
- Pitch deck: [docs/hackathon/SPANDA_AI_HackUP2026_deck.pdf](docs/hackathon/SPANDA_AI_HackUP2026_deck.pdf)
- To see the working app, run `./run.sh` and open http://localhost:8000/demo for the five labelled demonstrations.

## Run it

Needs Python 3.11 or newer. The web interface is already built, so Node is not required.

    ./run.sh

Open http://localhost:8000. The first run downloads the packages and a 99 MB vision model, and adds simulated data for the dashboard.

Create a dashboard login, then open http://localhost:8000/staff:

    cd backend && .venv/bin/python scripts/create_admin.py you@example.com

## Email

City and state departments have an email option. By default SPANDA opens a filled-in draft in the citizen's own email app; they attach the photo and press send.

To let SPANDA send the email itself, photo included, copy `.env.example` to `.env`, fill in a mailbox made for the project, and restart. Replies go to the citizen's address. Demonstrations never send email. Before a rehearsal with a real mailbox, use the demo screens, because a normal report emails the real office.

| Department | Address | Source |
|---|---|---|
| Nagar Nigam | nnlko@nic.in | Official |
| MVVNL | 1912@mvvnl.org | News report from June 2025, marked unconfirmed in the app |
| Jalkal, PWD, LDA | jansunwai-up@gov.in, the state grievance cell | Government site. No verified complaint address was found for these offices |
| NHAI, Cantonment Board | None | No verified address found. Use 1033 or eChhawani |

## What is real and what is simulated

| Part | Status |
|---|---|
| Photo recognition, text understanding, location, routing, complaint writing | Real, runs on your machine |
| Contacts for each office | Real, each with its source and the date it was checked |
| Filing with a government office | The citizen completes the last step by WhatsApp, phone, email or portal, or SPANDA emails it for them. No open filing API was found |
| "Complaint registered" | Shown only when the citizen enters the number the office gave them |
| `/demo` screens and the seeded dashboard data | Simulated, labelled everywhere, references start with `DEMO-` |

## Development

    cd backend && .venv/bin/pip install -r requirements-dev.txt && .venv/bin/python -m pytest
    cd backend && .venv/bin/python -m uvicorn app.main:app --reload     # API on :8000
    cd frontend && npm install && npm run dev                           # interface on :5173
    cd frontend && npm run build                                        # served by the API afterwards

API reference: http://localhost:8000/api/docs

| Setting | Default | Meaning |
|---|---|---|
| `SPANDA_DATABASE_URL` | SQLite in `backend/storage` | Any SQLAlchemy URL, such as PostgreSQL |
| `SPANDA_SECRET_KEY` | generated file in storage | Encrypts names and emails. Back it up |
| `SPANDA_GEOCODER` | `nominatim` | `offline` sends no coordinates to OpenStreetMap |
| `SPANDA_DEMO_MODE` | `true` | Set `false` in production |
| `SPANDA_SECURE_COOKIES` | `false` | Set `true` behind HTTPS |

Phones allow location and voice only over HTTPS (or on localhost). To try it on a phone, put it behind an HTTPS address.

## Documents

- [docs/RESEARCH.md](docs/RESEARCH.md): Lucknow offices, channels, data, AI models, feasibility
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): design, database, routing, adding a city or an official API
- [docs/RISKS.md](docs/RISKS.md): risk register
- [DEVELOPMENT_LOG.md](DEVELOPMENT_LOG.md): what is done, tested and left

## Credits

Map data © OpenStreetMap contributors, ODbL 1.0 (`backend/data/lucknow/*.geojson` is a derived database under the same licence). Vision model: SigLIP base patch16-224, Apache-2.0, ONNX conversion by Xenova. Typeface: Anek Devanagari, SIL OFL.

Demo photos, resized, from Wikimedia Commons: `garbage.jpg` "Garbage heap in Batla House, New Delhi, 18 June 2024" by Aafi, CC BY-SA 4.0. `pothole.jpg` "Newport Whitepit Lane pot hole" by Editor5807, CC BY 3.0. `streetlight.jpg` "Light pole at Mall Road, Mussoorie" by Harshanh, CC BY-SA 3.0. None was taken in Lucknow.
