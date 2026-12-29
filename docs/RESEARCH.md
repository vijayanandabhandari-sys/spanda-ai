# Research and feasibility

Checked on 29 December 2026. "Official" means the detail was read on the office's own or another government site.

## 1. Who is responsible in Lucknow

| Issue | Office | Basis |
|---|---|---|
| Garbage, street cleaning, street drains, most streetlights | Lucknow Nagar Nigam | Its 1533 helpline covers cleaning, garbage, drainage and municipal complaints ([LMC on X](https://x.com/LMC_Lucknow/status/1942065602597691509)) |
| Water supply, leaks, sewers | Jalkal Vibhag, Nagar Nigam | [jklmc.gov.in](https://jklmc.gov.in/) |
| Electricity | MVVNL, a UPPCL company | [mvvnl.in](https://mvvnl.in/) |
| Roads | Nagar Nigam, PWD, LDA or NHAI, depending on the road | A 2024 cave-in in Vikas Nagar was on a PWD road; LMC has said some areas are still with LDA |
| Anything inside the Cantonment | Lucknow Cantonment Board | [Ministry of Defence charter](https://mod.gov.in/dod/sites/default/files/2023-01/doc_2_26423.pdf) |
| Escalation for all of these | Jansunwai (IGRS), CM Helpline 1076 | [upite.gov.in](https://upite.gov.in/Pages/cmhelpline.aspx) |

## 2. Official channels

| Office | Channel | Source |
|---|---|---|
| Nagar Nigam | 1533; WhatsApp 9219902911 to 9219902914; nnlko@nic.in; online form linked from the home page | [Helpline page](https://lmc.up.nic.in/helpline.aspx) |
| Jalkal | 8177054003, 8177054010, 8177054100; points online complaints to Jansunwai | [jklmc.gov.in](https://jklmc.gov.in/) |
| MVVNL | 1912; 1800-410-1912; WhatsApp 7669003409; 1912.uppcl.org (OTP login) | [mvvnl.in](https://mvvnl.in/) |
| NHAI | 1033; Rajmargyatra app | [PIB](https://pib.gov.in/PressReleasePage.aspx?PRID=2310140) |
| LDA | 1800 1800 5000 | [ldalucknow.in](https://ldalucknow.in/) |
| Cantonment | eChhawani portal; 0522-2480037 | [lucknow.cantt.gov.in](https://lucknow.cantt.gov.in/) |
| PWD | HQ 0522-2235315 (official). Toll-free 1800-121-5707 was found only on a third-party site, so the app marks it unconfirmed. uppwd.gov.in could not be read | [umd.nic.in](https://umd.nic.in/uppwd) |
| Jansunwai | Portal needs mobile number, CAPTCHA and OTP | Third-party guide; confirm on the portal |

Third-party sites still list an older MVVNL WhatsApp number (8010924203). The number on MVVNL's own site is used.

**These numbers have not been called or messaged.** Do that once before any public pilot.

## 3. Can complaints be filed automatically?

No open or documented filing API was found for any of these offices. That is an absence of evidence, not proof, so ask each office.

- Jansunwai requires a CAPTCHA and OTP, which SPANDA must not bypass.
- The Nagar Nigam form runs on a vendor platform and its public link carries the vendor's own key. SPANDA does not call that service with it. It sends citizens to the Nagar Nigam home page.
- 1912.uppcl.org requires an OTP login.

So the best legitimate method today is a prepared complaint opened in the citizen's own WhatsApp, phone, email or browser. WhatsApp to Nagar Nigam is the closest to one tap. A web page cannot attach the photo to a WhatsApp link, so the app offers the phone's share sheet for the photo.

## 4. Geographic data

| Need | Found | Decision |
|---|---|---|
| Ward boundaries | None open. DataMeet has no Lucknow file. MIT's 2011 layer needs a login. Nagar Nigam publishes the 2022 delimitation as a [scanned text notice](https://lmc.up.nic.in/pdf/DelimiationfinalNotification31_10_2022HINDI.pdf) without coordinates. UP finished mapping all wards in 2024 but no public download was found | The ward is never guessed. The citizen may pick from the 110 names |
| Municipal limit | None open | Inferred from mapped neighbourhoods and called "likely" |
| District, tehsil | OpenStreetMap | Used as the service area |
| Cantonment | OpenStreetMap military land use, not a legal limit | Triggers a question, never a silent decision |
| Road class | OpenStreetMap, 1,759 segments | NH, SH and MDR numbers suggest an owner |

Next step: ask Nagar Nigam or the UP Directorate of Census Operations for the 2024 ward layer.

## 5. AI model choice

| Option | Size and need | Verdict |
|---|---|---|
| YOLO detector | Small and fast, but needs a labelled dataset covering all six issues; common Ultralytics versions are AGPL-3.0 | Later, if boxes or counting are needed |
| Vision-language model (2B or larger) | Several GB of memory; slow and tight on an 8 GB Mac, and can invent details | Rejected for the pilot |
| CLIP B/16, zero-shot | 87 MB | 91.1% on the test photos |
| **SigLIP B/16, zero-shot** | 99 MB, about 260 MB peak memory, about 200 ms per photo on 2 cloud CPU cores | **Chosen**, 93.8% top choice before the "not sure" rule |

### Measured result (final app rules, 192 photos)

| Photos | Right | Not sure | Wrong |
|---|---|---|---|
| Garbage (21) | 21 | 0 | 0 |
| Potholes (36) | 35 | 0 | 1 |
| Manholes (41) | 40 | 0 | 1 |
| Water leaks (42) | 39 | 2 | 1 |
| Public property (11) | 9 | 2 | 0 |
| Unrelated photos (41) | 36 | – | 5 |
| **All (192)** | **180 (93.8%)** | **4** | **8** |

Read this with care:

- The photos come mainly from a public Hugging Face set (`anshumanshahu/Civic_Issues`, no stated licence, so not included here). Many are clean stock images and some are near-duplicates. Expect lower accuracy on Lucknow phone photos.
- Prompts and thresholds were set while looking at this same set.
- Manhole photos count as right for drainage, road damage or public property.
- Streetlights had no test set. The app always asks the citizen to confirm them.
- 5 of 41 unrelated photos were read as an issue, so the citizen's check before sending matters.

Speed on an M1 Pro was not measured.

Text is understood with a Hindi, English and Hinglish word list, checked on 20 sample sentences. Voice uses the browser's speech service, which may send audio to the browser maker.

## 6. Feasibility

| Goal | Feasible now? |
|---|---|
| Recognise the six visual issues | Yes, with confirmation |
| Know the exact locality and road | Yes |
| Know the ward | No, until the boundary layer is obtained |
| Know the road owner | Partly: numbered roads are suggested, others need a question |
| File without the citizen acting | No, needs an agreement with each office |
| Follow official status automatically | No. The citizen records updates |
| Run at zero cost on an 8 GB Mac | Expected yes, from the measured memory use |
