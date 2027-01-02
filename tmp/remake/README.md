# The clean history of Portfolio and Goals

`remake.py` lays the finished tree of `feat-033-portfolio-goals` down again as 16 clean commits on a new branch. `rules.py` says which file stands in which commit. The old branch is never changed. The program pushes nothing, and it works beside the project folder.

## How to run it

1. Bring `feat` into the finished branch first, with a normal merge. The program refuses a base that the tree does not hold.
2. If a check then says that a version number is taken, repair it in the finished branch. On 2027-01-02 this was `docs/records.json`: 0.7.0 is taken, so it needs `0.8.0` with the stage `dev.1`. In the rehearsal no sum and no quote had to change.
3. Look at the plan, then make the branch:

```
git fetch origin feat feat-033-portfolio-goals
python3 -B tmp/remake/remake.py --base origin/feat --tree origin/feat-033-portfolio-goals --plan
python3 -B tmp/remake/remake.py --base origin/feat --tree origin/feat-033-portfolio-goals --new NEW-BRANCH --session URL
```

The program stops, and makes no branch, when:
- a changed file is in no rule or in two: add it to one commit in `rules.py`;
- a file with an earlier state has changed, so that the state cannot be made: look at the file and change `STATES`;
- the branch is there already: take a new name, there is no force push;
- the last tree is not exactly the finished tree.

Then run the form checks on the new branch against `origin/feat`. Only "FEAT-033 starts too early" and "FEAT-157 starts too early" may be red. The Developer decides about these two openly.

## When App faults has landed

App faults lands first. Then `feat` comes into the finished branch, the conflicts are solved there, and the program runs again with the new `origin/feat`.

- It repairs the two log masks itself, and more thoroughly. Then our first commit repairs nothing of `feat` any more: take their version in the merge and run with `--gone log`. Its files then go to the Portfolio commits. `--gone copy` does the same for the second commit, if `feat` has that repair.
- The states of `shared/logging/__init__.py` and `shell_log_test.dart` may not fit any more. The program stops and names the file.
- Change log, baseline, lists and locks of the contract stand in one late commit. Give the contract its next free number in the finished branch, and write its sums again there. App faults was also announced to change `contracts/api_style_selection.json`, `contracts/third_party_contract.json` and the locks s1 and s5.
- `main.dart`, `journeys_test.dart` and `app_lock.dart` stand in the commit "Move and lock, all pages connected". `journeys.sh` stands in the one after it.

These 77 files are changed by both (compared with `tf-c-two-apps-words`, 889cfeaa4); 64 of them were a conflict in a trial merge:

