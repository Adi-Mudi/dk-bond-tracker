#!/usr/bin/env python3
"""Security requirements document (requirements checklist 06, security).

GENERATED: docs/planning/security-requirements.json from the ONE source, the locked security design:
design/security/security-design.json (baseline plan SEC-01…SEC-20, overview, current alignment, data and transport,
devsecops), design/security/asvs-l2.json and masvs-l2.json (tailoring), design/security/threat-model.json and risks.json,
and design/db/governance/classification.json (data inventory). Change the sources, never this file.

Usage: python3 -B docs/reviews/requirements/gen_security_requirements.py [--check]
"""
import json
import pathlib
import re
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / "tools/records"))
import record_text as rt

ROOT = pathlib.Path(__file__).resolve().parents[3]
SEC = ROOT / "design/security"
OUT = ROOT / "docs/planning/security-requirements.json"
VERSION = "0.5.1-dev.1+daily-search"
DATE = "2026-12-27"
AREAS = [  # checklist area -> SEC ids whose statement covers it, and the design part that details it
    ("4.1 Authentication", ["SEC-02", "SEC-11", "SEC-15"], "identity_access_2026_12; design/backend/auth-security/"),
    ("4.2 Session management", ["SEC-02", "SEC-15"], "identity_access_2026_12 (app lock timeout; loopback nonce per engine start)"),
    ("4.3 Authorization", ["SEC-01", "SEC-16"], "identity_access_2026_12; roles.json"),
    ("4.4 Data protection", ["SEC-01", "SEC-03", "SEC-04", "SEC-06", "SEC-12", "SEC-13", "SEC-14", "SEC-17"], "data_transport_2026_12; crypto-policy.json"),
    ("4.5 Data classification scheme", [], "data_transport_2026_12.classification; design/db/governance/classification.json (§1)"),
    ("4.6 API protection", ["SEC-05", "SEC-09", "SEC-18"], "application_api_2026_12"),
    ("4.7 Secrets", ["SEC-11", "SEC-19"], "devsecops_2026_12; identity_access_2026_12"),
    ("4.8 External calls and data collection", ["SEC-05", "SEC-14", "SEC-20"], "data_transport_2026_12; design/integration/"),
    ("4.9 Dependencies", ["SEC-07", "SEC-08"], "devsecops_2026_12"),
    ("4.10 Abuse cases", [], "threat-model.json (STRIDE, attack patterns) — §6; risks.json"),
    ("4.11 AI feature requirements", [], "not applicable — the app contains no AI model"),
]


IA = "identity_access_2026_12"
AUTH = [  # checklist groups 6 (authentication) and 7 (sessions) -> design fields that settle them (one source)
    ("6.1 Every operation is marked open or protected", [f"{IA}.login_and_mfa", "application_api_2026_12.surface.classification", f"{IA}.roles_and_enforcement"]),
    ("6.2 Passwords and tokens", ["NOTE:no password exists (no accounts); token lifetimes and revocation:", f"{IA}.tokens_and_sessions.nonce", f"{IA}.tokens_and_sessions.google_refresh_token"]),
    ("6.3 Password rules", ["NOTE:not applicable — the app has no password; access is the device unlock plus the app lock"]),
    ("6.4 Breached-password check", ["NOTE:not applicable — no password is ever set"]),
    ("6.5 Login throttling", [f"{IA}.lockout"]),
    ("6.6 Phishing-resistant option", [f"{IA}.login_and_mfa", "NOTE:no account and no administrator exist; the app lock is bound to the phone, and Google sign-in happens on Google's own page in the system browser"]),
    ("6.7 Account recovery", ["NOTE:not applicable — no account exists; a lost phone is covered by the backup and restore (design/security/backup-encryption.json)"]),
    ("6.8 Re-authentication for sensitive actions", [f"{IA}.privileged_actions"]),
    ("6.9 App sign-in standard", [f"{IA}.oauth"]),
    ("6.10 No account enumeration", ["NOTE:not applicable — no sign-in, sign-up or recovery endpoint exists"]),
    ("6.11 Token validation rules", [f"{IA}.tokens_and_sessions.jwt"]),
    ("6.12 OAuth flow checks", [f"{IA}.oauth"]),
    ("6.13 Biometric unlock", [f"{IA}.principals", "NOTE:the checklist asks that biometrics release a Keystore key (crypto-bound), not a yes / no result; the design names a class 3 biometric or the device credential and keeps tokens in the Keystore, but does not state that the unlock itself releases the key"]),
    ("6.14 Service-to-service identity", [f"{IA}.machine_identity", f"{IA}.tokens_and_sessions.nonce"]),
    ("7.1 Session rules are stated once", [f"{IA}.tokens_and_sessions.session_policy"]),
    ("7.2 Timeout numbers", [f"{IA}.tokens_and_sessions.session_policy", "NOTE:one role (the owner); the idle limit is the owner's choice (immediate, 1 min, 5 min or never) and the absolute limit is one engine run, which has no fixed number of minutes"]),
    ("7.3 Session revocation", [f"{IA}.tokens_and_sessions.google_refresh_token", f"{IA}.tokens_and_sessions.nonce"]),
    ("7.4 Token lifetimes", [f"{IA}.tokens_and_sessions.google_access_token", f"{IA}.tokens_and_sessions.google_refresh_token", "NOTE:Google sets its access-token lifetime (≤ 60 minutes, SEC-15) and decides refresh rotation; the checklist's ≤ 15 minutes and reuse-revokes-the-family rule are not in the app's control — accepted because the tokens never leave the phone and only send e-mail (sender_constraint)"]),
    ("7.5 Web token storage", [f"{IA}.tokens_and_sessions.cookies", "NOTE:not applicable — no web app"]),
    ("7.6 Cross-site request forgery", [f"{IA}.tokens_and_sessions.cookies", "NOTE:no cookie sessions; every engine call needs the custom nonce header and the engine sends no CORS headers (threat model T-02, T-03; CAPEC-62)"]),
]


