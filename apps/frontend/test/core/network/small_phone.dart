/// A phone with little space for the tests of the start. Only the file that the
/// app writes to look for space feels it; everything else is the real folder.
library;

import 'dart:io';

final class SmallPhone extends IOOverrides {
  SmallPhone(this.free, {this.fault = 28, this.noSign = false});

  /// Bytes that are free, and the number of the fault when more is written.
  int free;
  final int fault;

  /// Whether the file run/running can be made.
  bool noSign;

  /// The size of each look for space.
  final looks = <int>[];

  @override
  File createFile(String path) {
    final real = super.createFile(path);
    if (path.endsWith('/run/space')) return _Space(real, this);
    return noSign && path.endsWith('/run/running') ? _NoSign(real) : real;
  }
}

FileSystemException _refused(File file, int fault) =>
    FileSystemException('write failed', file.path, OSError('', fault));

class _Space implements File {
  _Space(this._real, this._phone);
  final File _real;
  final SmallPhone _phone;

  @override
  void createSync({bool recursive = false, bool exclusive = false}) =>
      _real.createSync(recursive: recursive);
  @override
  void writeAsBytesSync(
    List<int> bytes, {
    FileMode mode = FileMode.write,
    bool flush = false,
  }) {
    _phone.looks.add(bytes.length);
    if (bytes.length > _phone.free) throw _refused(_real, _phone.fault);
    _real.writeAsBytesSync(bytes, flush: flush);
  }

  @override
  bool existsSync() => _real.existsSync();
  @override
  void deleteSync({bool recursive = false}) => _real.deleteSync();
  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

class _NoSign implements File {
  _NoSign(this._real);
  final File _real;

  @override
  void createSync({bool recursive = false, bool exclusive = false}) =>
      throw _refused(_real, 28);
  @override
  bool existsSync() => false;
  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}
