"""Requirement → data map (HAND-MAINTAINED SOURCE for the Requirements Coverage run, checklist S4).

Every requirement in scope (global PRD v1.4: 262 incl. DS-01..06 since CR-010 and AF-A12, AF-A13, ST-X7, ST-X8 since CR-012, WL-D9, PF-E10 since CR-015 · DB requirements v1.6: 48) is mapped to the entities it creates (C),
reads (R), updates (U) or deletes (D) — or given a recorded "no data" reason. The generator
(tools/db-design/gen_coverage.py) expands every acceptance criterion to its own inventory row (S4-16.2).
Entity codes: IC issuer_company · DS data_source · BI bond_instrument · ICH instrument_change · IR instrument_rating · GO goal · BP bond_position ·
WE watchlist_entry · HO holding · MP monthly_payment · CL change_log · AL alert · SS source_snapshot · FR fetch_run ·
JR job_run · AS app_settings · FO feedback_outbox · UC update_check.
Spec syntax: "BI:R HO:CU" (entity:actions) or "-<CODE>" (no data, reason below). A requirement repeated in the PRD
(duplicate id) is keyed "<id>#2".
"""
NO_DATA = {
 "UI": "presentation, layout or navigation only — nothing stored",
 "NOEXP": "a prohibition (no export / no purge / no reset / no theme picker) — enforced by absence; nothing stored",
 "V11": "parked: v1.1 / coming soon (DBC-H1..H4, WL-C34, WL-D6..D8, PF-E10, ST-X7, ST-X8) — no MVP data",
 "PERF": "non-functional response target — served by the P3 indexes; no element",
 "ASSUME": "scope assumption — no element",
 "FIXTURE": "design-review fixture (locked roster) — sample data, not a stored rule",
 "FMT": "display format — the stored canonical form is in conventions.json §3–4",
 "NOREC": "recent searches are not stored (privacy; nothing kept)",
 "FILE": "a copy of the whole database as a file beside it — no element of the database",
 "SUPER": "superseded by DBC-11 (no automatic watchlist deletion in MVP) — no longer used since CR-010: the schema supports both",
}
TOPBAR = "FR:R AL:R AS:R"
FETCH = "FR:C SS:C BI:CU IC:CU ICH:C IR:CU DS:R"
PRD = {
 "AF-A1": "-UI", "AF-A2": "AL:R AS:RU", "AF-A3": "FR:R", "AF-A4": "FR:R", "AF-A5": "FR:R", "AF-A6": "-UI", "AF-A7": "-UI",
 "AF-A8": "-UI", "AF-A9": "-UI", "AF-A10": "-UI", "AF-A11": "-NOEXP", "AF-A12": "-UI", "AF-A13": "-UI", "AF-A14": "-UI", "AF-A15": "-UI",
 "WL-A1": TOPBAR, "WL-A2": "BP:R WE:R", "WL-A3": "WE:R AL:R", "WL-A4": "-UI", "WL-A5": "-UI",
 "WL-B1": "AL:R", "WL-B2": "AL:U", "WL-B3": "AL:U",
 "WL-C1": "-UI", "WL-C2": FETCH, "WL-C3": "FR:R SS:R", "WL-C4": "BP:R WE:R HO:R BI:R IC:R", "WL-C5": "BI:R IC:R",
 "WL-C6": "BI:R", "WL-C7": "BI:R", "WL-C8": "BI:R", "WL-C9": "-V11", "WL-C10": "BI:R", "WL-C11": "BP:C", "WL-C12": "BP:R",
 "WL-C13": "BP:C", "WL-C14": "BP:C WE:C CL:C IC:C BI:C",
 "WL-D1": "BP:R WE:R HO:R BI:R IC:R", "WL-D2": "HO:R MP:R", "WL-D3": "HO:R", "WL-D4": "HO:R MP:R BI:R", "WL-D5": "BP:R WE:R BI:R",
 "WL-D6": "-V11", "WL-D7": "-V11", "WL-D8": "-V11", "WL-D9": "-UI", "WL-D10": "BP:R WE:R BI:R", "WL-D11": "BP:R WE:R BI:R AS:RU",
 "WL-E1": "HO:C", "WL-E2": "BP:U GO:R", "WL-E3": "-UI", "WL-E4": "HO:C WE:U MP:C CL:C",
 "WL-F1": "-UI", "WL-F2": "CL:R ICH:R BP:U", "WL-F3": "CL:D WE:D BP:D", "WL-F4": "-UI", "WL-F5": "BP:R WE:R BI:R IR:R", "WL-F6": "BI:R DS:R",
 "WL-G1": "WE:R AL:R", "WL-G2": "-UI", "WL-G3": "-UI",
 "WL-H1": "-UI", "WL-H2": "-UI", "WL-H3": "-UI", "WL-H4": "BP:R", "WL-H5": "BP:R WE:R BI:R AS:R", "WL-H6": "-UI", "WL-H7": "FR:CR ICH:CR BI:RU",
 "WL-C15": "-UI", "WL-C16": "-UI", "WL-C17": "-UI", "WL-C18": "-UI", "WL-C19": "-UI", "WL-C20": "-UI", "WL-C21": "-UI",
 "WL-C22": FETCH, "WL-C23": "-UI", "WL-C24": "BI:R", "WL-C25": "BI:R", "WL-C26": "BI:R", "WL-C27": "BI:R", "WL-C28": "-UI", "WL-C29": "BI:R", "WL-C30": "BP:CU BI:R CL:C", "WL-C31": "BI:R ICH:R", "WL-C32": "BI:R FR:R", "WL-C33": "-UI", "WL-C34": "-V11", "WL-C35": "BI:R", "WL-C36": "BI:R ICH:R", "WL-C37": "BI:R", "WL-C38": "BI:R", "WL-C39": "-UI", "WL-C40": "BI:R BP:CU", "WL-C41": "BI:R BP:R", "WL-C42": "MD:R MT:R", "WL-C43": "BI:R", "WL-C44": "-UI", "WL-C45": "BI:R BP:R", "WL-C46": "BI:R",
 "WL-X1": FETCH, "WL-X2": "BP:CU WE:CUD HO:C CL:CD", "WL-X3": "-PERF", "WL-X4": "HO:R BI:R", "WL-X5": "BP:C",
 "WL-X6": "-ASSUME", "WL-X7": "JR:CU AS:R WE:D BP:D CL:D",
 "PF-A1": TOPBAR, "PF-A2": "HO:R", "PF-A3": "-UI", "PF-A4": "FR:CR",
 "PF-H1": "HO:R MP:R", "PF-H2": "HO:R BI:R IC:R MP:R", "PF-H3": "MP:R", "PF-H4": "HO:R MP:R", "PF-H5": "-FMT", "PF-H6": "-UI", "PF-H7": "-FIXTURE",
 "PF-P1": "MP:R HO:R BI:R IC:R", "PF-P2": "MP:R", "PF-P3": "MP:R", "PF-P4": "MP:R", "PF-P5": "-UI",
 "PF-D1": "-UI", "PF-D2": "HO:R MP:R", "PF-D3": "BI:R", "PF-D4": "BI:R FR:C SS:C ICH:C", "PF-D5": "MP:R",
 "PF-E1": "MP:R BI:R HO:R", "PF-E2": "MP:U", "PF-E3": "MP:U", "PF-E4": "MP:U", "PF-E5": "MP:R", "PF-E6": "MP:U", "PF-E7": "MP:U",
 "PF-E8": "MP:U", "PF-E9": "MP:UD", "PF-E10": "-V11",
 "PF-X1": FETCH, "PF-X2": "MP:CU", "PF-X3": "-PERF", "PF-X4": "MP:R HO:R", "PF-X5": "MP:U", "PF-X6": "-ASSUME",
 "DB-A1": TOPBAR, "DB-A2": "-UI", "DB-A3": "-UI", "DB-A4": "FR:CR",
 "DB-O1": "HO:R MP:R", "DB-O2": "HO:R MP:R", "DB-O3": "HO:R MP:R", "DB-O4": "HO:R BI:R IC:R", "DB-O5": "HO:R MP:R", "DB-O6": "HO:R MP:R", "DB-O7": "-UI",
 "DB-R1": "-UI", "DB-R2": "MP:R", "DB-R3": "MP:R", "DB-R4": "MP:R", "DB-R5": "MP:R", "DB-R6": "MP:R",
 "DB-C1": "MP:R", "DB-C2": "MP:R", "DB-C3": "MP:R", "DB-C4": "MP:R HO:R IC:R", "DB-C5": "-UI",
 "DB-D1": "-UI", "DB-D2": "BI:R IC:R HO:R MP:R", "DB-D3": "HO:R MP:R", "DB-D4": "MP:R", "DB-D5": "-UI", "DB-D6": "-UI",
 "DB-X1": "-UI", "DB-X2": "-UI", "DB-X3": "-UI",
 "ST-A1": "AS:RU", "ST-A2": "-UI", "ST-O1": "AS:R", "ST-O2": "AS:R", "ST-O3": "AS:R", "ST-P1": "AS:U", "ST-P2": "AS:U", "ST-P3": "AS:U",
 "ST-P4": "AS:R", "ST-N1": "AS:U", "ST-N2": "AS:U", "ST-N3": "AS:R AL:D", "ST-D1": "AS:U", "ST-D2": "AS:R", "ST-D3": "AS:R",
 "ST-X1": "-UI", "ST-X2": "-NOEXP", "ST-X3": "-NOEXP", "ST-X4": "AS:R", "ST-X6": "-UI", "ST-X5": "AS:RU", "ST-X7": "-V11", "ST-X8": "-V11",
 "AL-A1": TOPBAR, "AL-A2": "-UI", "AL-F1": "AL:R", "AL-E1": "AL:R", "AL-L1": "AL:R", "AL-L2": "AL:R", "AL-L3": "AL:R", "AL-L4": "AL:R",
 "AL-L5": "AL:R", "AL-L6": "AL:R", "AL-L7": "AL:CU BI:R HO:R WE:R", "AL-D1": "-UI", "AL-D2": "AL:R", "AL-D3": "AL:U HO:R", "AL-X1": "-UI", "AL-X2": "AL:R", "AL-X3": "-NOEXP",
 "SE-A1": TOPBAR, "SE-A2": "-UI", "SE-F1": "-UI", "SE-F2": "BP:R HO:R GO:R", "SE-E1": "-NOREC", "SE-E2": "-UI",
 "SE-R1": "BP:R HO:R GO:R", "SE-R2": "BP:R HO:R GO:R", "SE-R3": "HO:R BI:R IC:R MP:R", "SE-R4": "BP:R BI:R", "SE-R5": "GO:R BP:R",
 "SE-R6": "AS:R", "SE-N1": "BI:R", "SE-N2": "BI:R IC:R", "SE-N3": FETCH + " BP:C WE:C CL:C", "SE-N4": "-UI", "SE-N5": "-UI",
 "SE-X1": "-UI", "SE-X2": "-NOEXP",
 "AB-A1": TOPBAR, "AB-A2": "-UI", "AB-F1": "-UI", "AB-F2": "UC:RU", "AB-P1": "UC:R", "AB-P2": "UC:R FO:C", "AB-P3": "-UI",
 "AB-U1": "UC:R", "AB-U2": "UC:R", "AB-U3": "UC:U", "AB-X1": "-UI", "AB-X2": "-NOEXP", "AB-X3": "-NOEXP",
 "GL-01": "-UI", "GL-02": "GO:R", "GL-03": "-UI", "GL-04": TOPBAR, "GL-05": "GO:R", "GL-06": "-UI", "GL-07": "GO:R BP:R HO:R MP:R",
 "GL-08": "GO:R MP:R", "GL-09": "GO:R", "GL-10": "GO:R HO:R", "GL-11": "GO:R", "GL-12": "-UI", "GL-34": "GO:R", "GL-35": "-UI",
 "GL-36": "GO:R", "GL-13": "GO:C", "GL-14": "GO:R", "GL-15": "GO:R", "GL-16": "GO:C", "GL-27": "GO:U", "GL-17": "GO:U",
 "GL-23": "GO:U", "GL-29": "-UI", "GL-18": "GO:R HO:R MP:R", "GL-19": "GO:R HO:R MP:R", "GL-20": "HO:R", "GL-21": "MP:R",
 "GL-30": "GO:R HO:R MP:R", "GL-22": "BP:R MP:R", "GL-32": "BP:R", "GL-28": "GO:R MP:R", "GL-24": "HO:R MP:R", "GL-25": "GO:C",
 "GL-26": "-UI", "GL-31": "-UI", "GL-33": "FR:CR", "GL-X1": "BP:R HO:R MP:R", "GL-X2": "GO:CU", "GL-X3": "-PERF", "GL-X4": "GO:R",
 "GL-X5": "GO:U", "GL-X6": "-ASSUME", "GL-X7": "-UI",
 "ES-1": "-UI", "ES-2": "-UI", "ES-3": "-UI", "ES-4": "-UI", "ES-5": "-UI", "AF-X1": "-UI", "AF-X2": "-FMT",
 # Data Sources (CR-010): DS-01 seeded register · DS-02 excluded sites = absence · DS-03 merge by priority_rank · DS-04 cache_hours / retry · DS-05 minute_request_limit · DS-06 field_sources
 "DS-01": "DS:R", "DS-02": "-NOEXP", "DS-03": FETCH, "DS-04": "DS:RU FR:CU SS:C", "DS-05": "DS:R", "DS-06": "BI:CU SS:C", "DS-07": "DS:R",
 "DS-08": "BI:R ICH:C", "DS-09": "BI:CU SS:C", "DS-10": "BI:CU BP:R WE:R", "DS-11": "ICH:C", "DS-12": "-PERF",
}
DBC = {
 "DBC-01": "IC:R BP:C WE:R HO:R", "DBC-02": "BP:RD MP:R", "DBC-03": "IC:R", "DBC-04": "AS:RU", "DBC-05": "AS:R", "DBC-06": "HO:C AS:R",
 "DBC-07": "BP:U", "DBC-08": "BP:R AS:R", "DBC-09": "-ASSUME", "DBC-10": "HO:C", "DBC-11": "WE:D", "DBC-12": "FR:C",
 "DBC-13": "SS:C", "DBC-14": "SS:D FR:R JR:CU", "DBC-15": "BI:R IC:R DS:R", "DBC-16": "MP:C", "DBC-17": "MP:U HO:C", "DBC-18": "BI:U BP:C",
 "DBC-19": "HO:C MP:U", "DBC-20": "MP:U AL:C", "DBC-21": "BP:C", "DBC-22": "CL:D WE:D BP:D", "DBC-23": "HO:R", "DBC-24": "BP:U CL:C",
 "DBC-25": "MP:U", "DBC-26": "MP:R", "DBC-27": "BI:R HO:R", "DBC-28": "BI:U BP:CU", "DBC-29": "HO:R MP:R", "DBC-30": "AL:CU",
 "DBC-31": "MP:R GO:R", "DBC-32": "BI:CD IC:D ICH:D IR:D AL:D SS:D BP:R", "DBC-33": "HO:C BP:C", "DBC-34": "BI:U BP:CU HO:C", "DBC-35": "BP:CU", "DBC-36": "AS:U AL:R",
 "DBC-37": "MP:U", "DBC-38": "MP:D", "DBC-39": "IC:C BI:C BP:C", "DBC-40": "MP:U", "DBC-41": "BI:U IR:CU AL:C", "DBC-42": "AS:R",
 "DBC-43": "BP:D", "DBC-44": "AS:U", "DBC-49": "-FILE", "DBC-50": "BI:R BP:C", "DBC-51": "BI:R BP:CU", "DBC-52": "MD:CRD MT:CRD", "DBC-53": "SA:CRD", "DBC-54": "-UI", "DBC-55": "FJ:CRUD",
 "DBC-H1": "-V11", "DBC-H2": "-V11", "DBC-H3": "-V11", "DBC-H4": "-V11",
}
# Features (docs/planning/feature-component-map.json, FEAT-001..226, FEAT-240 and FEAT-242 to FEAT-250; build order = feature order) → CRUD.
FEAT = {
 1: TOPBAR, 2: "BP:R WE:R", 3: "WE:R AL:R", 6: "AL:R", 7: "AL:U", 9: FETCH, 10: "FR:R SS:R", 11: "BP:R WE:R HO:R BI:R IC:R",
 12: "BI:R IC:R", 13: "BI:R BP:C", 14: "BI:R", 15: "BI:R", 17: "BI:R", 18: "BP:C", 19: "BP:R", 20: "BP:C",
 21: "BP:C WE:C CL:C IC:C BI:C", 22: "BP:R WE:R HO:R BI:R IC:R", 23: "HO:R MP:R", 24: "HO:R", 25: "HO:R MP:R BI:R", 26: "BP:R WE:R BI:R",
 30: "HO:C", 31: "BP:U GO:R", 32: "GO:C", 33: "HO:C WE:U MP:C CL:C BP:U", 35: "CL:R ICH:R BP:U", 36: "CL:D WE:D BP:D BI:D IC:D ICH:D IR:D SS:D",
 38: "WE:R AL:R", 44: "BP:R", 45: "BP:R WE:R BI:R AS:RU", 47: "FR:C SS:C BI:RU ICH:CR FJ:CRUD",
 49: "GO:R", 51: TOPBAR, 52: "GO:R", 54: "GO:R BP:R HO:R MP:R", 55: "GO:R MP:R", 56: "GO:R", 57: "GO:R HO:R", 58: "GO:R",
 60: "GO:C", 61: "GO:R", 62: "GO:R", 63: "GO:C", 65: "GO:R HO:R MP:R", 66: "GO:R HO:R MP:R", 67: "HO:R", 68: "MP:R",
 69: "BP:R HO:R MP:R", 70: "GO:U", 71: "HO:R MP:R", 72: "GO:C", 74: "GO:U", 75: "GO:R MP:R", 77: "GO:R", 79: "BP:R",
 80: "FR:C SS:C BI:U", 81: "GO:R", 83: "GO:R",
 84: TOPBAR, 85: "HO:R MP:R", 87: "FR:C SS:C BI:U ICH:C", 88: "HO:R MP:R", 89: "HO:R BI:R IC:R MP:R", 90: "MP:R", 91: "HO:R MP:R",
 95: "MP:R HO:R IC:R BI:R", 96: "MP:R", 97: "MP:R", 98: "MP:R", 101: "HO:R MP:R", 102: "BI:R", 103: "BI:RU FR:C SS:C ICH:C",
 104: "MP:R", 105: "MP:R BI:R HO:R", 106: "MP:U", 107: "MP:U", 108: "MP:U", 109: "MP:R", 110: "MP:U", 111: "MP:U", 112: "MP:U",
 113: "MP:UD", 114: "FR:C SS:C BI:U", 115: "MP:U HO:C", 118: "MP:U SA:CRD",
 120: TOPBAR, 123: "FR:C SS:C BI:U", 124: "HO:R MP:R", 125: "HO:R MP:R", 126: "HO:R MP:R", 127: "HO:R BI:R IC:R", 128: "HO:R MP:R",
 129: "HO:R MP:R", 132: "MP:R", 133: "MP:R", 134: "MP:R", 135: "MP:R", 136: "MP:R", 137: "MP:R", 138: "MP:R", 139: "MP:R",
 140: "MP:R HO:R IC:R", 143: "BI:R IC:R HO:R", 144: "HO:R MP:R", 145: "MP:R",
 151: "AS:RU", 153: "AS:R", 154: "AS:R", 155: "AS:R", 156: "AS:U", 157: "AS:U", 158: "AS:U", 159: "AS:R", 160: "AS:U", 161: "AS:U",
 162: "AS:RU AL:D", 163: "AS:U", 164: "AS:R", 165: "AS:R", 169: "AS:R",
 170: TOPBAR, 172: "AL:R", 173: "AL:R", 174: "AL:R", 175: "AL:R", 176: "AL:R", 177: "AL:R", 178: "AL:U", 179: "AL:R", 181: "AL:R",
 182: "AL:U HO:R", 184: "AL:R",
 186: TOPBAR, 189: "BP:R HO:R GO:R", 192: "BP:R HO:R GO:R", 193: "BP:R HO:R GO:R", 194: "HO:R BI:R IC:R MP:R", 195: "BP:R BI:R",
 196: "GO:R BP:R", 197: "AS:R", 198: "BI:R", 199: "BI:R IC:R", 200: FETCH + " BP:C WE:C CL:C",
 205: TOPBAR, 208: "UC:RU", 209: "UC:R", 210: "UC:R FO:C", 212: "UC:R", 213: "UC:R", 214: "UC:U", 218: TOPBAR, 219: "FR:R", 220: "FR:R",
 240: "BI:R",
 241: "-V11",  # later: no table before it is planned (issue 534)
 242: "BI:R BP:RU CL:C",
 243: "BI:R",
 244: "-UI",
 245: "BI:R IC:R BP:R", 246: "BI:R BP:R", 247: "BI:R BP:R",
 248: "MD:CRUD MT:CRD FJ:CRUD", 249: "BI:R SS:R", 250: "BI:R IR:R",
}
# System and contract paths that are not page features (so every entity has a creator, S4-5.2).
SYSTEM = {
 "SYS-INSTALL": ("first install / first start (seed + settings rows, P6)", "DS:C AS:C UC:C"),
 "SYS-LEGACY-IMPORT": ("first start after the update: import of the old app's data (DC-018, NFR-CMP-002, operations/legacy-import.json, CR-022)",
                       "AS:C IC:C BI:C IR:C GO:C BP:C WE:C HO:C MP:C AL:C"),
 "SYS-MIDNIGHT": ("midnight job: raw data clear + alert retention + bonds only looked up (DBC-14, DBC-32, DBC-36)", "JR:CRU SS:D AL:D FR:R BI:D IC:D ICH:D IR:D BP:R"),
 "SYS-ALERT-RULES": ("engine alert rules: payout due/delayed, rating change, maturity, fetch failed", "AL:C HO:R MP:R BI:R FR:R"),
 "SYS-FETCH-MERGE": ("fetch merge: winner per field, history, every rating sentence of every website (B10, B11, DBC-41); then, and at each start of the engine, the clean-up of the bonds only looked up, which also removes their alerts, as it does inside Remove (DBC-32)", "SS:CRD BI:CRUD IC:CRUD ICH:CRD IR:CRUD AL:D BP:R DS:R FR:CU"),
 "CON-sendFeedback": ("contract sendFeedback / retryFeedback (About › Feedback row)", "FO:CRUD"),
 "CON-checkUpdates": ("contract checkUpdates / dismissUpdate", "UC:RU"),
}
