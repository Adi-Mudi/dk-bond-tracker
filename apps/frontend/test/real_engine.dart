// The real engine with the ten example bonds of the locked page, for a test
// that opens pages. Its clock stands on 30 Dec 2026 until the test sets a day.
import 'dart:async';
import 'dart:io';

import 'package:app/core/network/api_client.dart';
import 'package:app/core/network/engine.dart';
import 'package:app/core/network/generated/engine_api.dart' show EngineApi;
import 'package:app/core/network/web_client.dart' as http;
import 'package:app/features/portfolio/data/repositories/portfolio_store.dart';
import 'package:app/features/watchlist/data/repositories/move_store.dart';
import 'package:app/features/watchlist/data/repositories/watchlist_store.dart';
import 'package:app/features/watchlist/domain/entities/bond_move.dart';
import 'package:app/features/watchlist/domain/repositories/move_repository.dart';
import 'package:flutter_test/flutter_test.dart';

import 'core/network/identity_help.dart';

class RealEngine {
  late Directory _folder;
  late Process _process;
  late EngineApi api;

  Future<void> start() async {
    HttpOverrides.global = null;
    final socket = await ServerSocket.bind(InternetAddress.loopbackIPv4, 0);
    final port = socket.port;
    await socket.close();
    _folder = Directory.systemTemp.createTempSync('feat033-pages-');
    final line = http.EngineLine();
    final engine = Engine(
      dataDir: _folder,
      port: port,
      client: line,
      newLock: (_) async => line.trust((await giveIdentity(_folder)).codeUnits),
      run: (environment) async {
        _process = await Process.start('../../.venv/bin/python', [
          '-B',
          '../../tests/helpers/engine_with_example_bonds.py',
        ], environment: environment);
        unawaited(_process.stdout.drain<void>());
        unawaited(_process.stderr.drain<void>());
      },
    );
    await engine.start(release: false);
    api = EngineApi(
      ApiClient(nonce: () => engine.nonce, port: port, client: line),
    );
  }

  Future<void> stop() async {
    _process.kill();
    await _process.exitCode;
    _folder.deleteSync(recursive: true);
  }

  void setDay(DateTime day) =>
      File('${_folder.path}/today')
          .writeAsStringSync(day.toIso8601String().substring(0, 10));

  /// Example Finance pays on the 15th of each month; it is bought on
  /// 20 October 2026, so that its first payout is that of November.
  Future<String> buyFinance({required int quantity}) async {
    final finance = (await WatchlistStore(api).bonds()).rows
        .firstWhere((one) => one.company == 'Example Finance Limited')
        .id;
    final bought = BondMove(
      quantity: quantity,
      investedMinor: quantity * 100000,
      boughtOn: DateTime.utc(2026, 10, 20),
      brokerRef: 'Grip',
      goalId: null,
      payouts: const [],
    );
    final key = PortfolioStore(api).newKey();
    expect(await MoveStore(api).move(finance, bought, key: key), isA<Moved>());
    return finance;
  }
}
