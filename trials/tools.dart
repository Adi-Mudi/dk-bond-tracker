// Connects to a debug build on the device and does what an IDE does: stops the app in the use of the part, reads where
// it stands, goes on, and reads the profiler. VS Code and Android Studio use the same service of the Dart VM.
import 'dart:async';
import 'dart:io';

import 'package:vm_service/vm_service.dart';
import 'package:vm_service/vm_service_io.dart';

Future<void> main(List<String> given) async {
  final vm = await vmServiceConnectUri(
    given[0].replaceFirst('http', 'ws').replaceFirst(RegExp(r'/?$'), '/ws'),
  );
  final isolate = (await vm.getVM()).isolates!.first.id!;
  final whole = await vm.getIsolate(isolate);
  final library = whole.libraries!.firstWhere(
    (one) => one.uri == 'package:trial/part.dart',
  );
  final functions = ((await vm.getObject(isolate, library.id!)) as Library).functions!;
  final use = functions.firstWhere((one) => one.name == 'use');
  await vm.setFlag('profiler', 'true');
  final stopped = Completer<Event>();
  vm.onDebugEvent.listen((event) {
    if (event.kind == EventKind.kPauseBreakpoint && !stopped.isCompleted) {
      stopped.complete(event);
    }
  });
  await vm.streamListen(EventStreams.kDebug);
  await vm.addBreakpointAtEntry(isolate, use.id!);
  unawaited(
    vm
        .callServiceExtension('ext.trial.use', isolateId: isolate)
        .then((_) {}, onError: (Object _) {}),
  );
  final event = await stopped.future.timeout(const Duration(seconds: 40));
  final stack = await vm.getStack(isolate);
  stdout.writeln(
    'TRIAL debugger stopped in ${event.topFrame!.function!.name}, ${stack.frames!.length} steps',
  );
  await vm.resume(isolate);
  await Future<void>.delayed(const Duration(seconds: 3));
  final samples = await vm.getCpuSamples(isolate, 0, 1 << 52);
  stdout.writeln('TRIAL profiler ${samples.sampleCount} samples');
  await vm.dispose();
}
