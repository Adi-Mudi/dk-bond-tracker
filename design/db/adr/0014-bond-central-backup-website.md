# ADR-0014 — Bond Central, the backup of NSDL India Bond Info (CR-025)

- Status: accepted by the Developer, 2026-12-25 ("we need an alternative for India bond info … rating is most important", "Yes, add"); final signature at the end (PROVISIONAL)
- Context: the protection wall of NSDL India Bond Info cuts the engine at times. Only that website told "Unrated" and "Secured or unsecured" for every bond, so an unrated bond showed "Not known".
- Decision:
  1. Bond Central (bondcentral.in, started by SEBI in 2025, run by the association of the online bond platforms) is the 13th website, with its own engine.
  2. Merge order DS-03: NSDL India Bond Info, Bond Central, NSDL, CDSL, NSE, BSE, CRISIL, Acuite, ICRA, CARE, India Ratings, RBI, SEBI. Both are asked at the same time.
  3. The row goes into database version 2, which is not released.
- Rejected: Scrapy (cut at the same moments, 3 of 3), tools that hide who asks (they go around the protection of the website), the details page of CDSL (a captcha since December 2026).
- Consequences: Bond Central does not have every bond (18 of 30 chosen by chance), names one rating agency for a bond and has no written permission. Then the rating agencies and "Not known" remain.
