@Tags(['feat009'])
library;

import 'package:app/l10n/app_localizations_en.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat009_fetch_test.dart'
    show FakeEngine, answer, fetchIsin, found, ok, openAddForm;

void main() {
  test('FEAT009 XC33 TC119 the locked messages keep their words', () {
    final words = AppLocalizationsEn();
    final locked = {
      words.isinInvalid: 'The ISIN is not complete. Enter all 12 characters.',
      words.isinMistyped:
          'The last number does not fit. Check the ISIN, or tap Fetch.',
      words.slipCountry(1, 'I'):
          'Indian ISINs start with IN. Change character 1 to I.',
      words.slipIssuerType:
          'Character 3 is wrong. Use E (company) or a number (government).',
      words.slipCompany: 'After INE comes a number. Change character 4.',
      words.slipSign(5): 'Character 5 must be a letter or a number.',
      words.slipLastDigit: 'Character 12 must be a number.',
      words.slipLength:
          'Too long. An ISIN has 12 characters. Delete the extra ones.',
      words.unknownCompany('841O'):
          'Company code 841O is not in our list. Check it, or tap Fetch.',
      words.unknownType('99'):
          'Bond type 99 is not in our list. Check it, or tap Fetch.',
      words.notFoundMessage:
          'No bond website knows this ISIN. Check each letter and number.',
      words.offlineMessage: 'No internet. Turn on Wi-Fi or mobile data.',
      words.noAnswerMessage: 'Bond websites down. Tap Fetch again.',
      words.noAnswerWait(45):
          'Bond websites down. Tap Fetch again in 45 seconds.',
      words.noAnswerWait(1): 'Bond websites down. Tap Fetch again in 1 second.',
      words.appErrorMessage: 'The app had a problem. Please try again.',
      words.lookupWait(45):
          'A bond website asked us to wait. Try again in 45 seconds.',
      words.unratedNote:
          'No agency has rated this bond. Treat it as high risk.',
      words.ratingUnknownNote: 'Rating not known. Tap Fetch again.',
      words.lowRatingNote: 'High risk: you may not get your money back.',
      words.unsecuredNote: 'No assets protect your money.',
      words.atMaturityNote('30 Sep 2028'):
          'All interest comes on 30 Sep 2028. No early warning.',
      words.atMaturityNoteNoDate:
          'All interest comes when the bond ends. No early warning.',
      words.faultMessage: 'The app could not start. Tap Try again.',
      words.faultHelp:
          'Do not uninstall the app. That deletes your saved data.',
    };
    for (final MapEntry(key: shown, value: agreed) in locked.entries) {
      expect(shown, agreed);
    }
  });

  testWidgets('FEAT009 AC2 TC120 Not Found says what to do next', (
    tester,
  ) async {
    final engine = FakeEngine((_) async => ok(answer(found, known: false)));
    await openAddForm(tester, engine);
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    expect(find.text('Not Found'), findsOne);
    expect(find.text(AppLocalizationsEn().notFoundMessage), findsOne);
  });
}
