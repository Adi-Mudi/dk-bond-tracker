import 'package:app/core/constants/app_settings.dart';
import 'package:flutter/services.dart';
import 'package:local_auth/local_auth.dart';

export 'package:local_auth/local_auth.dart'
    show LocalAuthException, LocalAuthExceptionCode, LocalAuthentication;

/// Asks for the fingerprint, face or screen lock of the phone (SEC-02).
/// A phone without a screen lock never opens the app: a tap leads to Android's page to set one.
/// [window] is Android's own unlock window; only a test gives another one.
Future<bool> unlock(
  String reason, {
  required bool tapped,
  LocalAuthentication? window,
}) async {
  try {
    return await (window ?? LocalAuthentication()).authenticate(
      localizedReason: reason,
      sensitiveTransaction: AppSettings.askTwiceAfterAFace,
    );
  } on LocalAuthException catch (e) {
    if (tapped && e.code == LocalAuthExceptionCode.noCredentialsSet) {
      await const MethodChannel('dkbt/phone').invokeMethod('setScreenLock');
    }
    return false;
  }
}