AP, DT = "application_api_2026_12", "data_transport_2026_12"
DATA = [  # checklist groups 8 (authorization) and 9 (data protection and privacy)
    ("8.1 Authorization is enforced in the service layer", [f"{AP}.authorization.function", f"{IA}.roles_and_enforcement"]),
    ("8.2 Deny by default", [f"{AP}.authorization.fail_closed", f"{IA}.roles_and_enforcement"]),
    ("8.3 Object-level checks", [f"{AP}.authorization.object"]),
    ("8.4 Field-level checks", [f"{AP}.authorization.field_level", f"{AP}.authorization.mass_assignment"]),
    ("8.5 Tenant isolation", [f"{AP}.authorization.tenant"]),
    ("8.6 Role matrix", [f"{IA}.roles_and_enforcement", "NOTE:one role (the shell holding the nonce) × every operation of the contract; the matrix is `design/security/roles.json`"]),
    ("8.7 Step order enforced", [f"{AP}.abuse.abuse_cases"]),
    ("8.8 Admin actions controlled", ["NOTE:not applicable — no administrator, no impersonation and no action across users exist (one owner)"]),
    ("8.9 Concurrency safe", [f"{AP}.abuse.replay", "NOTE:the engine has one writer and runs each action in one transaction (NFR-CAP-002), so a check and its action on the same record cannot be raced"]),
    ("9.1 HTTPS only outside local development", [f"{DT}.transit.https", f"{DT}.crypto.exceptions"]),
    ("9.2 Transport strength", [f"{DT}.transit.tls", f"{DT}.transit.hsts", f"{DT}.transit.android_network_config"]),
    ("9.3 Encryption at rest", [f"{DT}.crypto.map_by_class", f"{DT}.rest_and_keys.envelope"]),
    ("9.4 Approved cryptography", [f"{DT}.crypto.policy", f"{DT}.crypto.post_quantum"]),
    ("9.5 Minimisation and retention", [f"{DT}.retention.minimisation", f"{DT}.retention.periods_and_jobs"]),
    ("9.6 Data subject rights", [f"{DT}.retention.subject_requests", f"{DT}.retention.erasure", "NOTE:there is no export by the Developer's ruling (FE-S-06, nothing is ever exported, and only a watched bond can be shared, without amounts and note: FE-D-35); correcting a saved payment is a later COMING SOON feature (PF-E10); the regulation screen (§1) finds no privacy law that applies"]),
    ("9.7 DPIA when required", [f"{DT}.classification.dpia"]),
    ("9.8 Backups protected", [f"{DT}.rest_and_keys.backup"]),
    ("9.9 Sensitive responses not cached", [f"{AP}.headers_errors.security_headers"]),
    ("9.10 Secure random", [f"{IA}.tokens_and_sessions.nonce", f"{AP}.authorization.object"]),
    ("9.11 Internal traffic encrypted", [f"{DT}.transit.east_west", f"{DT}.crypto.exceptions"]),
    ("9.12 Secure disposal", [f"{DT}.retention.disposal"]),
    ("9.13 Consent before tracking", ["NOTE:no analytics, tracker, cookie or non-essential SDK exists (SEC-06); e-mail alerts and the Google connection start only by the owner's action and can be turned off"]),
    ("9.14 Children's data", ["NOTE:not applicable — the one user is the adult owner; the app is not offered to anyone else"]),
    ("9.15 Data location and transfers", ["NOTE:the owner's data is stored and processed only on the owner's phone; sent e-mail alerts are kept by Google in the owner's own Gmail account; the regulation screen (§1) finds GDPR not applicable and the India DPDP Act 2023 personal / domestic exemption, so no EEA transfer is in scope"]),
]

