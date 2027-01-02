# The one list of commands. Each works from the top folder after `make setup`.
# another environment: make test VENV=/path/to/it
# tests copy large files: use the project disk, not /tmp, and stop after 10 minutes instead of waiting forever
export TMPDIR := $(CURDIR)/apps/frontend/build/tmp
APP_TEST := mkdir -p $(TMPDIR) && cd apps/frontend && timeout -k 5 600 flutter test --no-pub --exclude-tags pictures   # those run in .github/workflows/journey-tests.yml
# the same rules in an app that is compiled as a release; `flutter test` only knows the debug app
APP_RELEASE_TEST := bash config/scripts/release_tests.sh test/feat236_test_app_without_lock_test.dart
VENV ?= $(CURDIR)/.venv
PY := $(VENV)/bin/python -B
export PYTHONDONTWRITEBYTECODE := 1
# RAN=/path/to/ran.xml (engine) or ran.json (app): the run writes its result list there, for config/scripts/check_ran.py
ENGINE_RAN := $(if $(RAN),--junitxml=$(abspath $(RAN)) -o junit_family=xunit1)
APP_RAN := $(if $(RAN),--file-reporter json:$(abspath $(RAN)))
RELEASE_RAN := $(if $(RAN),DKBT_RELEASE_RAN=$(basename $(abspath $(RAN))).release)
C := --config apps/backend/pyproject.toml
.PHONY: setup run test coverage coverage-engine coverage-app coverage-check security lint format check guards build sync mock source-check live-test

setup:   ## check the tools and install the locked packages
	bash config/scripts/setup.sh
run:     ## run the engine on this computer
	VENV=$(VENV) bash config/scripts/run.sh
test:    ## all tests: engine, repository, app; the full log stays in tmp/test-logs/
	@bash config/scripts/with_log.sh engine $(PY) -m pytest -v tests apps/backend/tests
	@bash config/scripts/with_log.sh app bash -c '$(APP_TEST) --reporter expanded'
	@bash config/scripts/with_log.sh app-release $(APP_RELEASE_TEST)
coverage: coverage-engine coverage-app coverage-check   ## at least 80% of the lines changed since feat are tested
coverage-engine:   ## part 1: every engine test, with the list of tested lines; a test that waits 2 minutes shows where
	mkdir -p tmp
	COVERAGE_FILE=tmp/.coverage $(PY) -m pytest -q --durations=25 -o faulthandler_timeout=120 apps/backend/tests --cov=apps/backend/src --cov-report=json:tmp/engine-coverage.json --cov-report= $(ENGINE_RAN)
coverage-app:   ## part 2: every app test, with the list of tested lines, then the lock in an app compiled as a release
	mkdir -p tmp
	$(APP_TEST) --concurrency=$$(nproc) --coverage --coverage-path=../../tmp/app-coverage.info $(APP_RAN)
	$(RELEASE_RAN) $(APP_RELEASE_TEST)
coverage-check:   ## part 3: reads both lists
	$(PY) config/scripts/check_coverage.py $$(git merge-base origin/feat HEAD) tmp/engine-coverage.json tmp/app-coverage.info
source-check:   ## ask the real websites: make source-check SOURCE=indiabondinfo (or all)
	$(PY) config/scripts/source_check.py $(or $(SOURCE),all)
security:   ## weak packages, forgotten keys, workflow files
	bash config/scripts/security.sh

live-test:      ## ask the real websites and FAIL when data is missing (PERSON=1 adds CDSL and CRISIL)
	DKBT_LIVE=1 PERSON=$(PERSON) $(PY) -B -m pytest -p no:cacheprovider -q -rs --tb=short apps/backend/tests/live_feat009_websites.py

