import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

/// Opens the share window of Android; false when the phone could not.
typedef PhoneShare = Future<bool> Function(Uint8List picture, String text);

Future<bool> shareByPhone(Uint8List picture, String text) async {
  try {
    await const MethodChannel('dkbt/phone')
        .invokeMethod<void>('share', {'picture': picture, 'text': text});
    return true;
  } on PlatformException {
    return false;
  } on MissingPluginException {
    return false;
  }
}

final phoneShareProvider = Provider<PhoneShare>((ref) => shareByPhone);
