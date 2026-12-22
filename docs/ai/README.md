# ai

AI-assisted build records (agents checklists of the kit, step 5.3 and condition C4):

- `ai-use-policy.json` — what the AI tools may and may never do, data classes, risk assessment, measures
- `tool-register.json` — approved tools, versions, models, adapters, hook gaps, tool servers
- `skills.json` — agent skills and the training record
- `task-template.json` — the fields and self-check of one build task

The guards, their tests, the permission source and the mistake register live in `.agents/`; the decision on the tools is `docs/adr/0035-ai-tools.json`.
