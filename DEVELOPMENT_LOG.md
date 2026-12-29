# Development log

## 29 December 2026: email

- Added an email route for the city and state departments (not NHAI or the Cantonment Board), and optional sending from SPANDA's own mailbox with the photo attached.
- Tested with a fake and a local mail server. No email was sent to any office.
- MVVNL's address comes from a news report that also lists an older WhatsApp number, so it needs checking.

## 29 December 2026: version 0.1

### Completed

All eleven modules in the plan: interface, reporting, upload, photo recognition, location, Lucknow registry, routing, complaint writing, submission engine, tracking, dashboard. Also accounts, duplicates, voice input, installable app shell, five demonstrations.

### Tested

- Automated tests pass: language, severity, routing, location, complaint text, image safety, privacy, accounts, deletion, staff rules, rate limits.
- In a real browser at phone size: photo to reference number, Hindi text with location refused, Cantonment question, all five demonstrations, resume, edit, resolve, delete, lost connection.
- Dashboard, map and departments at desktop size.
- Automated WCAG 2 A and AA checks (axe) found no violations on the 10 screens checked. This does not replace a test with a screen reader.
- Photo recognition on 192 photos: see docs/RESEARCH.md.

### Not tested

- A Mac, a physical phone, or live voice input.
- Sending to any government number. Nothing was sent during development.
- PostgreSQL. Load or penetration testing.

### Bugs found and fixed

- Boundary search for "Lucknow" also returned two places in Australia. The build now uses exact ids.
- Requests without a body were refused, which broke deletion.
- The Cantonment was routed to Nagar Nigam.
- Demonstration references were labelled "official complaint number".
- The home screen pulse did not show because of a clash with a built-in style name.
- tokenizers 1.0 changed its interface, so the development tools pin an earlier version.

### Decisions

- No complaint is filed automatically, because no authorised way was found.
- A streetlight in a photo is never assumed broken.
- Uploaded photos do not use the phone's current location automatically. Camera photos do.
- "Low" severity is shown in the app but left out of the letter, so it cannot be used to delay action.
- The ward stays unknown until a real boundary layer is available.

### Remaining, in order

1. Call or message each listed channel once and record the result.
2. Collect 200 or more Lucknow photos with permission, measure, then tune.
3. Ask Nagar Nigam for a filing API and the ward layer.
4. Blur faces and number plates.
5. Phone verification, privacy notice, minimum count on the public map.
6. PostgreSQL with migrations, own map tiles, HTTPS hosting.

### External dependencies

OpenStreetMap tiles and Nominatim (at run time), Hugging Face (one model download), the browser's speech service (voice only).
