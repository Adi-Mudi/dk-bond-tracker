# Security Policy

## Report a weakness

Please report it privately, not in a public issue:

1. Open https://github.com/Adi-Mudi/dk-bond-tracker/security/advisories/new (or the **Security** tab, **Report a vulnerability**).
2. Say what you found, how to repeat it, and which version you used.

Only the maintainer sees the report. You get a first answer within 7 days. We repair the weakness first and then publish it, with your name if you want that.

How fast we repair a confirmed weakness, counted from the first answer:

- already used by attackers, and the weak part can be reached from the internet: within 3 days
- critical, or already used by attackers: within 7 days
- high: within 30 days
- medium: within 90 days
- low: with the next planned release

If we need longer, we tell you why and when. After the fix we publish a security advisory on GitHub.

Never send real bond data, account data, passwords or keys.

## Supported versions

Only the newest release is supported ([decision](docs/adr/0037-five-old-decisions.json)). A weakness is repaired in the next release; older ones get no repair.