DO, LK = "devsecops_2026_12", "lock_2026_12"
SUPPLY = [  # checklist groups 10 (API protection), 11 (secrets), 12 (external calls), 13 (supply chain)
    ("10.1 All external input is untrusted", [f"{DT}.inflow.validation", f"{AP}.input_output.validation", f"{AP}.input_output.injection"]),
    ("10.2 Error responses never leak internals", [f"{AP}.headers_errors.error_hygiene"]),
    ("10.3 Rate limits as numbers", [f"{AP}.abuse.rate_limits", "NOTE:outbound numbers are written: each data source has a token bucket of 30 calls per minute (data_source.minute_request_limit) and a 60-second cooldown (DS-05), the GitHub update check runs once a day (contracts/third_party_contract.json); the engine's own read-group limit has no written number yet — it is signed with the group defaults (TP3-P2); per-IP limits do not apply (one caller on loopback)"]),
    ("10.4 Output encoding", [f"{AP}.input_output.output_encoding", f"{AP}.input_output.injection"]),
    ("10.5 Browser protections", [f"{AP}.headers_errors.csp", f"{AP}.headers_errors.security_headers"]),
    ("10.6 File uploads", [f"{AP}.input_output.uploads"]),
    ("10.7 Server-side request forgery", [f"{DT}.inflow.ssrf"]),
    ("10.8 Mass assignment", [f"{AP}.authorization.mass_assignment"]),
    ("10.9 Safe deserialization", [f"{AP}.input_output.deserialization"]),
    ("10.10 Log injection", [f"{AP}.logging.hygiene", "NOTE:every log line is one json.dumps object, so newlines and control characters inside values are escaped and cannot start a new line (CWE-117); the message is a fixed event name, never user text (design/backend/errors-logs/errors-detail.json › S9-L4-6.8)"]),
    ("10.11 More security headers", [f"{AP}.headers_errors.security_headers", "NOTE:Referrer-Policy and Permissions-Policy apply to web pages; the engine serves none"]),
    ("10.12 Third-party scripts", ["NOTE:not applicable — no web app and no external script; the Flutter UI is compiled into the APK"]),
    ("10.13 Resource limits", [f"{AP}.abuse.caps", f"{DT}.inflow.ingest_caps"]),
    ("10.14 Real-time channels", ["NOTE:not applicable — no WebSocket or WebRTC exists (the contract is request / response HTTP only)"]),
    ("11.1 Secrets never enter the repository", [f"{DT}.rest_and_keys.secrets_in_git", f"{LK}.pipeline_plan.secrets"]),
    ("11.2 No secrets in the app", [f"{IA}.machine_identity", "NOTE:no vendor key exists in the engine; sources and GitHub are anonymous; the Google client id is public configuration; no GitHub token is bundled (design/backend/integrations/integration-outline.json › S8-L1-1.12)"]),
    ("11.3 Rotation periods", [f"{DT}.rest_and_keys.rotation", f"{DO}.incident.post_mortem_rotation", "NOTE:rotation triggers are written per secret type; a maximum lifetime is fixed for the nonce (one run) and set by Google for its tokens, but not for the release signing key, which is rotated only on exposure or a maintainer change"]),
    ("11.4 No default credentials", [f"{AP}.config.floor"]),
    ("12.1 Vendor data validated", [f"{DT}.inflow.third_party"]),
    ("12.2 Inbound webhooks verified", [f"{AP}.integrity.webhooks"]),
    ("12.3 Supplier security requirements", ["NOTE:not applicable — no vendor handles personal data under a contract of ours: mail goes from the owner's own Gmail account under the owner's Google terms; data sources and GitHub get no personal data (design/backend/integrations/integration-outline.json › S8-L1-1.14)"]),
    ("12.4 Supplier contract terms", ["NOTE:not applicable — no vendor contract is negotiated: the data sources are public websites and Google and GitHub are used under their standard terms; each vendor's terms and review date are kept in contracts/third_party_contract.json (first review TP3-P9)"]),
    ("12.5 Third-party SDK review", [f"{DO}.pipeline.dependency_health"]),
    ("13.1 Dependencies are pinned and scanned", [f"{DT}.inflow.dependencies", f"{DO}.pipeline.sast_and_sca"]),
    ("13.2 SBOM per release", [f"{DO}.build_integrity.sbom"]),
    ("13.3 No known exploitable vulnerabilities at release", [f"{DO}.vulnerability.patch_sla", f"{DO}.vulnerability.vex", "NOTE:the release gate on zero known exploitable vulnerabilities depends on the scanners, which are designed but not wired (TP3-P10)"]),
]

