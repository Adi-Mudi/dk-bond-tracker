"""prepare_scroll.py <checkout of BASE> <A|B|control>: turns a checkout of our base into a measuring file, before the build.

A        the base as it is, with the faster start
B        the same with old-start.patch: only the product files of the faster start (#705) are taken back
control  A without a folder of its own. It is never delivered: the proof on the emulators must see it touch the saved bonds

TEST app in RELEASE mode, its own engine with saved answers in place of the websites, its own folder of invented bonds,
number 5212. The marks decide nothing. Every replacement must fit exactly once, or nothing is written."""

import os
import re
import subprocess
import sys
from pathlib import Path

BASE = "9fc6e5c11b0c950b35245f1bb4679779a9c1426c"  # two-apps-no-faults of 2027-01-02; build_scroll.sh takes its checkout from here
NUMBER = 5212  # the TEST app on the phone has it; Android refuses it over a higher one
GIVEN = "/data/local/tmp/bond-measure"  # an app may read there on every Android; on /sdcard not what the computer wrote, since Android 11
OLD_START = Path(__file__).resolve().parent / "old-start.patch"
if sys.argv[1:] == ["base"]:
    print(BASE)
    sys.exit()
ROOT, KIND = Path(sys.argv[1]).resolve(), sys.argv[2]
assert KIND in ("A", "B", "control"), KIND
BUILT_BY = subprocess.run(["git", "rev-parse", "HEAD"], cwd=OLD_START.parent, capture_output=True, text=True, check=True).stdout.strip()
ready = {}


def changed(text, name, *pairs):
    for old, new in pairs:
        found = len(re.findall(old, text, re.DOTALL))
        assert found == 1, f"{name}: {old[:60]!r} found {found} times"
        text = re.sub(old, lambda m, new=new: new, text, flags=re.DOTALL)
    return text


def change(name, *pairs):
    ready[name] = changed((ROOT / name).read_text(encoding="utf-8"), name, *pairs)


if KIND == "B":
    # below another repository git would skip every file of the patch and say nothing
    alone = os.environ | {"GIT_CEILING_DIRECTORIES": str(ROOT.parent)}
    subprocess.run(["git", "apply", str(OLD_START)], cwd=ROOT, env=alone, check=True)
    assert "wait_for_identity" not in (ROOT / "apps/backend/src/app.py").read_text(encoding="utf-8"), "old-start.patch changed nothing"
version = re.search(r"^version: ([\d.]+)\+\d+$", (ROOT / "apps/frontend/pubspec.yaml").read_text(encoding="utf-8"), re.MULTILINE)
assert version, "pubspec.yaml: no version"
change("apps/frontend/pubspec.yaml", (re.escape(version[0]) + r"\n", f"version: {version[1]}+{NUMBER}\n"))
change(
    "config/scripts/build_android.sh",
    (r"\^\(debug\|profile\)\$ \]\]", "^(debug|profile|release)$ ]]"),
    (r'"--\$KIND" --no-pub --target-platform "\$PROCESSOR"', '"--$KIND" --target-platform "$PROCESSOR"'),  # a release leaves the test package out of the plugins
    (r"TESTS=speed_test;", "TESTS=scroll_look;"),
)
change(
    "apps/backend/tests/journey_engine.py",
    (
        r"\nimport copy\n",
        f"""
import time

BUILT_BY = "{BUILT_BY}"  # the commit with the measuring tool; check_file.py reads it out of the finished file
"""
        """MARKS = {"python": time.time_ns() // 10**6}
import ssl  # the library itself, which both versions load

MARKS["ssl"] = time.time_ns() // 10**6
import copy
""",
    ),
    (
        r"\ndef start\(\):\n",
        '''
def mark(name):
    MARKS[name] = time.time_ns() // 10**6


def name_threads():
    """Android shows each thread with its name; those of Python get one here, so that the looks can tell them apart."""
    import threading

    def called(name):
        try:
            Path(f"/proc/self/task/{threading.get_native_id()}/comm").write_text(f"py-{name}"[:15], encoding="ascii")
        except (OSError, ValueError):
            pass  # only the name is missing

    begin = threading.Thread._bootstrap_inner

    def named(thread):
        called(thread.name.replace("ThreadPoolExecutor", "pool"))
        begin(thread)

    threading.Thread._bootstrap_inner = named
    called("main")


def watch_server():
    from backend.src.shared import web_server

    make = web_server.create_server

    def create(*given):
        mark("server")
        made = make(*given)
        mark("open")
        (Path(os.environ["DKBT_DATA_DIR"]) / "marks.json").write_text(json.dumps(MARKS), encoding="utf-8")
        return made

    web_server.create_server = create


def watch(app):
    """Only looks at the clock. The modules are loaded at the same moment as without it."""
    real = app.build

    def build(*given, **named):
        mark("build")
        made = real(*given, **named)
        mark("built")
        from backend.src.shared.http import identity

        watch_server()
        read = identity.read_identity

        def reading(folder):
            mark("lock")
            lock = read(folder)
            mark("locked")
            return lock

        identity.read_identity = reading
        return made

    app.build = build


def start():
    name_threads()
''',
    ),
    (r"\n    if \(code := app\.main\(", '\n    watch(app)\n    mark("main")\n    if (code := app.main('),
)

