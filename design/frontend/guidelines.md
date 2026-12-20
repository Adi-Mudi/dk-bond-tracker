# Guidelines — routing map

Living doc · 2026-11-29. The RULES live in one place each — this page routes to them (source-vs-mirror: fix the source). When a guideline migrates into this folder (developer-ordered, DOC.15), the route is replaced by the copy in the same commit.

| Guideline area | Source of truth today | Route |
|---|---|---|
| Essentials (loading patterns, empty/error states, forms, a11y bars — E0–E17) | `design/frontend/stitch/confirmed/essentials/app_essentials.html` | § Essentials |
| Component library rules (what goes in shared kit, variants-not-copies, testing gates) | `design/frontend/stitch/confirmed/essentials/app_components.html` | § Shared kit |
| Chrome contract (56px bar · sticky tabs · FAB 56 @ right:16/bottom:104 · 5-nav · 412dp) | `design/frontend/stitch/confirmed/app_frame/` + `design/frontend/stitch/confirmed/essentials/app_structure.html` | locked frame |
| App structure / layering (Flutter lib/features · shared · dependency direction) | `design/frontend/stitch/confirmed/essentials/app_structure.html` | § Structure |
| Patterns & governance vocabulary (convention/pattern/component/template/flow) | `app_essentials.html` § Elements (Essential 16–17) | § Patterns |
| Theme tokens | `design/frontend/themes.md` | local |
| Accessibility floor (≥48dp, contrast ≥4.5:1, SR labels) | `app_essentials.html` accessibility rows + manifest notes | § A11y |
| Microcopy (button verbs, error names-what-happened, empty states say how-to-add) | `app_essentials.html` words rules | § Words |
| Non-negotiables vs preferences (the WHY layer) | per-page `*_design_notes.md` in `design/frontend/stitch/confirmed/<page>/` | page |

Status: routing-only v1 — no guideline text is duplicated here yet (honest gap: migration ordered per initiative, DOC.15).
