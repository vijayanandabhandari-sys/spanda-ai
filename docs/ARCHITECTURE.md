# Architecture

    Phone browser (React PWA)
        │  same-origin JSON, private session cookie
    FastAPI
        ├─ vision.py      photo → issue (SigLIP, ONNX Runtime, CPU)
        ├─ nlp.py         words → issue, severity with named reasons
        ├─ geo.py         point → locality, road class, city limits (Shapely + optional Nominatim)
        ├─ routing.py     issue + place → ranked offices, reasons, questions
        ├─ complaint.py   stored facts → Hindi and English letter
        ├─ submission.py  letter + channel → handoff, official API, or simulator
        └─ models.py      SQLAlchemy: SQLite now, PostgreSQL later
    data/<city>/          offices, channels, rules, boundaries, roads, wards

## Report flow

1. `POST /api/issues`: the photo is decoded, rebuilt as a clean JPEG and classified. Saved GPS in the photo is offered, never applied silently.
2. `PUT /api/issues/{id}/location`: finds the place and routes the issue.
3. `PATCH /api/issues/{id}`: citizen corrections. Any change discards the prepared letter.
4. `POST …/prepare`: refuses while the issue, place or office is unconfirmed. Also looks for duplicates.
5. `POST …/confirm`: needs explicit consent. The only route to a submission.
6. `POST …/sent`: the citizen adds the official number.

The four progress steps on screen follow these requests. None is timed or faked.

## States

| Submission | Condition |
|---|---|
| Ready to submit | Letter prepared, nothing sent |
| Manual action required | Handed to the citizen |
| Submission successful | A reference exists. The database rejects a success without one, and rejects a simulator reference that is not marked simulated |

Complaint status is separate: draft, awaiting confirmation, submitted, acknowledged, in progress, resolved, rejected, needs attention. Every change records who made it. Dashboard staff must write the basis for each change.

## Routing

`city.json` holds candidate offices per issue. Road damage uses the nearest mapped road within 25 m, plus GPS error up to 25 m:

| Mapped road | First suggestion | Asks the citizen? |
|---|---|---|
| NH or expressway | NHAI, then PWD | Yes |
| SH or MDR | PWD | No |
| Unnumbered main road | PWD, Nagar Nigam or LDA | Yes |
| No main road | Nagar Nigam, then LDA | Yes |

Below 0.7 confidence the app asks. The confidence values are hand-set judgements, not measured probabilities, so the interface never shows them. Outside likely city limits or inside the Cantonment, city offices are marked down and the citizen chooses.

## Database (17 tables)

users, sessions, cities, wards, jurisdiction_boundaries, authorities, departments, complaint_channels, routing_rules, issues, locations, evidence, submissions, status_history, duplicate_links, issue_support, audit_logs. Location and identity live apart from the issue so public queries never load them.

## Duplicates

Same issue, within 75 m and 30 days, still open. Photo similarity ranks matches. The citizen sees distance and date only, and may add support or continue.

## Security and privacy

- Guest sessions by default. Optional accounts use Argon2id. Tokens are stored hashed. Emails and names are encrypted.
- Changes need a custom header plus a SameSite cookie. Size limits, strict image formats, rate limits and a content security policy are on.
- Only the owner can open a report. Staff photo views are logged.
- The public map is opt-in and shows counts per 500 m square. A square can hold a single report, so consider a minimum of 3 before launch.
- A citizen can delete one report or everything.

## Technology decisions

| Choice | Why | Change when |
|---|---|---|
| SQLite | No setup | More than one server or real traffic: PostgreSQL |
| Shapely in memory | One city is about 2,000 shapes | Several cities: PostGIS |
| Word lists for language | Instant, explainable, never invents facts | Real reports show gaps: a multilingual classifier |
| Fixed letter templates | An official complaint must contain only confirmed facts | |
| Leaflet and OSM tiles | Free | Public launch: OSM's shared tiles and geocoder are for light use, so host your own or use a provider |

## Add a city

1. Create `data/<city>/` with `city.json`, `wards.json` and three GeoJSON layers. `scripts/build_lucknow_data.py` shows how to build the layers.
2. Give every channel a source and a check date. The tests enforce this.
3. Start with `SPANDA_CITY=<city>`. One city per server today; the tables already carry a city id.

## Email

`EmailConnector` runs only when a mail server is set, the citizen confirmed, and they gave a reply address. The photo is attached and replies go to the citizen. The report becomes "submitted", but the submission stays "manual action required" until a number arrives. A failed send falls back to a draft. Each office is emailed once per report, with daily limits per person, address and server.

## Add an official API

Write a connector with `submit(channel, complaint)` that returns the reference the office issued with `reference_source="official_api"`, then register it in `OFFICIAL` in `submission.py`. The interface already handles that state.