source = (ROOT / "apps/frontend/integration_test/speed_test.dart").read_text(encoding="utf-8")
head = source[: source.index("Future<void> main(List<String> words) async")]
# A: the certificate is made beside the start of Python. B: before it
NEW_LOCK = {
    "A": """  newLock: (folder) async {
    final made = await newIdentity(folder);
    mark('made');
    return made;
  },
  trust: (made) {
    line.trust(made);
    mark('trusted');
  },
""",
    "B": """  newLock: (folder) async {
    final made = await newIdentity(folder);
    mark('made');
    line.trust(made);
    mark('trusted');
  },
""",
}
CLIENT = NEW_LOCK["B" if KIND == "B" else "A"] + """  client: Health(line),
);
"""
head = changed(
    head,
    "speed_test.dart",
    (
        r"import 'dart:io';",
        ("" if "dart:convert" in head else "import 'dart:convert';\n") + "import 'dart:io';\nimport 'dart:ui' show FramePhase;",
    ),
    (
        r"import 'package:flutter/material\.dart';",
        "import 'package:flutter/foundation.dart';\nimport 'package:flutter/material.dart';\nimport 'package:http/http.dart' as raw;\nimport 'package:app/core/storage/phone_lock.dart';",
    ),
    (
        r"final engine = Engine\(.*?\);\n",
        """final marks = <String, int>{};
var asks = 0;
int now() => DateTime.now().millisecondsSinceEpoch;
void mark(String name) => marks[name] = now();

/// Asks for the health of the engine as the app does, and looks at the clock.
class Health extends raw.BaseClient {
  Health(this.way);
  final raw.Client way;

  @override
  Future<raw.StreamedResponse> send(raw.BaseRequest request) async {
    final at = now();
    asks++;
    final answer = await way.send(request);
    if (answer.statusCode == 200 && !marks.containsKey('asked')) {
      marks['asked'] = at;
      mark('answered');
    }
    return answer;
  }
}

/// Notes when the app asks for the list of the bonds the first time.
class Asked extends raw.BaseClient {
  Asked(this.way);
  final raw.Client way;

  @override
  Future<raw.StreamedResponse> send(raw.BaseRequest request) async {
    if (!request.url.path.endsWith('/bonds') || marks.containsKey('listAsked')) {
      return way.send(request);
    }
    mark('listAsked');
    final answer = await way.send(request);
    mark('listAnswered');
    return answer;
  }
}

final engine = Engine(
  dataDir: data,
  run: (environment) {
    mark('run');
    return runPython(environment);
  },
"""
        + CLIENT,
    ),
    (
        r"startEngine: \(\) => started = engine\.start\(release: false\),",
        """startEngine: () {
          mark('wanted');
          return started = engine.start(release: kReleaseMode).then((version) {
            mark('ready');
            return version;
          });
        },""",
    ),
    (r"client: line,(\s+)door: ", "client: Asked(line),\n              door: "),
    (r"unlock: \(_, \{required tapped\}\) async => true,", "unlock: unlock,"),  # the TEST app opens without it, by its id
)
MAIN = (
    r"""/// Lowest, middle, p90, p99 and highest, in milliseconds.
Map<String, Object> spread(Iterable<int> micros) {
  final all = [...micros]..sort();
  double at(double part) =>
      (all[(all.length * part).floor().clamp(0, all.length - 1)] / 10)
          .round() /
      100;
  return {
    'middle': at(.5),
    'p90': at(.9),
    'p99': at(.99),
    'worst': at(1),
  };
}

/// One throw after the other until the end that [way] leads to.
Future<void> throwTo(
  WidgetTester tester,
  Finder where,
  ScrollPosition place,
  double way,
) async {
  while (way < 0 ? place.extentAfter > 0 : place.extentBefore > 0) {
    await tester.fling(where, Offset(0, way), 6000);
    await until('the end of a throw', () => !place.isScrollingNotifier.value);
  }
}

/// To the end of the list and back to the top: every frame of it, with the time
/// for building and for the raster apart.
Future<void> oneScroll(WidgetTester tester, Finder where, String name) async {
  final place = tester.state<ScrollableState>(where).position;
  final frames = <FrameTiming>[];
  SchedulerBinding.instance.addTimingsCallback(frames.addAll);
  final began = now();
  await throwTo(tester, where, place, -500);
  final turned = now();
  await throwTo(tester, where, place, 500);
  final ended = now();
  // The engine of Flutter reports the frames at most a second later.
  await Future<void>.delayed(const Duration(seconds: 2));
  SchedulerBinding.instance.removeTimingsCallback(frames.addAll);
  final rate = tester.view.display.refreshRate;
  final budget = 1000000 / rate;
  final builds = [for (final f in frames) f.buildDuration.inMicroseconds];
  final rasters = [for (final f in frames) f.rasterDuration.inMicroseconds];
  double share(bool Function(int at) late) {
    final count = [for (var i = 0; i < frames.length; i++) i].where(late);
    return (count.length * 1000 / frames.length).round() / 10;
  }

  int most(int Function(FrameTiming) of) =>
      frames.map(of).reduce((a, b) => a > b ? a : b);
  int from(FrameTiming one, FramePhase phase) =>
      one.timestampInMicroseconds(phase);
  tell(
    'scroll $name',
    jsonEncode({
      'start': began,
      'turn': turned,
      'end': ended,
      'rate': rate.round(),
      'frames': frames.length,
      'late': share((i) => builds[i] > budget || rasters[i] > budget),
      'lateBuild': share((i) => builds[i] > budget),
      'lateRaster': share((i) => rasters[i] > budget),
    }),
  );
  tell('build $name', jsonEncode(spread(builds)));
  tell('raster $name', jsonEncode(spread(rasters)));
  tell(
    'vsync $name',
    jsonEncode(spread([for (final f in frames) f.vsyncOverhead.inMicroseconds])),
  );
  // From one picture to the next on the screen, and how long a finished build
  // waits for the raster: these tell a full queue from real work.
  tell(
    'step $name',
    jsonEncode(
      spread([
        for (var i = 1; i < frames.length; i++)
          from(frames[i], FramePhase.rasterFinish) -
              from(frames[i - 1], FramePhase.rasterFinish),
      ]),
    ),
  );
  tell(
    'queue $name',
    jsonEncode(
      spread([
        for (final f in frames)
          from(f, FramePhase.rasterStart) - from(f, FramePhase.buildFinish),
      ]),
    ),
  );
  tell(
    'cache $name',
    jsonEncode({
      'layers': most((f) => f.layerCacheCount),
      'layerBytes': most((f) => f.layerCacheBytes),
      'pictures': most((f) => f.pictureCacheCount),
      'pictureBytes': most((f) => f.pictureCacheBytes),
    }),
  );
  // Every frame as build/raster in tenths of a millisecond; a line of the log
  // holds less than 1024 letters.
  final each = [
    for (var i = 0; i < frames.length; i++)
      '${builds[i] ~/ 100}/${rasters[i] ~/ 100}',
  ];
  for (var at = 0; at < each.length; at += 70) {
    tell('each $name', each.skip(at).take(70).join(' '));
  }
}

/// The whole list first: a page that is still to be loaded would be measured too.
Future<void> loadAll(WidgetTester tester, int size) async {
  final place = tester.state<ScrollableState>(list).position;
  final more = find.widgetWithText(OutlinedButton, 'Load More');
  while (view(tester).next != null) {
    await throwTo(tester, list, place, -500);
    final before = view(tester).rows!.length;
    await timeOf(tester, more, () => view(tester).rows!.length > before);
    await rest();
  }
  await throwTo(tester, list, place, 500);
  expect(view(tester).rows, hasLength(size), reason: 'the whole list');
}

/// A word of its own in the compiled file: check_file.py looks for it.
const ownFolder = '/$folder';

Future<void> main(List<String> words) async {
  mark('dart');
  startWords = words;
  IntegrationTestWidgetsFlutterBinding.ensureInitialized().framePolicy =
      LiveTestWidgetsFlutterBindingFramePolicy.fullyLive;
  WidgetController.hitTestWarningShouldBeFatal = true;
  // Never the normal folder of the app: its bonds belong to another version.
  if (folder != 'journeys') throw StateError('no folder of its own');
  final support = await appFolder();
  data = Directory('${support.path}$ownFolder');
  final given = Directory('"""
    + GIVEN
    + r"""');
  // put <size> | away <size> | start <size> | scroll <size> [how often]
  final [part, size, ...times] = File('${given.path}/part')
      .readAsStringSync()
      .trim()
      .split(' ');
  tell('mode', kReleaseMode ? 'release' : 'NOT release');
  if (!const {'put', 'away', 'start', 'scroll'}.contains(part)) {
    throw StateError('no such part: $part');
  }
  if (part == 'put' || part == 'away') {
    testWidgets('the invented bonds', (tester) async {
      if (data.existsSync()) data.deleteSync(recursive: true);
      if (part == 'away') return;
      data.createSync(recursive: true);
      final file = File('${given.path}/bonds-$size.db')
          .copySync('${data.path}/bonds.db');
      tell('put', file.lengthSync());
    });
    return;
  }
  if (part == 'scroll') {
    testWidgets('scrolling with $size bonds', (tester) async {
      await openWatchlist(tester);
      expect(view(tester).watching, int.parse(size));
      await loadAll(tester, int.parse(size));
      final often = times.isEmpty ? 3 : int.parse(times.single);
      for (var turn = 1; turn <= often; turn++) {
        await Future<void>.delayed(const Duration(seconds: 5));
        await oneScroll(tester, list, '$turn');
      }
    }, timeout: const Timeout(Duration(minutes: 9)));
    return;
  }
  final engineMarks = File('${data.path}/marks.json');
  if (engineMarks.existsSync()) engineMarks.deleteSync();
  testWidgets('the start until the first bond', (tester) async {
    await openWatchlist(tester, told: true);
    expect(view(tester).watching, int.parse(size));
    tell('marks', jsonEncode({...marks, 'asks': asks}));
    tell('engineMarks', engineMarks.readAsStringSync());
  });
}
"""
)
if KIND == "control":
    MAIN = changed(MAIN, "control", (r"\$\{support\.path\}\$ownFolder", "${support.path}"), (r"const ownFolder = [^\n]+\n", ""))
ready["apps/frontend/integration_test/scroll_look.dart"] = head + MAIN
for name, text in ready.items():
    (ROOT / name).write_text(text, encoding="utf-8")
print("prepared", ROOT, "as", KIND, "- build number", NUMBER)
