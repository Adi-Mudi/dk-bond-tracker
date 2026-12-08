# Contributing

1. Every change starts as a GitHub issue (issue-first).
2. Work happens in a worktree branch cut from `dev`, named after the issue.
3. Gates per change: pytest, flutter analyze/test, contract lint, structure check (`python3 tools/structure/check_structure.py`).
4. Pull requests target `dev`; merges require the maintainer's approval.
5. Code ships with zero comments; rationale lives in the plan documents.
6. Documentation is updated in the same change as the code it describes.
