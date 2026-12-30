# Stakeholders — DK Bond Tracker

| | |
|---|---|
| Version | 0.1.1 · 2026-12-28 · PROVISIONAL (final signature at step 6.2) |
| Owner | the Developer |
| Sources | `design/backend/inputs/inputs.json` (stakeholders); `design/db/inputs/inputs_baseline.json` §2; security design (roles) |

One person is the sponsor, the product owner, the only user and the builder. Several roles therefore land on the same person; each role is still named, so that every review has a clear owner.

| Group | Who | Role | Interest | Influence | Contact |
|---|---|---|---|---|---|
| Owner and user | the Developer | sponsor, product owner, only user, signer | correct money data, privacy, a simple app, decisions written down | decides everything | GitHub account of the repository |
| Builder | Claude (AI), under the Developer's approval | writes requirements, designs and code; never approves its own work | clear and testable rules | proposes only | this repository |
| Auditors | AGY (first) and Kimi (last) (AI; OpenCode until 2026-12-22) | read-only checks of every batch | every check backed by evidence | can block a batch (FAIL) | Herdr terminals |
| Security | the Developer as approver; AGY as read-only security reviewer | reviews requirements that touch security | ASVS L2, no secrets in the database or logs | blocks a release on a high finding | as above |
| Privacy | the Developer (self-assessed) | reviews data and consent requirements | no personal data leaves the phone | as above | as above |
| Accessibility | the Developer, with 200 % text | reviews accessibility requirements | WCAG 2.2 AA, adopted voluntarily | as above | as above |
| Operations and support | the Developer, on the phone and through the Feedback page | restart, logs, feedback | clean start after a crash, small logs, feedback delivered | as above | as above |
| Legal | the Developer (self-assessed) | marks each law as applying or not (`problem.md`) | no law broken | as above | as above |
| Outside data sources | NSDL, CDSL, NSE, BSE, five rating agencies, RBI, SEBI | provide public facts; not consulted | their terms of use are respected | can change or block their pages (ARCH-R-05) | their public websites |

## Groups that were not asked, and why

- **Other users:** there are none. The app has one owner and no accounts (product scope).
- **People who use assistive technology:** the owner is the only user and is represented by the accessibility checks (200 % text, Switch Access, Voice Access in the Test Plan §9.3). TalkBack is retired since 2026-12-28: the owner does not use it.
- **A compliance officer:** none exists. The owner self-assesses (`design/db/inputs/inputs_baseline.json` §2).
