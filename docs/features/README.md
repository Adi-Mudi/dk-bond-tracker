# Feature Specs

**Reserved** (ADR-003 / DOC.14): one file per feature when implementation starts:

```
FEAT-001-[name].md
```

- ID is allocated once in `planning/feature-inventory.html` and referenced by FCM, RTM, global PRD/RTM.
- Until a feature is built, **PSRS JSON** in `docs/requirements/` remains the requirement source.
- Checklist name `docs/specs/` maps to this folder (`docs/features/`) per project ADR — do not create a parallel `docs/specs/` tree.
