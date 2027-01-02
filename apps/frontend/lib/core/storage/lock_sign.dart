import 'dart:io';

/// An empty file that stands while the app lock is off or paused (FEAT-157).
///
/// Without it the start asks the owner at once, and with it the start waits for
/// the engine. It never opens the app: only the answer of the engine does.
class LockSign {
  const LockSign(this._folder);

  final Future<Directory> Function() _folder;

  Future<File> get _file async =>
      File('${(await _folder()).path}/lock-is-open');

  /// A folder that cannot be read holds no sign.
  Future<bool> stands() async {
    try {
      return (await _file).existsSync();
    } on Exception {
      return false;
    }
  }

  /// A sign that cannot be written costs one question at the next start.
  Future<void> keep({required bool stands}) async {
    try {
      final file = await _file;
      if (file.existsSync() == stands) return;
      stands ? file.writeAsBytesSync(const []) : file.deleteSync();
    } on Exception {
      return;
    }
  }
}
