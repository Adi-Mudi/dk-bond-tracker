# build

Build records, in JSON, checked by `tools/build-plan/check_build_records.py`.

- `build-plan.json`: the plan, with milestones, risks, conditions, RACI, training and signatures as lists
- `feature-order.json`: all 236 features in build order, each with its status
- `stepN-checklist-status.json`, `stepN-gate.json`: points and gate of steps 1 to 4 (numbers of tools kit 2.5.557: step 3 is Protect the source, step 4 is Foundation)
- `foundation.json`: the parts of the foundation and how a feature uses them
- `standards-register.json`: standards cited by the checklists (generated)
- `feature-order.md`: a pointer only, because a locked database document cites that name
