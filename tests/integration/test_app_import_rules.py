"""The import rules of the app must catch every kind of forbidden import and must never pass without checking a file."""
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "config/scripts/check_flutter_imports.sh"
GOALS = "features/goals/"


class AppImportRules(unittest.TestCase):
    def check(self, files):
        with tempfile.TemporaryDirectory() as d:
            for name, text in files.items():
                p = Path(d) / name
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(text, encoding="utf-8")
            return subprocess.run(["bash", str(SCRIPT), d], capture_output=True, text=True, check=False)

    def test_FEAT009_XC1_TC22_allowed(self):
        r = self.check({
            "main.dart": "import 'package:app/features/goals/presentation/pages/goals_page.dart';",
            GOALS + "presentation/pages/goals_page.dart": "import 'package:app/core/router/app_router.dart';\nimport 'package:app/features/goals/data/repositories/r.dart';",
            GOALS + "data/services/s.dart": "import 'package:http/http.dart';\nimport 'package:app/features/goals/domain/entities/goal.dart';",
            "core/network/a.dart": "import 'dart:io';\nimport 'package:http/http.dart';",
            "core/widgets/z.dart": "import 'package:flutter/services.dart';\nfinal a = HapticFeedback.vibrate;",
            GOALS + "data/repositories/r.dart": "import 'package:app/core/network/api_client.dart';",
            GOALS + "data/services/t.dart": "const c = MethodChannel('x');",
            "core/storage/a.dart": "import 'package:path_provider/path_provider.dart';",
            "core/theme/app_theme.dart": "final a = Color(0xFF000000);",
            "core/widgets/a.dart": "final a = AppColor.ink; final b = Colors.transparent;",
            GOALS + "domain/entities/goal.dart": "/* import '../x.dart'; */\npart 'goal.g.dart';"})
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_FEAT009_XC1_TC37_forbidden(self):
        app = "import 'package:app/"
        for name, line in {
            "core/router/a.dart": app + "features/goals/domain/x.dart';",
            GOALS + "domain/a.dart": app + "features/goals/data/x.dart';",
            GOALS + "domain/b.dart": "import 'package:flutter/material.dart';",
            GOALS + "data/a.dart": app + "features/goals/presentation/x.dart';",
            GOALS + "data/b.dart": "export 'package:app/features/alerts/data/x.dart';",
            GOALS + "presentation/a.dart": app + "features/goals/data/services/x.dart';",
            GOALS + "presentation/b.dart": "import 'package:http/http.dart';",
            GOALS + "presentation/c.dart": "import '../x.dart';",
            GOALS + "presentation/d.dart": "import 'package:app/core/a.dart'\n    if (dart.library.io) 'package:app/features/alerts/data/x.dart';",
            GOALS + "presentation/e.dart": "import 'package:path_provider/path_provider.dart';",
            "core/utils/a.dart": "import 'dart:io';",
            "core/utils/b.dart": "import 'package:http/http.dart';",
            "core/utils/c.dart": app + "core/network/engine.dart';",
            "core/widgets/b.dart": "import 'package:flutter_secure_storage/flutter_secure_storage.dart';",
            "shared/utils/a.dart": "import 'dart:io';",
            "core/widgets/c.dart": "final a = Color(0xFF000000);",
            "core/utils/d.dart": "import 'package:flutter/services.dart';",
            "core/widgets/h.dart": "const c = OptionalMethodChannel('x');",
            GOALS + "presentation/f.dart": "const c = MethodChannel('x');",
            GOALS + "presentation/g.dart": app + "core/network/api_client.dart';",
            GOALS + "presentation/h.dart": app + "core/network/generated/engine_api.dart';",
            GOALS + "domain/c.dart": app + "core/storage/secret_store.dart';",
            "core/widgets/i.dart": "final a = Color.from(alpha: 1, red: 1, green: 1, blue: 1);",
            "core/widgets/k.dart": "final a = MaterialColor(0xFF9C3B44, {});",
            "core/widgets/l.dart": "final a = ColorSwatch<int>(0xFF9C3B44, {});",
            "core/widgets/m.dart": "final a = Colors.transparent.withValues(red: 1, alpha: 1);",
            "core/widgets/j.dart": "final a = CupertinoColors.systemRed;",
            "core/widgets/f.dart": "final mk = Color.new;",
            "core/widgets/g.dart": "final mk = Color.fromARGB;",
            "core/widgets/d.dart": "final a = Colors.red;",
            "core/widgets/e.dart": "final a = TextStyle(fontSize: 14);",
            "core/b.dart": app + "main.dart';",
            GOALS + "data/services/db.dart": "final f = 'bonds.db';",
            "core/storage/old.dart": "final f = 'legacy-bonds.db';",
            "main.dart": "final f = 'files/bonds.new.db';"}.items():
            with self.subTest(name):
                r = self.check({name: line + "\n"})
                self.assertEqual(r.returncode, 1, r.stdout)
                self.assertIn(name, r.stdout)

    def test_an_empty_folder_is_not_a_pass(self):
        self.assertNotEqual(self.check({}).returncode, 0)


if __name__ == "__main__":
    unittest.main()