MOBILE = [  # checklist groups 14 (logging and detection) and 15 (Android app, MASVS)
    ("14.1 Security events logged", [f"{AP}.logging.events", f"{LK}.audit_events", "NOTE:no sign-in, admin action or data export exists; the actor is always the one owner"]),
    ("14.2 No sensitive data in logs", [f"{AP}.logging.hygiene", f"{DT}.leakage.logs"]),
    ("14.3 Log retention and protection", [f"{DO}.incident.forensics", f"{AP}.logging.tamper", f"{LK}.audit_events"]),
    ("14.4 Alerting on attacks", [f"{AP}.logging.denial_alerting", "NOTE:the written threshold: more than 20 auth_failed in 10 minutes, or 3 rejected OAuth callbacks in 10 minutes, logs auth_anomaly once and flags the daily summary line; no one is paged — there is no operator (design/backend/auth-security/auth-detail.json › S7-L5-7.10)"]),
    ("14.5 Time source", [f"{DO}.incident.forensics", "NOTE:there is no server; the phone's clock is set by Android from the network, and every log line is written in UTC"]),
    ("14.6 Incident readiness", [f"{DO}.incident.severity", f"{DO}.incident.actions", f"{DO}.incident.comms", f"{DO}.vulnerability.intake"]),
    ("15.1 Secure storage", [f"{IA}.tokens_and_sessions.google_refresh_token", f"{DT}.rest_and_keys.key_lifecycle"]),
    ("15.2 Network security", [f"{DT}.transit.android_network_config", f"{DT}.transit.pinning"]),
    ("15.3 Platform interaction", [f"{AP}.headers_errors.mobile_hardening", f"{AP}.input_output.dom_xss"]),
    ("15.4 Sensitive screens", [f"{DT}.leakage.client_side"]),
    ("15.5 Release build hardening", [f"{AP}.headers_errors.mobile_hardening", "OVERVIEW:mobile_scope"]),
    ("15.6 App privacy", [f"{DT}.transit.android_network_config", "NOTE:no Play Data safety form applies: the APK is published on GitHub Releases and sideloaded (ADR-0007)"]),
    ("15.7 Backup exclusion", [f"{DT}.transit.android_network_config", f"{DT}.leakage.client_side"]),
    ("15.8 Web view settings", [f"{AP}.input_output.dom_xss", "NOTE:not applicable — the app has no web view; OAuth runs in Custom Tabs"]),
    ("15.9 Sensitive input fields", ["NOTE:not applicable — the app has no password or one-time-code field (no accounts)"]),
    ("15.10 Verified App Links", [f"{IA}.oauth", "NOTE:not built. How Google sends the owner back to the app is not built and not decided: a browser does not trust the certificate of our port (ADR-0068), so this way needs its own decision (ADR-0068, ADR-0073). Whatever way is decided, the way back into the app carries no token and opens no sensitive screen past the app lock"]),
    ("15.11 App integrity check", ["OVERVIEW:mobile_scope", "NOTE:not applicable — the RESILIENCE (R) profile is not chosen (waiver W-01) and there is no back end to check"]),
    ("15.12 Push content", ["NOTE:not applicable in version 1 — no push and no phone pop-up notifications (OD-AR-1, decided by the Developer 2026-12-17); in-app alert texts carry no values (title ≤ 80, message ≤ 300 characters — design/backend/integrations/integration-detail.json)"]),
]

VERIFY = {  # checklist 18.1: one method per SEC requirement (automated test, scan, code review, outside test) and where the test plan holds it
    "SEC-01": ("scan + code review", "import-boundary check in CI (no screen reads the database); review of every data path", "§7.3, §9.2"),
    "SEC-02": ("automated test + outside test", "device tests of the app lock (success, failure, timeout, background); own ASVS / MASVS check before the first public app release", "§9.2 (TR-13)"),
    "SEC-03": ("automated test", "widget tests: every amount of the owner's money masked while hide amounts is on, public bond facts still shown; stored values unchanged", "§9.15"),
    "SEC-04": ("automated test + code review", "route-vs-spec parity test (no export or share route exists); review of every outbound path", "§8.4, §9.15"),
    "SEC-05": ("automated test + scan", "provider contract tests with saved answers; scan for string-built SQL", "§9.2, §9.20"),
    "SEC-06": ("scan", "static scan of the release APK and the SDK adoption review (CR-SEC-03)", "§9.2"),
    "SEC-07": ("scan", "every package compared with the public lists of known weaknesses on every pull request, blocking high and critical", "§9.2"),
    "SEC-08": ("automated test + code review", "config/scripts/check-release-signature.sh on every release APK; review of the release workflow", "§9.6, §9.2"),
    "SEC-09": ("automated test", "error-body tests and generated requests, and a scan of the running engine: no stack trace, SQL, path, ISIN or amount", "§8.6, §9.2"),
    "SEC-10": ("code review", "the release gate record lists every security defect with its severity and its fix or waiver", "§12.3"),
    "SEC-11": ("automated test + scan + outside test", "Google connection tests (keys only in the Keystore, never in the log); APK storage hand checks; own ASVS / MASVS check", "§9.2 (TR-14), §9.14"),
    "SEC-12": ("automated test", "device test: the recent-apps preview shows no app content; a screenshot works on Android 13 and newer and is refused on Android 9 to 12", "§9.15"),
    "SEC-13": ("scan", "manifest and network-config check of the release APK (allowBackup false, cleartext only to loopback)", "§9.2"),
    "SEC-14": ("scan + automated test", "APK network hand check and a scan of the running engine; device test: no plain-text traffic leaves the phone", "§9.2"),
    "SEC-15": ("automated test + outside test", "nonce tests on every operation (missing or wrong → 401); Google grant tests (expired, revoked, disconnect revokes)", "§9.2, §9.20"),
    "SEC-16": ("automated test", "one test per core data rule in the engine (held-bond and goal delete refused, the websites' facts read-only, an own value outside its field refused)", "§9.2"),
    "SEC-17": ("code review + scan", "review that bonds.db stays in app-private storage; MASTG storage hand check of the release APK", "§9.2"),
    "SEC-18": ("automated test", "generated requests against every operation (bounds, closed fields) and rate-group 429 tests", "§8.6, §9.2"),
    "SEC-19": ("scan", "secret scan of the repository on every pull request (SEC-P10)", "§9.2"),
    "SEC-20": ("automated test", "faults on purpose (slow or down source, size cap) and outside-service tests with saved answers", "§9.13, §9.20"),
}

