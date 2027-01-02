"""Which file of Portfolio and Goals stands in which commit. remake.py reads this list; nothing here names an approval.

A pattern is matched on the whole path and * also takes "/". `but` takes paths out again. Each changed file must fit
exactly one commit, or stand in STATES: then it comes in several commits, first in an earlier state, last as finished.
`else` says where the files of a repair go when feat has the repair already (remake.py --gone ID).
"""

CORE = "apps/frontend/lib/core/"
LIB = "apps/frontend/lib/features/"
TEST = "apps/frontend/test/"
ENGINE = "apps/backend/src/"
PYTEST = "apps/backend/tests/"
PLAN = "docs/planning/"

# The app lock: engine, app and tests of FEAT-157.
LOCK = [
    f"{ENGINE}features/settings/*",
    f"{ENGINE}shared/config/*",
    f"{ENGINE}shared/db/settings_row.py",
    f"{PYTEST}test_feat157_*",
    f"{PYTEST}test_feat088_eye.py",
    f"{PYTEST}test_feat033_declared_answers.py",  # these tests ask every operation, those of Settings too
    f"{PYTEST}test_feat088_engine.py",
    f"{PYTEST}test_feat033_bodies.py",
    f"{PYTEST}test_feat088_sold_bond.py",
    f"{PYTEST}watchlist_help.py",
    "apps/backend/.importlinter*",  # the rules of the layers name Settings, so they are whole only here
    "apps/backend/.env.example",
    "apps/frontend/android/*",
    f"{CORE}storage/lock_sign.dart",
    f"{CORE}storage/phone_lock.dart",
    f"{LIB}settings/*",
    f"{TEST}features/settings/*",
    "tests/integration/test_feat236_names_before_flutter.py",
    "tests/integration/test_contract_lists.py",  # it reads the start of the app on Android
    "observability/semconv.json",
    "observability/telemetry-plan.json",
]
# The one late step of the contract. App faults changes these files too, so they are laid on top of theirs.
LATE = [
    "contracts/CHANGELOG.md",
    "contracts/changelog.json",
    "contracts/catalog.json",
    "contracts/api_style_selection.json",
    "contracts/third_party_contract.json",
    "contracts/locks/*",
]
# The repairs of faults that feat itself has. Each test was red there.
LOG = [f"{CORE}storage/shell_log.dart", f"{PYTEST}test_feat033_log_mask.py"]
COPY = ["config/scripts/strength_test.py", f"{PYTEST}test_feat242_rule_edges.py"]
DATABASE_TESTS = [
    f"{PYTEST}test_feat033_version_8.py",
    f"{PYTEST}test_database_upgrade.py",
    f"{PYTEST}test_feat???_version_?.py",
    f"{PYTEST}test_feat237_*",
    f"{PYTEST}test_feat240_store.py",
    "tests/integration/test_p*.py",
]
CONTRACT_TESTS = [
    f"{PYTEST}contract_help.py",
    f"{PYTEST}test_feat242_contract_checker.py",
    f"{PYTEST}test_feat242_question_checks.py",
]
# The sums of the payouts: the goals count with them, and the helper of their tests reads them.
SUMS = [f"{ENGINE}features/portfolio/{one}.py" for one in ("__init__", "money", "plan", "rules")]
GOAL_TESTS = [
    f"{PYTEST}portfolio_help.py",
    *(f"{PYTEST}test_feat033_{one}.py" for one in ("goals", "money", "plan", "states")),
    f"{PYTEST}test_feat088_return_of_a_year.py",
]
DESIGN = [
    "docs/reviews/fe-design/*",
    "docs/reviews/post-v1/*",
    f"{PLAN}locks/front-end-design-*",
    f"{PLAN}app-navigation.*",
]
# main.dart gives the window of the lock and the form of the Move new values, so they are connected in one commit.
CONNECTED = [
    f"{LIB}settings/presentation/pages/settings_page.dart",
    f"{TEST}features/settings/feat157_settings_page_test.dart",
    "apps/frontend/lib/main.dart",
    f"{CORE}widgets/app_lock.dart",
    f"{TEST}core/widgets/app_lock_test.dart",
    "apps/frontend/integration_test/*",
]
# Front-end tests that open the whole app or the form of the Move.
WHOLE_APP = [
    f"{TEST}connect_test.dart",
    f"{TEST}feat[0-9]*_test.dart",
    f"{TEST}real_*_test.dart",
    f"{TEST}features/feat033_large_screens_test.dart",
    f"{TEST}features/portfolio/feat033_name_in_question_test.dart",
    f"{TEST}features/portfolio/feat088_portfolio_pictures_test.dart",
]
WATCHLIST_PICTURES = [f"{TEST}goldens/{one}*.png" for one in ("details", "ledger_", "remove", "move_")]
WORDS = f"{TEST}features/portfolio/feat088_contract_words_test.dart"  # it reads Portfolio and Goals
LAYERS = "design/backend/layers/layers.json"  # it names the file that writes each table, so it comes with these files
REHEARSAL = f"{TEST}feat033_journeys_rehearsal_test.dart"

