# build

Build records, in JSON, checked by `tools/build-plan/check_build_records.py`.

- `build-plan.json`: the plan, with milestones, risks, conditions, RACI, training and signatures as lists
- `feature-order.json`: all 235 features in build order, each with its status
- `stepN-checklist-status.json`, `stepN-gate.json`: points and gate of steps 1 to 3
- `foundation.json`: the parts of the foundation and how a feature uses them
- `source-policy.json`: how the source is protected on GitHub: branches, merge, tags, the key of the version job
- `standards-register.json`: standards cited by the checklists (generated)
- `feature-order.md`: a pointer only, because a locked database document cites that name