VERIFY_RULES = [  # checklist 18.3, 18.7, 18.9 — process rules this document sets
    "Each feature spec lists, as acceptance criteria, the SEC requirements it touches (written with the feature specs, requirements checklist 08).",
    "A feature that touches the app lock, the nonce, the Google connection, cryptography, the backup or personal data (the e-mail address, feedback) gets a recorded security review by AGY (first) and Kimi (last) before it merges; the test plan §7.5 rule covers its tests.",
    "Each release record reports how many of the 20 SEC requirements have passing evidence (traceability matrix rows with Status Verified) out of 20.",
]

OBLIG = [  # checklist groups 16 (product obligations), 17 (abuse cases), 18 (verification plan)
    ("16.1 Secure by default", ["OVERVIEW:secure_by_default"]),
    ("16.2 Attack surface limited", [f"{AP}.config.floor", f"{AP}.headers_errors.mobile_hardening"]),
    ("16.3 Security updates", ["NOTE:security fixes ship as a new signed APK on GitHub Releases, and the app's once-a-day update check tells the owner (SEC-08); the app cannot require a minimum version — no forced-update rule is designed for version 1"]),
    ("16.4 Support period stated", [f"{DO}.vulnerability.support_period"]),
    ("16.5 Vulnerability disclosure", [f"{DO}.vulnerability.intake", f"{DO}.vulnerability.patch_sla", "NOTE:there is no product website, so no security.txt; SECURITY.md is the published contact"]),
    ("16.6 Incident and breach notification", [f"{DO}.incident.regulatory_clocks"]),
    ("16.7 Email authenticity", ["NOTE:not applicable — the app sends mail only from the owner's own Gmail account; there is no product mail domain"]),
    ("16.8 Domain protection", ["NOTE:not applicable — the product has no domain; it is published on GitHub Releases"]),
    ("16.9 Denial-of-service resilience", ["NOTE:not applicable — there is no public endpoint; the engine listens only on 127.0.0.1 inside the phone"]),
    ("17.1 Abuse cases are written per risk area", [f"{DO}.threat_model.abuse_cases", f"{AP}.abuse.abuse_cases"]),
    ("17.2 Business-flow limits", [f"{AP}.abuse.bots", f"{AP}.abuse.business_limits"]),
    ("17.3 SMS and email cost abuse", ["NOTE:not applicable — no SMS, one-time code or invitation exists; alert e-mail goes only to the owner's own address from the owner's own Gmail, and the test e-mail is in a rate group"]),
    ("17.4 User content abuse", ["NOTE:not applicable — nothing is posted for others; feedback goes privately to the Developer"]),
    ("18.1 Method per requirement", ["NOTE:each SEC requirement has its method in the verification table below"]),
    ("18.2 ASVS checklist mapped", [f"{LK}.asvs", "NOTE:the mapping is per ASVS chapter (and MASVS group) to a design answer and SEC requirements; a line-by-line item map is not kept"]),
    ("18.3 Security acceptance criteria per feature", ["NOTE:rule 1 below; the feature specs are written next (requirements checklist 08)"]),
    ("18.4 Security tests in the test plan", ["NOTE:the test plan §9.2 holds static analysis, dependency and secret scans, the dynamic scan, the nonce test on every operation (the one role), one test per core data rule and the misuse cases T-01 to T-03"]),
    ("18.5 Independent test before first release", [f"{DO}.dynamic.external_check", "NOTE:who does it and at what cost is still open (OQ-10)"]),
    ("18.6 Traceability rows", ["NOTE:every SEC requirement has a row in docs/planning/traceability-matrix.json (20 security rows)"]),
    ("18.7 Security review for high-risk features", ["NOTE:rule 2 below"]),
    ("18.8 Re-test cadence", [f"{DO}.dynamic.external_check", "NOTE:the outside check is repeated after a major architecture change, but no 12-month repeat is set"]),
    ("18.9 Security requirement coverage measured", ["NOTE:rule 3 below"]),
]

