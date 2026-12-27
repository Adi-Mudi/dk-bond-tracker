const _names = ['GoldenPi', 'Grip Invest', 'IndiaBonds', 'Zerodha-Kite'];
const _most = 60;
const _mostOfNote = 200;

/// The known names that fit; none for an empty field or a name typed in full.
List<String> brokerSuggestions(String typed) {
  final part = typed.trim().toLowerCase();
  if (part.isEmpty || _names.any((name) => name.toLowerCase() == part)) {
    return const [];
  }
  return [
    for (final name in _names)
      if (name.toLowerCase().contains(part)) name,
  ];
}

bool brokerTooLong(String typed) => typed.trim().runes.length > _most;

bool noteTooLong(String typed) => typed.trim().runes.length > _mostOfNote;
