import 'package:flutter/services.dart';

import 'package:app/core/utils/state.dart';

Future<bool> phoneIsConnected() async {
  try {
    return await const MethodChannel('dkbt/phone')
            .invokeMethod<bool>('connected') ??
        true;
  } on Exception {
    return true;
  }
}

final connectedProvider = SharedProvider<Future<bool> Function()>(
  (ref) => phoneIsConnected,
);
