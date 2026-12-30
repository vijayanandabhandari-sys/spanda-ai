# Live demo walkthrough (about 3 minutes)

For judges or a screen recording. Run `./run.sh`, open http://localhost:8000 at phone size.

1. `/demo` > Garbage (photo): issue recognised, place found, Nagar Nigam suggested with reasons, Hindi + English letter, hand-off to the official channel. References start with `DEMO-`.
2. `/demo` > Pothole: the mapped district road makes SPANDA suggest PWD and ask the citizen to confirm.
3. `/demo` > No water (words only, Hindi or English): routed to Jalkal.
4. `/demo` > Streetlight: SPANDA asks whether it is really not working; it never assumes from a photo.
5. `/demo` > Power cut with a sparking transformer: routed to MVVNL.
6. `/staff` dashboard and map (simulated data, labelled), then Departments with each contact's source and check date.

What to say about accuracy: zero-shot SigLIP, 180 of 192 test photos right (93.8%), mostly public stock images, so expect lower on Lucknow phone photos. The citizen confirms before anything is sent, and "registered" appears only with the office's own number.
