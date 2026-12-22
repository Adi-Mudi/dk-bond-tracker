# Incident note — <date> <short title>

Version: 0.1.0-dev.1+first-incident-note · one file per incident, kept with the release record (Issues & Gate record, SEC-10)

- Severity: Sev0 / Sev1 / Sev2 / Sev3 (observability-design response_2026_12.decisions.severity) · declared by: the Developer · at: <time, IST (UTC+05:30)>
- Status: investigating / identified / monitoring / resolved
- Started at (best estimate, IST): <time>
- Detected at: <time> — time to detect = detected − started
- Resolved at: <time> — time to restore = resolved − started
- Alert or report that started it: <alert name / owner noticed>
- Mitigation taken first: <what, when>
- Evidence: <file list with sha256, date, device, taken by — chain of custody, errors-detail S9-L5-7.13>

## Timeline (IST)
| Time | What happened / what was done |
|---|---|

## Status lines (plain language, no internals, time with zone)
- Investigating: "Since <time IST> the app <cannot …>. Your saved data is safe / being checked."
- Identified: "We found the cause: <plain words>. A fix is being made."
- Monitoring: "A fix was installed at <time IST>. Watching that it holds."
- Resolved: "Fixed at <time IST>. <what changed>."

## Close
- Postmortem needed? yes when Sev0–Sev2, > 20 % of a budget, data loss, manual data repair or a missed detection (docs/operations/postmortems/postmortem.md).
