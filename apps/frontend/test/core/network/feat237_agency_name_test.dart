import 'package:app/core/network/generated/engine_api.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  for (final (name, more, value) in [
    ('a name', {'agencyName': 'brickwork'}, 'brickwork'),
    ('null', {'agencyName': null}, null),
  ]) {
    test('FEAT237 AC-6 TC93 the client reads agencyName: $name', () {
      final json = <String, dynamic>{
        'agency': 'other',
        'rating': 'BBB',
        'ratedOn': '2026-10-09',
        'source': null,
        'saidOn': null,
        ...more,
      };
      final item = IsinLookupAgencyRatingsItem.fromJson(json);
      expect(item.agencyName, value);
      expect(item.toJson(), json);
    });
  }
}