ERRORS = [  # checklist group 20: common security requirement errors, each checked against this document
    ("20.1 Design written as requirement", "avoided", "SEC-01…20 are restated as guarantees a test or review can decide (CR-SEC-01, §4); tools and products stay in the design"),
    ("20.2 No level chosen", "avoided", "ASVS 5.0 Level 2 and MASVS 2.1 Level 2 without R are chosen at the top and in §3"),
    ("20.3 UI-only access control", "avoided", "SEC-16 and §10 (8.1): business guards hold in the engine; hide amounts is never a security filter"),
    ("20.4 Untestable wording", "avoided", "every SEC requirement has a method and a check in the verification table (§13)"),
    ("20.5 Privacy left out", "avoided", "minimisation, retention, erasure and the data-subject position are in §10 (9.5, 9.6, 9.12, 9.15)"),
    ("20.6 Obligations missed", "partly", "the disclosure contact is published (SECURITY.md) and the regulation screen shows no breach clock applies; the support period and the patch times are not yet published (HO-SEC-06, §13 16.4, 16.5)"),
    ("20.7 Tokens in browser storage", "not applicable", "no web app (§9, 7.5)"),
    ("20.8 JWT accepted unchecked", "not applicable", "no JWT or ID token is issued or accepted (§9, 6.11)"),
    ("20.9 Backup leak", "avoided", "allowBackup=false (SEC-13) and the Keystore keys cannot be exported, so tokens never reach a new device through cloud backup (§12, 15.7)"),
    ("20.10 Detail written before the outline lock", "avoided", "the pass 1 lock (commit 18ef75bb) comes before the first pass 2 commit (§9); pass 1 chapters changed only by change request (check_locks.py)"),
]

def dig(node, path):
    for key in path.split("."):
        node = node[key]
    return node


def released(v):
    return re.sub(r"-dev\.\d+", "", str(v))


def cell(v):
    if isinstance(v, (list, dict)):
        v = json.dumps(v, ensure_ascii=False)
    return str(v if v not in (None, "") else "—").replace("|", "/").replace("\n", " ")


