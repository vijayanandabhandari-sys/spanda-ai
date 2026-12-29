# Risk register

| Risk | Likelihood | Impact | What is in place | Still needed |
|---|---|---|---|---|
| Complaint goes to the wrong office | Medium | High | Reasons shown, questions below 0.7, citizen can change it | Review routing with Nagar Nigam and PWD |
| An office changes its number | High | High | Source and check date on every contact | Recheck monthly; call each number before launch |
| Citizens think SPANDA filed the complaint | Medium | High | Three separate states; success needs a number | Test the wording with real users |
| A mistyped or false reference number | Medium | Medium | Labelled as entered by the citizen and unchecked | Official status lookup |
| Someone enters another person's email as the reply address | Medium | Medium | One email per office per report, daily limits, no copy sent to that address | Verify the address with a code before launch |
| An office ignores or filters the emails | High | Medium | Never shown as registered without a number | Send from a proper domain with SPF and DKIM; agree the address with the office |
| Photo misread | Medium | Medium | "Not sure" result, citizen confirms | Test on 200 or more Lucknow photos |
| Faces or number plates in photos | High | Medium | Photos are private and stripped of metadata | Automatic blurring |
| Spam or false reports | Medium | High | Rate limits, duplicate check, no automatic filing | Phone verification |
| Wrong inferred city limit | Medium | Medium | Called "likely"; Cantonment asks | Official boundary layer |
| OpenStreetMap blocks heavy use | High at launch | Medium | One request a second, cache, offline mode | Own tile and geocoding service |
| Personal data law (DPDP Act) | Certain at launch | High | Minimal data, consent, deletion | Legal review, privacy notice, retention policy |
| Server loses its key file | Low | High | `SPANDA_SECRET_KEY` supported | Backups |
