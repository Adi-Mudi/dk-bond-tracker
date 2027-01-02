// Written by config/scripts/gen_app_settings.py from config/settings/app/app-settings.json: do not edit.

/// Addresses and waiting times of the app.
abstract final class AppSettings {
  static const engineHost = '127.0.0.1';
  static const startLook = Duration(milliseconds: 10);
  static const startPoll = Duration(milliseconds: 200);
  static const startLimit = Duration(seconds: 15);
  static const healthLimit = Duration(seconds: 2);
  static const waitRead = Duration(seconds: 5);
  static const waitSave = Duration(seconds: 10);
  static const waitFetch = Duration(seconds: 30);
  static const waitBackup = Duration(seconds: 300);
  static const emptySecretsOnAFault = false;
  static const askTwiceAfterAFace = false;
  static const startLogKept = Duration(days: 7);
  static const repeats = [
    Duration(seconds: 1),
    Duration(seconds: 2),
    Duration(seconds: 4),
  ];
  static const getTheApp =
      'github.com/Adi-Mudi/dk-bond-tracker/releases/latest';
}