def build():
    s = rt.load(SEC / "security-design.json")
    ov = s["overview_2026_12"]
    reqs = s["baseline_security_plan"]["sections"]["4_security_requirements"]["requirements"]
    ca = s["current_alignment_2026_12"]
    cur16 = {x["id"]: x for x in ca["A16_requirement_wording"]["requirements"]}

    def notes_for(r):
        """Alignment notes (other than A16) that name this requirement, or a SEC-P item its baseline text depends on."""
        ids = {r["id"]} | set(re.findall(r"SEC-P\d+", r["text"]))
        out = []
        for key, v in ca.items():
            if key.startswith("A16"):
                continue
            body = json.dumps(v, ensure_ascii=False)
            if any(re.search(r"(?<![\w-])" + re.escape(i) + r"(?![\w-])", body) for i in ids):
                out.append(key.split("_", 1)[0])
        return out
    asvs = list(rt.rows(SEC / "asvs-l2.json"))
    masvs = list(rt.rows(SEC / "masvs-l2.json"))
    tm = rt.load(SEC / "threat-model.json")
    rk = rt.load(SEC / "risks.json")
    cls = list(rt.rows(ROOT / "design/db/governance/classification.json"))
    L = []
    a = L.append
    a("# Security requirements — DK Bond Tracker")
    a("")
    a("**Baseline = OWASP ASVS 5.0, Level 2 · mobile profile = OWASP MASVS 2.1, Level 2 without RESILIENCE (waiver W-01).**")
    a("")
    a("| | |")
    a("|---|---|")
    a(f"| Version | {VERSION} · {DATE} · PROVISIONAL (final signature at step 6.2) |")
    a(f"| Source | GENERATED by `docs/reviews/requirements/gen_security_requirements.py` from `design/security/security-design.json` {released(s.get('version', '—'))} and its companion files (locked: `design/security/lock-record.json`). Change the sources, never this file |")
    a(f"| Security lead | the Developer — owns the security requirements and approves them; the PM (Claude) keeps the design current; AGY (first) and Kimi (last) review ({cell(ov['owner_and_approver'])}) |")
    a("| Approval | approver: Adi-Mudi, the Developer (security lead, privacy contact, architect and product owner — one person); approved PROVISIONAL on 2026-12-19 for version 0.2.0 (`docs/planning/locks/security-requirements-v0.3.0.json`); a change raises the version and is approved again |")
    a(f"| Counts | {len(reqs)} requirements · {len(asvs)} ASVS chapters and {len(masvs)} MASVS groups tailored · {len(tm['stride'])} STRIDE threats · {len(rk['accepted_risks'])} accepted risks |")
    a("")
    a("## 1. Entry: inputs in hand")
    a("")
    a("- **Problem and stakeholders:** `docs/planning/problem.json`, `docs/planning/stakeholders.json`.")
    a("- **Regulation screen:**")
    for law, verdict in ov["regulation_check"].items():
        a(f"  - {law}: {cell(verdict)}")
    a("- **Data inventory (by class):**")
    by = {}
    for r in cls:
        where = r.get("column") if str(r.get("table", "")).startswith("(") else f"{r.get('table')}.{r.get('column')}"
        by.setdefault(r.get("classification", "—"), []).append(f"{where} {r.get('table')}" if str(r.get("table", "")).startswith("(") else where)
    for c in ("restricted", "confidential", "internal", "public"):
        if c in by:
            a(f"  - {c}: {', '.join(by[c])}")
    a(f"- **Classification scheme:** {cell(s['data_transport_2026_12']['classification']['scheme'])}")
    a("")
    a("## 2. Order of work")
    a("")
    a("Data classification → regulations and baseline level → abuse and risk cases → requirements per area → acceptance criteria per feature → verification plan → approval.")
    a("")
    a("## 3. Baseline level, tailoring, bug bar and exceptions")
    a("")
    a("- **Level rule:** Level 1 only for an app with no personal data; Level 2 for an app with accounts or personal data; Level 3 for special-category data or a regulated critical service. This app holds personal data (the optional e-mail address, feedback text) and restricted secrets, but no special-category data and no critical service, so **Level 2**; the level is reviewed when data sensitivity changes.")
    a(f"- **MASVS profile:** {cell(ov['mobile_scope'])}")
    a(f"- **Baseline note:** {cell(ov['requirements_baseline'])}")
    a("")
    a("**ASVS 5.0 tailoring (by chapter):**")
    a("")
    a("| Chapter | Title | Applicability | Status | Verification |")
    a("|---|---|---|---|---|")
    for r in asvs:
        a(f"| {cell(r['chapter'])} | {cell(r['title'])} | {cell(r['applicability'])} | {cell(r['status'])} | {cell(r['verification'])} |")
    a("")
    a("**MASVS 2.1 tailoring (by control group):**")
    a("")
    a("| Control group | Applicability | Evidence |")
    a("|---|---|---|")
    for r in masvs:
        a(f"| {cell(r['control_group'])} | {cell(r['applicability'])} | {cell(r['evidence'])} |")
    a("")
    a(f"- **Security bug bar:** patch deadlines — {cell(s['devsecops_2026_12']['vulnerability']['patch_sla'])} Incident severity — {cell(s['devsecops_2026_12']['incident']['severity'])} A release is blocked by any open critical or high finding (pull-request template, Security item).")
    wp = rk["waiver_path"]
    a(f"- **Exception rule:** request — {cell(wp.get('request'))}; approver — {cell(wp.get('approver'))}; expiry — {cell(wp.get('expiry'))}; register — `design/security/risks.json` › waivers (W-01: MASVS-RESILIENCE, expiry 2027-12-17 or earlier if enterprise features arrive).")
    a("")
    a("## 4. Requirements")
    a("")
    a("Every requirement is a release gate (priority Must, NFR-SEC-001), owned by the Developer, verified by test and by review (Test Plan §9, AGY as security reviewer).")
    a("")
    a("The statements are the current wording of the design (alignment note A16, CR-SEC-01); the approved baseline text stays in `design/security/security-design.json` as history. Column Notes names the other alignment notes that apply to a requirement.")
    a("")
    a("| ID | Statement | Source | Notes | Priority | Verification | Owner | Status |")
    a("|---|---|---|---|---|---|---|---|")
    for r in reqs:
        cur = cur16[r["id"]]
        a(f"| {r['id']} | {cell(cur['text'])} | {cell(cur['source'])} | {', '.join(notes_for(r)) or '—'} | Must | test (security tests, Test Plan §9) and review (AGY) | the Developer | designed |")
    a("")
    a("**Alignment notes of the design (current_alignment_2026_12, A16 is the table above):**")
    a("")
    for k, v in s["current_alignment_2026_12"].items():
        if k.startswith("A16"):
            continue
        txt = (v.get("text") or v.get("now")) if isinstance(v, dict) else v
        if isinstance(v, dict) and not txt:
            txt = "; ".join(f"{x}: {v[x]}" for x in v if x != "replaces")
        a(f"- **{k.split('_', 1)[0]}** ({k.split('_', 1)[1].replace('_', ' ')}): {cell(txt)}")
    a("")
    a("## 5. Compliance matrix")
    a("")
    a("| SEC | ASVS / MASVS / control | Regulation clause | Threats and abuse cases |")
    a("|---|---|---|---|")
    for r in reqs:
        threats = [t["id"] for t in tm["stride"] if r["id"] in str(t.get("mitigation", ""))]
        pats = [p["id"] for p in tm["attack_patterns"] if r["id"] in str(p.get("control", ""))]
        a(f"| {r['id']} | {cell(cur16[r['id']]['source'])} | none applies (§1) | {', '.join(threats + pats) or '—'} |")
    a("")
    a("## 6. Threat model feeds the requirements")
    a("")
    a("| Threat | STRIDE | Threat | Mitigation | Status |")
    a("|---|---|---|---|---|")
    for t in tm["stride"]:
        a(f"| {t['id']} | {cell(t.get('stride'))} | {cell(t.get('threat'))} | {cell(t.get('mitigation'))} | {cell(t.get('status'))} |")
    a("")
    a("Risks accepted instead of mitigated (each with owner and review date):")
    a("")
    for x in rk["accepted_risks"]:
        a(f"- **{x['id']}** {cell(x['risk'])} — {cell(x.get('treatment'))} (owner {cell(x.get('owner'))}, review {cell(x.get('review_date'))})")
    a("")
    a("## 7. Requirement areas")
    a("")
    a("| Area | Requirements | Detailed in (security design) |")
    a("|---|---|---|")
    for area, ids, where in AREAS:
        a(f"| {area} | {', '.join(ids) or '—'} | {where} |")
    a("")
    a("## 8. Difference from the checklist")
    a("")
    a("- IDs: the checklist asks for SEC-NNN; the requirements keep SEC-NN (SEC-01…SEC-20), already cited by the traceability matrix, the Test Plan and the designs. No ID is ever reused.")
    a("- One source: the security design holds the requirements; this document is generated from it (`--check`).")
    a("")
    def topics(items):
        for title, refs in items:
            a(f"### {title}")
            a("")
            for ref in refs:
                if ref.startswith("NOTE:"):
                    a(f"- Note — {cell(ref[5:])} — *this document*")
                elif ref.startswith("OVERVIEW:"):
                    a(f"- {cell(s['overview_2026_12'][ref[9:]])} — *design/security/security-design.json › overview_2026_12.{ref[9:]}*")
                else:
                    a(f"- {cell(dig(s, ref))} — *design/security/security-design.json › {ref}*")
            a("")

    a("## 9. Authentication and sessions")
    a("")
    a("Pass 2, written after the pass 1 lock (`docs/planning/locks/security-requirements-pass1-v0.2.0.json`). Each checklist topic with what the security design settles, quoted from its one source.")
    a("")
    topics(AUTH)
    a("## 10. Authorization and data protection")
    a("")
    a("Pass 2. Each checklist topic with what the security design settles, quoted from its one source.")
    a("")
    topics(DATA)
    a("## 11. API protection, secrets, external calls and supply chain")
    a("")
    a("Pass 2. Each checklist topic with what the security design settles, quoted from its one source.")
    a("")
    topics(SUPPLY)
    a("## 12. Logging, detection and the Android app")
    a("")
    a("Pass 2. Each checklist topic with what the security design settles, quoted from its one source.")
    a("")
    topics(MOBILE)
    a("## 13. Product obligations, abuse cases and verification")
    a("")
    a("Pass 2. Each checklist topic with what the security design settles, quoted from its one source.")
    a("")
    topics(OBLIG)
    a("### Verification table (18.1)")
    a("")
    a("| SEC | Method | Check | Test plan |")
    a("|---|---|---|---|")
    for sid, (m, how, where) in VERIFY.items():
        a(f"| {sid} | {m} | {cell(how)} | {where} |")
    a("")
    a("### Rules this document sets")
    a("")
    for i, r in enumerate(VERIFY_RULES, 1):
        a(f"{i}. {r}")
    a("")
    a("## 14. Approval, change control and exit")
    a("")
    a("### 19.1 Frozen before the first feature")
    a("")
    a("- This document (version 0.2.0) is locked whole (`docs/planning/locks/security-requirements-v0.3.0.json`) and is baselined with the other requirements at step 4.3; no feature is built before that baseline.")
    a("")
    a("### 19.2 Approval record")
    a("")
    a("- The approver, approval date and version are in the table at the top. A change to the document or to its sources raises the version, needs a change request (CR-SEC-nn) and a new lock record, and is approved again — before development, not during it.")
    a("")
    a("### 19.3 Reviewers")
    a("")
    a("- Security lead, privacy contact, architect and product owner are one person, the Developer, who approves. AGY and OpenCode reviewed every batch with the same brief (`docs/reviews/requirements/security-batch01…07`).")
    a("")
    a("### 19.4 Review triggers")
    a("")
    a(f"- Reviewed at every release, and reopened when: {cell(s['lock_2026_12']['reopen'])} — *design/security/security-design.json › lock_2026_12.reopen*")
    a("")
    a("### 20. Common errors checked")
    a("")
    a("| Error | Result | Where |")
    a("|---|---|---|")
    for e, res, where in ERRORS:
        a(f"| {e} | {res} | {cell(where)} |")
    a("")
    a("### 21. Exit")
    a("")
    a("- 21.1 Groups 1–20 are each ticked or marked not applicable with a reason in the batch records (`docs/reviews/requirements/security-batch01.json` … `security-batch07.json`).")
    a("- 21.2 The security requirements are approved (PROVISIONAL) and locked; they are baselined at step 4.3. The security design they come from is already written and locked (`design/security/lock-record.json`), so Design · Security is not blocked.")
    a("")
    return "\n".join(L)


def main():
    text = build()
    if "--check" in sys.argv:
        ok = OUT.exists() and rt.text(OUT) == text
        print("security requirements: " + ("current" if ok else "stale — run without --check"))
        return 0 if ok else 1
    rt.save(OUT, text)
    print(f"security requirements written: {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