lint:    ## code rules, layer rules and import rules
	$(VENV)/bin/ruff check $(C) apps/backend config/scripts
	$(VENV)/bin/ruff format $(C) --check apps/backend config/scripts
	cd apps && $(VENV)/bin/mypy --config-file backend/pyproject.toml --cache-dir ../tmp/mypy backend/src
	$(PY) config/scripts/check_keys.py
	$(PY) config/scripts/check_licences.py
	$(PY) config/scripts/gen_layer_rules.py --check
	cd apps && PYTHONPATH=. $(VENV)/bin/lint-imports --config backend/.importlinter.ini --no-logo --no-cache
	bash config/scripts/check_flutter_imports.sh
	$(PY) config/scripts/check_contract_lists.py
	$(PY) config/scripts/check_sql.py
	$(PY) config/scripts/check_table_owners.py
	$(PY) config/scripts/check_nodes.py
	$(PY) config/scripts/check_wrappers.py
	$(PY) config/scripts/check_time_plan.py
	$(PY) config/scripts/gen_app_settings.py --check
	$(PY) config/scripts/gen_theme.py --check
	$(PY) config/scripts/gen_api_client.py --check
	$(PY) config/scripts/gen_request_checks.py --check
	cd apps/frontend && dart format --output none --set-exit-if-changed lib test && flutter analyze --no-pub
format:  ## write the standard code format
	$(VENV)/bin/ruff check $(C) --fix apps/backend config/scripts
	$(VENV)/bin/ruff format $(C) apps/backend config/scripts
	cd apps/frontend && dart format lib test
	$(PY) config/scripts/gen_theme.py
	$(PY) config/scripts/gen_app_settings.py
	$(PY) config/scripts/gen_api_client.py
	$(PY) config/scripts/gen_request_checks.py
check:   ## records, locks, versions and folders
	PYTHON=$(VENV)/bin/python bash config/scripts/check_branch_versions.sh origin/feat
	$(PY) tools/versioning/check_locks.py
	$(PY) tools/stack/check_stack.py --lock
	$(PY) tools/stack/check_library_changes.py
	$(PY) design/architecture/adr/check_adrs.py --base origin/feat
	$(PY) tools/stack/gen_library_marks.py --check
	$(PY) tools/stack/gen_library_options.py --check
	$(PY) tools/stack/gen_part_pages.py --check
	$(PY) config/scripts/check_supply_chain.py
	$(PY) config/scripts/check_origin.py
	$(PY) config/scripts/check_records.py --rules
	$(PY) config/scripts/check_product_audit.py --records
	$(PY) config/scripts/check_closed_faults.py
	$(PY) config/scripts/check_free_port.py
	$(PY) docs/reviews/requirements/gen_glossary.py --check
	$(PY) tools/records/record_text.py pages --check
	$(PY) tools/records/check_formats.py
	$(PY) tools/records/check_forms.py
	$(PY) tools/records/check_documents.py programs
	$(PY) tools/records/check_documents.py words
	bash config/scripts/security.sh links
	$(PY) tools/records/document_list.py --check
	$(PY) tools/build-plan/check_kit.py
	$(PY) tools/build-plan/kit_audit.py check
	$(PY) tools/build-plan/check_build_records.py
	$(PY) tools/build-plan/check_feature_checklists.py
	$(PY) docs/reviews/watchlist-order/check_order.py
	$(PY) docs/reviews/requirements/check_feature_specs.py
	$(PY) docs/reviews/requirements/gen_traceability.py --check
	$(PY) config/scripts/check_tracking.py --base origin/feat
	$(PY) tools/be-design/gen_settings.py --check
	bash config/scripts/check_structure.sh
	$(PY) .agents/settings/gen_tool_settings.py --check
guards:  ## the AI guards: the guard-test suite (.agents/guard-tests/) and the guards over the commits since feat
	$(PY) .agents/guard-tests/run_tests.py
	$(PY) .agents/guards/run.py diff origin/feat
build:   ## the Android release build with the engine inside
	bash config/scripts/build_android.sh release
sync:    ## after a merge: move the work branch straight to the new feat, without a merge commit
	test -z "$$(git status --porcelain)" || { echo "commit or keep aside your changes first"; exit 1; }
	git fetch --quiet --tags origin
	git merge --ff-only --quiet origin/feat || { echo "no straight line: the branch has commits that feat does not have"; exit 1; }
	git push --quiet origin HEAD
	git log -1 --oneline
mock:    ## a stand-in engine that answers from the contract, on port 4010 (needs Node.js 24)
	npm_config_ignore_scripts=true npm ci --prefix config/settings/api-tools --no-audit --no-fund --silent
	NODE_OPTIONS="--require $(CURDIR)/config/settings/api-tools/no-postman-names.cjs" config/settings/api-tools/node_modules/.bin/prism mock contracts/openapi.yaml --host 127.0.0.1 --port 4010
