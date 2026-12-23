import 'package:app/features/watchlist/domain/usecases/isin.dart';

typedef LookAlike = ({String isin, int place, String typed, String meant});

const _groups = ['1IL', '0O', '5S', '8B', '2Z', '6G'];

List<LookAlike> lookAlikes(String typed) => [
  for (final group in _groups)
    for (var at = 2; at < typed.length; at++)
      if (group.contains(typed[at]))
        for (final meant in group.split(''))
          if (meant != typed[at] &&
              isValidIsin(typed.replaceRange(at, at + 1, meant)))
            (
              isin: typed.replaceRange(at, at + 1, meant),
              place: at + 1,
              typed: typed[at],
              meant: meant,
            ),
];
