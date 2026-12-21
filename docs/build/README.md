# build

Build records, in JSON, checked by `tools/build-plan/check_build_records.py`.

- `build-plan.json`: the plan, with milestones, risks, conditions, RACI, training and signatures as lists
- `feature-order.json`: all 235 features in build order, each with its status
- `step1-checklist-status.json`, `step1-gate.json`: step 1 points and gate
- `standards-register.json`: standards cited by the checklists (generated)
- `feature-order.md`: a pointer only, because a locked database document cites that name