COMMITS = [
    {
        "id": "log",
        "title": "fix(logging): #622 FEAT-033 long texts and touching values in the log",
        "take": LOG,
        "else": {"*.py": "portfolio-engine", "*.dart": "portfolio-app"},
        "text": """The mask of the log tried each letter of a text as the start of a mail address. A text of 200,000 letters took
minutes, in the engine and in the app (PG-19, PG-21, PG-22). Now an address is tried only where a name begins, and the
work grows only with the length of the text. An ISIN that touches a key or an address stayed in the log; it is hidden now.
These faults stand in feat; the new tests are red there. Two more tests of the app measure the time of a text of 200,000
and of 1,000,000 letters. On the code of feat they would run longer than the red-first check waits, so they come with
the pages of the Portfolio.""",
    },
    {
        "id": "copy",
        "title": "fix(ci): #622 FEAT-033 the strength test copies the list of packages",
        "take": COPY,
        "else": {"*": "portfolio-engine"},
        "text": """A test reads requirements-android.lock, and the tool did not copy it, so no run with planted mistakes could
start. A test compares now what the tests read with what is copied. This fault stands in feat; the test is red there.""",
    },
    {
        "id": "design",
        "title": "docs(design): #622 FEAT-033 FEAT-157 the locked pages and their lists",
        "take": ["design/frontend/*", *DESIGN],
        "text": """The pages of Portfolio and Goals, the hint for a payout that came early and the page of the app lock, with the
lists of designs, the points for the Developer and the lock records of the front end.
The first parts were written on 2027-01-01 from 08:31, before issue 622 was opened at 09:17; the issue says so too.""",
    },
    {
        "id": "requirements",
        "title": "docs(requirements): #622 FEAT-033 FEAT-157 specs, rules and decisions",
        "take": [
            "docs/specs/*",
            f"{PLAN}*",
            "docs/adr/*",
            "docs/reviews/portfolio-goals/*",
            "docs/reviews/requirements/*",
        ],
        "but": [f"{PLAN}locks/*", f"{PLAN}app-navigation.*", f"{PLAN}user-docs-plan.json"],
        "text": """The requirements of Portfolio, Goals, Move to Portfolio and the app lock: PRD, RTM, rules, glossary, traceability
matrix, the specs of FEAT-033, FEAT-060, FEAT-070, FEAT-088, FEAT-095, FEAT-098 and FEAT-157, ADR-0071, the decisions and
the verification. The specs are in review; none of them is approved here.
The records have their finished words, so they also speak of code that comes in the next commits.
The first parts were written on 2027-01-01 from 08:31, before issue 622 was opened at 09:17; the issue says so too.""",
    },
    {
        "id": "database",
        "title": "feat(db): #622 FEAT-033 database version 8 for payouts and the app lock",
        "take": ["db/*", "design/db/*", "docs/reviews/db-changes/*", "tools/db-*", *DATABASE_TESTS],
        "code": True,
        "text": """A payout can be "not for me", the lock can be paused, and the triggers know the month of an early exit (CR-080,
CR-081, ADR-0021 and ADR-0022 of the database). With the drawings, the dictionary, the coverage and the upgrade tests.""",
    },
    {
        "id": "contract",
        "title": "feat(contract)!: #622 FEAT-033 the operations of Portfolio and Goals",
        "take": [
            "contracts/*",
            "design/backend/*",
            "tools/be-design/*",
            "docs/reviews/contract-design/*",
            "config/scripts/check_contract_lists.py",
            f"{ENGINE}shared/http/operations.json",
            f"{ENGINE}shared/http/contract.py",
            f"{ENGINE}shared/http/errors.py",
            f"{ENGINE}shared/health/*",
            f"{CORE}network/generated/*",
            f"{TEST}core/network/generated/*",
            *CONTRACT_TESTS,
        ],
        "but": [*LATE, LAYERS, "design/backend/be-lock.json", "design/backend/locks/*", "design/backend/output-gate/*"],
        "code": True,
        "text": """Contract 0.10.0 with its schemas, the checks of each request, the client of the app and the design of the engine.
New: getPlannedPayouts, linkGoal, restoreGoal and the pause of the app lock in updatePrefs. One answer names at most 50
wrong fields. The change log, the baseline and the lock records of the contract follow in one commit of their own.""",
        "footer": """BREAKING CHANGE: answers have new required fields, a bound is wider, and answers that the engine never gave are
gone (CR-API-36 and CR-API-39). App and engine are one file, so no older reader exists.""",
    },
    {
        "id": "goals-engine",
        "title": "feat(goals): #622 FEAT-033 the sums of payouts and the Goals engine",
        "take": [
            f"{ENGINE}features/goals/*",
            *SUMS,
            f"{ENGINE}features/sync/*",
            f"{ENGINE}shared/texts.py",
            *GOAL_TESTS,
        ],
        "code": True,
        "text": """Money, planned payouts and states of a bond, and the goals with their bonds, months, progress and archive. The time of
India stands once, in the shared texts. The engine opens these answers in the next commit, and the tests over HTTPS
stand there. The list of the file that writes each table follows there too, so check_table_owners.py is red in this
commit alone.""",
    },
    {
        "id": "portfolio-engine",
        "title": "feat(portfolio): #622 FEAT-033 the engine of Portfolio and Move",
        "take": [
            f"{ENGINE}features/portfolio/*",
            f"{ENGINE}features/watchlist/*",
            f"{ENGINE}features/maintenance/*",
            f"{ENGINE}shared/errors/*",
            f"{ENGINE}shared/http/writes.py",
            f"{ENGINE}app.py",
            "tests/integration/test_table_owners.py",
            f"{PYTEST}*",
        ],
        "but": [*SUMS, *LOG, *COPY, *LOCK, *DATABASE_TESTS, *CONTRACT_TESTS, *GOAL_TESTS],
        "code": True,
        "text": """Bought bonds with their states, planned payouts, payments, early exit, months, return of a year, Sync of one bond,
and the Move from the Watchlist in one step. The goals and the Portfolio are connected to the engine.
The tests that need Settings come with the app lock, because Settings is connected there.
Faults that were made and repaired on the branch never reached feat; they are part of this commit: an exit keeps every
Due payout, one bond has one final payment, and how a bond ends is one rule everywhere.""",
    },
    {
        "id": "portfolio-app",
        "title": "feat(portfolio): #622 FEAT-033 the Portfolio pages and the payments",
        "take": [f"{CORE}*", "apps/frontend/lib/l10n/*", f"{LIB}portfolio/*", f"{TEST}*"],
        "but": [
            *LOG,
            *LOCK,
            *CONNECTED,
            *WHOLE_APP,
            *WATCHLIST_PICTURES,
            WORDS,
            f"{CORE}network/generated/*",
            f"{TEST}core/network/generated/*",
            f"{TEST}features/goals/*",
            f"{TEST}features/watchlist/*",
            f"{TEST}goldens/goal*",
        ],
        "code": True,
        "text_gone": {
            "log": (
                "With the two tests of the time that the log needs for a very long text; its repair is the first commit. ",
                "",
            )
        },
        "text": """Holdings, the page of a bond, Payout Details and the sheet of a payment with its checks, and the shared parts of the
app: words, windows, copy sign, menu and the eye. main.dart opens the pages when all of them are there.
With the two tests of the time that the log needs for a very long text; its repair is the first commit.
Repaired on the branch before feat saw it: names in a question were enlarged twice, and a window closed twice.""",
    },
    {
        "id": "goals-app",
        "title": "feat(goals): #622 FEAT-033 the pages of the Goals",
        "take": [f"{LIB}goals/*", WORDS, f"{TEST}features/goals/*", f"{TEST}goldens/goal*"],
        "code": True,
        "text": """The list of goals, the page of a goal with its months and bonds, the form, Archive and Undo.
Repaired on the branch before feat saw it: contrast, names of controls, and lists of 1,000 goals.""",
    },
    {
        "id": "lock",
        "title": "feat(settings): #622 FEAT-157 the app lock can be paused or turned off",
        "take": LOCK,
        "but": [*CONNECTED, "observability/lock-record.json"],
        "code": True,
        "spec": "FEAT-157",
        "text": """The settings of the engine with the app lock, its pause and the choice of the eye (FEAT-088), and the parts of the
app: the sign that Android reads, the switch, its sheet and its windows. The Settings page opens them in the next commit. A restart of the phone always ends a pause. The list of open apps shows no picture.
Now every operation of the contract answers, so the tests that ask all of them are finished here.
Repaired on the branch before feat saw it: the number of starts had no column, so no setting could be read.""",
    },
    {
        "id": "move",
        "title": "feat(app): #622 FEAT-033 FEAT-157 Move and lock, all pages connected",
        "take": [
            f"{LIB}watchlist/*",
            f"{TEST}features/watchlist/*",
            *CONNECTED,
            *WHOLE_APP,
            *WATCHLIST_PICTURES,
        ],
        "but": [REHEARSAL],
        "code": True,
        "spec": "FEAT-033 and FEAT-157",
        "text": """The form with its checks, the old payouts, the question before the Move and the way to Goals and back. main.dart
connects Portfolio, Goals, Settings, the Move and the window of the app lock (FEAT-157), so the app opens them from here
on. The journeys start the same app, so their steps stand here too.""",
    },
    {
        "id": "journeys",
        "title": "test(journeys): #622 FEAT-033 Portfolio, Goals and the Move on emulators",
        "take": [
            REHEARSAL,
            "config/scripts/journeys.sh",
            "config/scripts/README.md",
            "tests/helpers/*",
        ],
        "text": """The script of the journeys, an engine that holds example bonds, and a rehearsal of the steps without an emulator.""",
    },
    {
        "id": "contract-records",
        "title": "docs(contract): #622 FEAT-033 change log, baseline and locks of 0.10.0",
        "take": LATE,
        "text": """CR-API-36 and CR-API-39 in the change log, the baseline with the sums of the finished contract, and the lock records.
It is one late step, because other teams change the same files and land first.""",
    },
    {
        "id": "guide",
        "title": "docs(user): #622 FEAT-033 FEAT-157 the guide of the pages and the lock",
        "take": ["docs/user/*", f"{PLAN}user-docs-plan.json"],
        "text": """How a bond moves to the Portfolio, how the lock is paused, and what the signs and messages mean.""",
    },
    {
        "id": "records",
        "title": "docs(build): #622 FEAT-033 FEAT-157 checklists and lock records",
        "take": [
            "docs/build/*",
            "docs/records.json",
            "docs/stack/*",
            "docs/reviews/design-gate/*",
            "docs/reviews/watchlist-order/*",
            f"{PLAN}locks/*",
            "design/security/*",
            "design/nfr/*",
            "design/deployment/*",
            "design/backend/be-lock.json",
            "design/backend/locks/*",
            "design/backend/output-gate/*",
            "observability/lock-record.json",
            "tools/records/*",
        ],
        "but": [f"{PLAN}locks/front-end-design-*"],
        "text": """The seven checklists of each feature, the list of documents, the security, load and deployment records, and the lock
records with the sums of the finished files. Entries that say PROVISIONAL still say so.""",
    },
]

