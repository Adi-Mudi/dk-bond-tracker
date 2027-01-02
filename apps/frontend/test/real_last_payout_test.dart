// traces: FEAT-088, FEAT-098
// The card of a bond that was sold early, with the real engine: it shows the
// day of the sale and never the planned payout of that month.
import 'dart:async';
import 'dart:io';

import 'package:app/core/network/api_client.dart';
import 'package:app/core/network/engine.dart';
import 'package:app/core/network/generated/engine_api.dart' show EngineApi;
import 'package:app/core/network/web_client.dart' as http;
import 'package:app/features/portfolio/data/repositories/portfolio_store.dart';
import 'package:app/features/portfolio/domain/entities/held_bond.dart';
import 'package:app/features/portfolio/domain/entities/payment.dart';
import 'package:app/features/portfolio/domain/repositories/portfolio_repository.dart';
import 'package:app/features/portfolio/presentation/widgets/holding_card.dart';
import 'package:app/features/portfolio/presentation/widgets/look.dart';
import 'package:app/features/watchlist/data/repositories/move_store.dart';
import 'package:app/features/watchlist/data/repositories/watchlist_store.dart';
import 'package:app/features/watchlist/domain/entities/bond_move.dart';
import 'package:app/features/watchlist/domain/repositories/move_repository.dart';
import 'package:app/l10n/app_localizations.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'core/network/identity_help.dart';

void main() {
  late Directory folder;
  late Process process;
  late EngineApi api;

  Future<void> startEngine() async {
    HttpOverrides.global = null;
    final socket = await ServerSocket.bind(InternetAddress.loopbackIPv4, 0);
    final port = socket.port;
    await socket.close();
    folder = Directory.systemTemp.createTempSync('feat033-last-payout-');
    final line = http.EngineLine();
    final engine = Engine(
      dataDir: folder,
      port: port,
      client: line,
      newLock: (_) async => line.trust((await giveIdentity(folder)).codeUnits),
      run: (environment) async {
        process = await Process.start('../../.venv/bin/python', [
          '-B',
          '../../tests/helpers/engine_with_example_bonds.py',
        ], environment: environment);
        unawaited(process.stdout.drain<void>());
        unawaited(process.stderr.drain<void>());
      },
    );
    await engine.start(release: false);
    api = EngineApi(
      ApiClient(nonce: () => engine.nonce, port: port, client: line),
    );
  }

  Future<void> stopEngine() async {
    process.kill();
    await process.exitCode;
    folder.deleteSync(recursive: true);
  }

  /// Example Finance pays on the 15th: bought on 20 October, sold on
  /// 5 November, before its first payout.
  Future<HeldBond> soldEarly() async {
    final finance = (await WatchlistStore(api).bonds()).rows
        .firstWhere((one) => one.company == 'Example Finance Limited')
        .id;
    final store = PortfolioStore(api);
    final bought = BondMove(
      quantity: 10,
      investedMinor: 1000000,
      boughtOn: DateTime.utc(2026, 10, 20),
      brokerRef: 'Grip',
      goalId: null,
      payouts: const [],
    );
    expect(
      await MoveStore(api).move(finance, bought, key: store.newKey()),
      isA<Moved>(),
    );
    final november = DateTime.utc(2026, 11);
    final planned = (await store.payment(finance, november)).planned;
    expect(planned?.day, DateTime.utc(2026, 11, 15));
    final sale = ExitEntry(
      EarlyExit(
        on: DateTime.utc(2026, 11, 5),
        proceedsMinor: 990000,
        reason: ExitReason.marketSale,
        remark: 'sold',
      ),
    );
    expect(
      await store.save(finance, november, sale, key: store.newKey()),
      isA<PaymentSaved>(),
    );
    return (await store.holdings()).firstWhere((one) => one.id == finance);
  }

  testWidgets('FEAT088 TC97 a bond sold early shows the day of its sale', (
    tester,
  ) async {
    await tester.runAsync(startEngine);
    addTearDown(() => tester.runAsync(stopEngine));
    final bond = (await tester.runAsync(soldEarly))!;
    await tester.pumpWidget(
      MaterialApp(
        localizationsDelegates: AppLocalizations.localizationsDelegates,
        supportedLocales: AppLocalizations.supportedLocales,
        home: Material(
          child: HoldingCard(
            bond,
            money: const Money(isHidden: false),
            onOpen: () {},
          ),
        ),
      ),
    );
    expect(find.text('LAST PAYOUT'), findsOneWidget);
    expect(find.text('5 Nov 2026'), findsOneWidget);
    expect(find.text('15 Nov 2026'), findsNothing);
  });
}
