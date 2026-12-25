# ADR-0015 — India Bonds, Grip, EZBond and GoldenPi (CR-026)

- Status: accepted by the Developer, 2026-12-25 ("Could you make it work India bonds", "we need Grip, GoldenPi, EZBond … also database contract"); final signature at the end (PROVISIONAL)
- Context: with NSDL India Bond Info cut and NSDL down, 26 of 33 bonds chosen by chance had a rating.
- Decision:
  1. Four websites more, each with its own engine: 17 in all. NSE also gives its list of rating disclosures.
  2. Merge order DS-03: NSDL India Bond Info, Bond Central, India Bonds, NSDL, CDSL, NSE, BSE, CRISIL, Acuite, ICRA, CARE, India Ratings, Grip, EZBond, GoldenPi, RBI, SEBI.
  3. Grip, EZBond and GoldenPi come after the rating agencies: they only fill gaps. For INE04UP07162 they still said BBB while the rating was C.
  4. The rows go into database version 2, which is not released.
- Rejected: deleting the cookies to get past the sign-in page of India Bonds (one bond is free, then an account is asked); hiding who asks (the engines tell the real name of the app); the closed interfaces of the websites (/api/ is not allowed for robots at EZBond).
- Consequences: India Bonds gives one bond per start of the app, then it is left alone for a day; 16 of 16 bonds chosen by chance had a rating without it. the terms of use of India Bonds, Grip, EZBond and NSE forbid automatic reading; those of GoldenPi were not read. The Developer knows this and ordered the engines. A website that refuses is switched off in its source.json (DC-010).