- `apps/backend/.env.example` (git joins it by itself)
- `apps/backend/src/app.py` (git joins it by itself)
- `apps/backend/src/features/sync/storing.py` (git joins it by itself)
- `apps/backend/src/shared/config/__init__.py` (git joins it by itself)
- `apps/backend/src/shared/health/__init__.py`
- `apps/backend/src/shared/logging/__init__.py`
- `apps/backend/tests/test_engine_start.py` (git joins it by itself)
- `apps/backend/tests/test_feat237_store_upgrade.py` (git joins it by itself)
- `apps/frontend/android/app/src/main/kotlin/com/dkbondtracker/app/MainActivity.kt` (git joins it by itself)
- `apps/frontend/integration_test/journeys_test.dart`
- `apps/frontend/lib/core/network/generated/engine_api.dart`
- `apps/frontend/lib/core/storage/phone_lock.dart` (git joins it by itself)
- `apps/frontend/lib/core/storage/shell_log.dart`
- `apps/frontend/lib/main.dart` (git joins it by itself)
- `apps/frontend/test/core/network/generated/engine_api_test.dart` (git joins it by itself)
- `apps/frontend/test/core/storage/shell_log_test.dart`
- `apps/frontend/test/features/watchlist/feat009_real_engine_test.dart`
- `apps/frontend/test/goldens/details.png`
- `apps/frontend/test/goldens/details_after_sync.png`
- `apps/frontend/test/goldens/ledger_after_sync.png`
- `apps/frontend/test/goldens/ledger_full.png`
- `apps/frontend/test/goldens/ledger_nse_silent.png`
- `apps/frontend/test/goldens/ledger_sort_open.png`
- `apps/frontend/test/goldens/remove.png`
- `config/scripts/README.md`
- `config/scripts/journeys.sh`
- `contracts/CHANGELOG.md`
- `contracts/catalog.json`
- `contracts/changelog.json`
- `contracts/locks/contract-baseline.json`
- `contracts/openapi.yaml`
- `design/backend/api-route-plan.json`
- `design/backend/api/api-detail.json`
- `design/backend/auth-security/auth-detail.json`
- `design/backend/be-lock.json`
- `design/backend/data-access/service-notes.json`
- `design/backend/errors-logs/errors-detail.json`
- `design/backend/feature-folder-map.json`
- `design/backend/locks/s3-layers-pass1-v0.10.0.json`
- `design/backend/output-gate/evidence-manifest.json`
- `design/backend/runtime-config/runtime-detail.json`
- `design/backend/service-layer-plan.json`
- `design/backend/settings.json`
- `design/deployment/deployment-design.json`
- `design/deployment/lock-record.json`
- `design/nfr/lock-record.json`
- `design/nfr/nfr-design.json`
- `design/security/lock-record.json`
- `design/security/security-design.json`
- `design/security/threat-model.json`
- `docs/adr/README.md`
- `docs/planning/component-inventory.html` (git joins it by itself)
- `docs/planning/component-inventory.json`
- `docs/planning/glossary.html`
- `docs/planning/glossary.json`
- `docs/planning/locks/requirements-baseline-v0.3.0.json`
- `docs/planning/locks/security-requirements-v0.4.0.json`
- `docs/planning/locks/test-plan-v0.3.0.json`
- `docs/planning/non-functional-requirements.json`
- `docs/planning/security-requirements.json`
- `docs/planning/test-plan.json`
- `docs/planning/traceability-matrix.json`
- `docs/records.json`
- `docs/reviews/requirements/gen_security_requirements.py` (git joins it by itself)
- `docs/specs/FEAT-118.json`
- `docs/specs/FEAT-236.json`
- `docs/specs/FEAT-237.json`
- `docs/specs/FEAT-242.json`
- `docs/stack/lock-record.json`
- `docs/user/how-to/save-a-bond-to-the-watchlist.html`
- `docs/user/how-to/save-a-bond-to-the-watchlist.json`
- `observability/lock-record.json`
- `observability/telemetry-plan.json`
- `tests/integration/test_contract_lists.py`
- `tests/integration/test_feat236_names_before_flutter.py` (git joins it by itself)
- `tools/be-design/gen_data_access_notes.py`
- `tools/be-design/gen_plans.py`

## Approvals

The program has no place for approvals, and nothing in it sets one. They come as a last commit of their own, after the code, with the real day and time of the word of the Developer. The specs of FEAT-033 and FEAT-157 and the decision record must say openly: built first, approved afterwards. They do not say it yet; the program prints this as "open".

## What the new history does not show by itself

- The code was built before its specs were approved. Each code commit says so, with its first and last day.
- The first parts were written on 2027-01-01 from 08:31, before issue 622 was opened at 09:17; the issue says so too. `check_change.py` cannot see this, because each new commit carries the date of its last work.
- Nearly all code commits have the same author date, 2027-01-02 09:01 UTC: the spec of FEAT-033 got its last words then, and each of these commits holds a step of it.
- The single steps, and the faults that were made and repaired on the way, stand only in the old branch. Keep it.
- A file that stands in several commits was never saved in its earlier state. `rules.py` makes that state out of the finished file.
- Records have their finished words from their first commit on, so some speak of code that comes later.
- The commit of the Goals engine alone is red in `check_table_owners.py`: the list of writers follows in the next commit.
- Pages are opened only from "Move and lock, all pages connected" on.

## What needs a pull request or another computer

- `check_change.py`, `check_records.py --pull`, `check_library_changes.py` and the guard G-015 read a pull request.
- The contract comparison with oasdiff, the security scans, the outside links and the emulator journeys run on GitHub.
- The contract commit is breaking (CR-API-36, CR-API-39), so the release raises the first number of the app version.
