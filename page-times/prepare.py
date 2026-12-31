"""prepare.py <root of a checkout>: makes the measuring app of this commit. TEST app in release mode, with its own engine
(saved answers in place of the websites) and its own folder of invented bonds. Every replacement must fit exactly once."""

import re
import sys
from pathlib import Path

ROOT = Path(sys.argv[1])
GIVEN = "/sdcard/Android/data/com.dkbondtracker.app.test/files/page-times"


def change(name, *pairs, to=None):
    text = (ROOT / name).read_text(encoding="utf-8")
    for old, new in pairs:
        found = len(re.findall(old, text, re.S))
        assert found == 1, f"{name}: {old[:60]!r} found {found} times"
        text = re.sub(old, lambda m, new=new: m.expand(new) if "\\1" in new else new, text, flags=re.S)
    (ROOT / (to or name)).write_text(text, encoding="utf-8")


# never the real app: also the release build has the id of the TEST app
change("apps/frontend/android/app/build.gradle.kts", (r'val isTest = name != "release"', "val isTest = true"))
change(
    "config/scripts/build_android.sh",
    (r"\^\(debug\|profile\)\$ \]\]", "^(debug|profile|release)$ ]]"),
    (r'flutter build apk "--\$KIND" --no-pub', 'flutter build apk "--$KIND"'),   # a release leaves the test package out of the plugins
    (r"TESTS=speed_test;", "TESTS=page_times;"),
)
MAIN = f'''
Future<void> main() async {{
  final binding = IntegrationTestWidgetsFlutterBinding.ensureInitialized()
    ..framePolicy = LiveTestWidgetsFlutterBindingFramePolicy.fullyLive;
  WidgetController.hitTestWarningShouldBeFatal = true;
  // Never the normal folder of the app: its bonds belong to another version.
  if (folder != 'journeys') throw StateError('no folder of its own');
  final support = \\1;
  data = Directory('${{support.path}}/$folder');
  final given = Directory('{GIVEN}');
  final [part, size] = File('${{given.path}}/part')
      .readAsStringSync()
      .trim()
      .split(' ');
  tell('mode', kReleaseMode ? 'release' : 'NOT release');
  if (part == 'put' || part == 'away') {{
    testWidgets('the invented bonds', (tester) async {{
      if (data.existsSync()) data.deleteSync(recursive: true);
      if (part == 'away') return;
      data.createSync(recursive: true);
      final file = File('${{given.path}}/bonds.db').copySync('${{data.path}}/bonds.db');
      tell('put', '${{file.lengthSync()}} bytes');
    }});
    return;
  }}
  testWidgets('part $part', (tester) async {{
    await openWatchlist(tester, told: part == 'start');
    expect(view(tester).watching, int.parse(size));
    if (part == 'start') return;
    await rest();
    if (part == 'pages') {{
      await askEngine(\\2);
      await sortAndFilter(tester);
      await openDetails(tester);
    }} else {{
      await scroll(tester, int.parse(size));
    }}
    tellMemory('after $part');
    expect(binding.takeException(), isNull);
  }}, timeout: const Timeout(Duration(minutes: 9)));
}}
'''
source = (ROOT / "apps/frontend/integration_test/speed_test.dart").read_text(encoding="utf-8")
folder = re.search(r"final support = (await \w+\(\));", source)[1]
asked = re.search(r"await askEngine\((\w*)\);", source)[1]
MAIN = MAIN.replace("\\1", folder).replace("\\2", asked)
head = source[: source.index("Future<void> main() async")]
head = head.replace("/alerts?severity=danger", "/alerts?severity=Danger")   # the word of the contract; feat does not ask this
head = head.replace("import 'package:flutter/material.dart';", "import 'package:flutter/foundation.dart';\nimport 'package:flutter/material.dart';", 1)
(ROOT / "apps/frontend/integration_test/page_times.dart").write_text(head + MAIN.lstrip(), encoding="utf-8")
print("prepared", ROOT)
