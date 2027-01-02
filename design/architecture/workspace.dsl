/*
 * DK Bond Tracker — architecture model (Structurizr DSL), the one model every C4 view is drawn from.
 * version: 0.4.0-dev.1+every-part-has-an-id · 2026-12-30 · owner: the Developer · PROVISIONAL
 * Sources: design/backend (Stage 1–10, ADR-BE-0001…0010), contracts/ (0.5.0), design/db (db-baseline-1.1.0),
 *          design/security, design/integration, design/deployment, observability/ (all locked PROVISIONAL).
 * Rendered images are generated from this file and never edited by hand.
 */
workspace "DK Bond Tracker" "A personal, local-first Android app that tracks one owner's bond holdings, payouts and goals." {

    !identifiers hierarchical
    !impliedRelationships com.structurizr.model.CreateImpliedRelationshipsUnlessSameRelationshipExistsStrategy

    configuration {
        scope softwaresystem
    }

    model {
        owner = person "Owner" "PER-01: The only user: an individual investor in India who records bonds, payouts and goals. Also the Developer." "Person"

        dkbt = softwareSystem "DK Bond Tracker" "SYS-01: Android app: Flutter shell + embedded Python engine + SQLite, all on the owner's phone; no server." {
            !docs README.md
            !decisions adr madr

            shell = container "App shell" "CNT-01: Screens, app lock, engine starter, API client, SecretStore bridge, shell log." "Flutter / Dart" "Mobile"
            engine = container "Engine" "CNT-02: Local HTTPS API on 127.0.0.1 with a free port at each start (contract 0.5.0): business rules, single DB writer, fetchers, jobs, logs." "Python 3.13 (serious_python)" "Engine"
            db = container "bonds.db" "CNT-03: Holdings, payouts, goals, alerts, bond facts cache, audit tables; forward-only migrations." "SQLite (WAL)" "Database"
            logs = container "Log folder" "CNT-04: files/logs/: engine.jsonl (4 × 1 MB) + shell.jsonl (1 MB), 7 days; read only over USB from a debuggable build." "JSON lines" "Files"
            secrets = container "Secure storage" "CNT-05: Google tokens and the backup locking key; Android Keystore-backed; never in the DB or logs." "Android Keystore" "Store"
        }

        android = softwareSystem "Android OS" "EXT-01: Keystore, biometric / PIN prompt, Custom Tabs browser, app sandbox, ApplicationExitInfo." "External"
        sources = softwareSystem "Public bond data sources" "EXT-02: 17 public sources (NSDL India Bond Info, Bond Central, India Bonds, NSDL, CDSL, exchanges, rating agencies, issuers): bond facts read by HTTPS GET; no SLA, no account." "External"
        google = softwareSystem "Google (OAuth, Gmail, Drive)" "EXT-03: Optional: sign-in with PKCE; sends alert copies and feedback mail from the owner's Gmail; keeps the encrypted backups in the hidden app folder of the owner's Drive (off until its proofs pass)." "External"
        github = softwareSystem "GitHub" "EXT-04: Source, CI, Releases (signed APK); the app's daily update check reads the latest release." "External"
        developer = person "Developer" "PER-02: Builds, signs and releases the APK; reads logs over USB; the same person as the owner." "Person"

        owner -> dkbt.shell "Unlocks, reads, records" "Touch"
        dkbt.shell -> dkbt.engine "Calls the API (nonce header, request id, ETag / If-Match)" "JSON over HTTPS, loopback"
        dkbt.engine -> dkbt.db "Reads and writes (one writer, transactions)" "sqlite3"
        dkbt.engine -> dkbt.logs "Writes log lines and the daily metrics summary" "File append" "Async"
        dkbt.shell -> dkbt.logs "Writes shell log lines" "File append" "Async"
        dkbt.shell -> dkbt.secrets "Stores / reads the Google tokens and the backup key for the engine" "Platform channel"
        dkbt.engine -> dkbt.shell "Asks for the Google tokens and the backup key through the SecretStore bridge (first-build spike)" "SecretStore port, ADR-BE-0008"
        dkbt.shell -> android "Asks for the biometric prompt, opens Custom Tabs, reads exit reasons" "Android platform APIs"
        dkbt.engine -> sources "Fetches bond facts (GET only, timeouts, breaker)" "HTTPS"
        dkbt.engine -> google "Exchanges OAuth tokens (when connected)" "HTTPS, OAuth 2.0 + PKCE"
        dkbt.engine -> google "Sends feedback from the outbox and alert copies from a job (when connected)" "HTTPS, Gmail API" "Async"
        dkbt.engine -> google "Saves, lists and restores the encrypted backup (flag DRIVE_BACKUP off until its proofs pass)" "HTTPS, Drive API v3"
        dkbt.engine -> github "Checks the latest release once a day" "HTTPS" "Async"
        developer -> github "Pushes code, merges PRs, publishes releases" "git, HTTPS"
        developer -> dkbt.logs "Pulls logs from a debuggable build" "adb over USB"
        owner -> github "Downloads and installs the APK (sideload)" "HTTPS"

        deploymentEnvironment "Release" {
            deploymentNode "Owner's Android phone" "Android 9+ (API 28+, decided 2026-12-20), arm64" "Android" {
                deploymentNode "App sandbox (applicationId, release build)" "The release app's private process and files: shell, engine, bonds.db and logs; no other app can read them." "Android app process" {
                    containerInstance dkbt.shell
                    containerInstance dkbt.engine
                    containerInstance dkbt.db
                    containerInstance dkbt.logs
                }
                deploymentNode "Android Keystore" "Hardware-backed key store; holds the keys of the release build's Google tokens and backup." "Hardware-backed" {
                    containerInstance dkbt.secrets
                }
            }
        }
        deploymentEnvironment "Staging" {
            deploymentNode "Reference test phone" "Android, the TEST app com.dkbondtracker.app.test" "Android" {
                deploymentNode "App sandbox (TEST app)" "The TEST app's own process, files, database and logs, separate from the real app; made like a release (ADR-0074)." "Android app process" {
                    containerInstance dkbt.shell
                    containerInstance dkbt.engine
                    containerInstance dkbt.db
                    containerInstance dkbt.logs
                }
                deploymentNode "Android Keystore (staging entries)" "The staging build's own Keystore entries (deployment environments.isolation)." "Hardware-backed" {
                    containerInstance dkbt.secrets
                }
            }
        }
    }

    views {
        systemContext dkbt "Context" "System context: the owner, the app and the outside systems it reaches." {
            include *
            autoLayout lr
        }
        container dkbt "Containers" "Containers inside the app on the phone, and what they talk to." {
            include *
            autoLayout lr
        }
        deployment dkbt "Release" "Deployment-Release" "The release build on the owner's phone." {
            include *
            autoLayout lr
        }
        deployment dkbt "Staging" "Deployment-Staging" "The staging build on the reference test phone." {
            include *
            autoLayout lr
        }
        styles {
            relationship "Relationship" {
                style solid
            }
            relationship "Async" {
                style dashed
            }
            element "Person" {
                shape Person
            }
            element "External" {
                background #8a8a8a
                color #ffffff
            }
            element "Database" {
                shape Cylinder
            }
            element "Mobile" {
                shape MobileDevicePortrait
            }
            element "Engine" {
                shape Hexagon
            }
            element "Files" {
                shape Folder
            }
            element "Store" {
                shape Cylinder
                background #5a6b7d
                color #ffffff
            }
        }
    }
}
