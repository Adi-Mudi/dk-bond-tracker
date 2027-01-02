import 'package:app/core/constants/app_settings.dart';
import 'package:flutter/services.dart';
import 'package:local_auth/local_auth.dart';

export 'package:local_auth/local_auth.dart'
    show LocalAuthException, LocalAuthExceptionCode, LocalAuthentication;

/// The id of the TEST app, which opens without the lock: the Developer's fixed rule of 2027-01-02.
const testAppId = 'com.dkbondtracker.app.test';

/// Android itself gives the app its id as the one start word. Every other word, and none, is locked (SEC-02):
/// no switch and no kind of build has a say here.
bool opensWithoutLock(List<String> startWords) =>
    startWords.length == 1 && startWords.single == testAppId;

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
