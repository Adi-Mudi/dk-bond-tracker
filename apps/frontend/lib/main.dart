import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:path_provider/path_provider.dart';
import 'package:serious_python/serious_python.dart';

import 'package:app/core/network/engine.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  runApp(DkBondAlertApp(startEngine: startEngine));
}

Future<String> startEngine() async {
  final clock = Stopwatch()..start();
  final engine = Engine(
    dataDir: await getApplicationSupportDirectory(),
    run: (environment) async {
      final problem = await SeriousPython.run(
        environmentVariables: environment,
      );
      if (problem != null) throw StateError(problem);
    },
  );
  final version = await engine.start(release: kReleaseMode);
  debugPrint('engine ready in ${clock.elapsedMilliseconds} ms');
  return version;
}

/// First thin slice: proves that app, engine and database work together.
/// The designed start, lock and fault pages replace it (step 3, app shell).
class DkBondAlertApp extends StatefulWidget {
  const DkBondAlertApp({required this.startEngine, super.key});

  final Future<String> Function() startEngine;

  @override
  State<DkBondAlertApp> createState() => _DkBondAlertAppState();
}

class _DkBondAlertAppState extends State<DkBondAlertApp> {
  late Future<String> _start = widget.startEngine();

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'DK Bond Alert',
      debugShowCheckedModeBanner: false,
      home: Scaffold(
        body: Center(
          child: FutureBuilder<String>(
            future: _start,
            builder: (context, state) {
              if (state.connectionState != ConnectionState.done) {
                return const CircularProgressIndicator(
                  semanticsLabel: 'Starting',
                );
              }
              if (state.hasError) {
                return Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    const Text('Could not start the app'),
                    FilledButton(
                      onPressed: () => setState(() {
                        _start = widget.startEngine();
                      }),
                      child: const Text('Try again'),
                    ),
                  ],
                );
              }
              return Text('Ready · ${state.data!.split('+').first}');
            },
          ),
        ),
      ),
    );
  }
}
