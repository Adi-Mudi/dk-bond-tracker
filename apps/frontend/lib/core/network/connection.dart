import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

Future<bool> phoneIsConnected() async {
  try {
    return await const MethodChannel('dkbt/phone')
            .invokeMethod<bool>('connected') ??
        true;
  } on Exception {
    return true;
  }
}

final connectedProvider = Provider<Future<bool> Function()>(
  (ref) => phoneIsConnected,
);
