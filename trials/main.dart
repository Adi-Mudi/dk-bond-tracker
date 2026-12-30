import 'dart:convert';
import 'dart:developer';
import 'dart:io';

import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter/scheduler.dart';

import 'part.dart' as trial;

/// One line for each number; the times are milliseconds since 1970 or durations.
void tell(String name, Object value) => debugPrint('TRIAL $name $value');

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  runApp(trial.app(const Home()));
}

class Home extends StatefulWidget {
  const Home({super.key});

  @override
  State<Home> createState() => _HomeState();
}

class _HomeState extends State<Home> {
  final _scroll = ScrollController();

  @override
  void initState() {
    super.initState();
    if (!kReleaseMode) {
      registerExtension('ext.trial.use', (_, _) async {
        await trial.use(context);
        return ServiceExtensionResponse.result(jsonEncode({'done': true}));
      });
    }
    _measure();
  }

  Future<void> _measure() async {
    await WidgetsBinding.instance.waitUntilFirstFrameRasterized;
    tell('first', DateTime.now().millisecondsSinceEpoch);
    if (!mounted) return;
    final clock = Stopwatch()..start();
    try {
      tell('said', await trial.use(context));
    } on Object catch (error) {
      tell('fault', '$error'.replaceAll('\n', ' '));
    }
    tell('use', clock.elapsedMicroseconds / 1000);
    await WidgetsBinding.instance.endOfFrame;
    final times = <double>[];
    void take(List<FrameTiming> found) {
      times.addAll([
        for (final one in found)
          (one.buildDuration + one.rasterDuration).inMicroseconds / 1000,
      ]);
    }

    SchedulerBinding.instance.addTimingsCallback(take);
    for (var turn = 0; turn < 2; turn++) {
      await _scroll.animateTo(
        turn.isEven ? 12000 : 0,
        duration: const Duration(seconds: 3),
        curve: Curves.linear,
      );
    }
    await Future<void>.delayed(const Duration(milliseconds: 1500));
    SchedulerBinding.instance.removeTimingsCallback(take);
    times.sort();
    double at(double part) =>
        times.isEmpty ? -1 : times[((times.length - 1) * part).round()];
    tell('frames', times.length);
    tell('frame_middle', at(.5));
    tell('frame_90', at(.9));
    tell('frame_99', at(.99));
    tell('memory_mb', ProcessInfo.currentRss ~/ 1048576);
    tell('done', 1);
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('Trial')),
    body: ListView.builder(
      controller: _scroll,
      itemCount: 1000,
      itemExtent: 72,
      itemBuilder: (_, i) => ListTile(
        leading: const Icon(Icons.circle_outlined),
        title: trial.row(i),
        subtitle: Text('line $i'),
      ),
    ),
  );
}