# path: [(commit, how the finished file is made earlier), ...]; the last commit takes the file as it is.
#   "counter"          the same words, only the counter of versionStage is lower
#   "without: REGEX"   the finished file without the lines that fit
#   "swap: LATE => EARLY"   the finished file with one place as it was before
#   "without tests: REGEX"   the finished Dart test file without the tests whose name fits
SPEC = "docs/specs/FEAT-033.json"
STATES = {
    SPEC: [
        *((one, "counter") for one in ("requirements", "database", "contract", "goals-engine", "portfolio-engine")),
        *((one, "counter") for one in ("portfolio-app", "goals-app")),
        ("move", "finished"),
    ],
    "docs/specs/FEAT-157.json": [("requirements", "counter"), ("lock", "counter"), ("move", "finished")],
    "contracts/openapi.yaml": [("contract", "counter"), ("contract-records", "finished")],
    f"{ENGINE}shared/logging/__init__.py": [("log", 'without: "settings_changed"'), ("lock", "finished")],
    f"{TEST}core/storage/shell_log_test.dart": [
        ("log", "without tests: letters is masked at once|the work grows only with the length"),
        ("portfolio-app", "finished"),
    ],
    f"{ENGINE}app.py": [("portfolio-engine", r"without: features\.settings|add_settings\("), ("lock", "finished")],
    LAYERS: [
        ("portfolio-engine", 'swap: "features/settings/service.py": ["keep_amounts", "keep_lock"],  => '),
        ("lock", "finished"),
    ],
    # These two ask each operation that the engine has; getPrefs and updatePrefs come with the lock.
    f"{PYTEST}test_feat242_generated_requests.py": [
        ("portfolio-engine", r'without: ^    "(getPrefs|updatePrefs)",$'),
        ("lock", "finished"),
    ],
    f"{PYTEST}test_feat242_attack_engine.py": [
        ("portfolio-engine", "swap: len(others) == 27 => len(others) == 25"),
        ("lock", "finished"),
    ],
}
