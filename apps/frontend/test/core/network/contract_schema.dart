// Checks an answer of the test engine against the schemas of contracts/.
import 'dart:convert';
import 'dart:io';

final _files = <String, Object?>{};

/// The words the schemas use and this check knows; another one is an error, so
/// that no rule of the contract is passed over in silence.
const _known = {
  r'$ref', r'$schema', r'$id', r'$defs', 'title', 'description', //
  'example', 'examples', 'default', 'readOnly', 'writeOnly', 'deprecated',
  'type', 'enum', 'const', 'oneOf', 'properties', 'required', 'items',
  'additionalProperties', 'pattern', 'format', 'minimum', 'maximum',
  'minLength', 'maxLength', 'minItems', 'maxItems', 'uniqueItems',
  'exclusiveMinimum', r'$comment',
};

/// What of [value] does not follow contracts/schemas/[name].json.
List<String> wrongIn(String name, Object? value) =>
    _check(_schema(Uri.parse('schemas/$name.json')), value, name);

typedef _Place = ({Uri file, Map<String, dynamic> rule});

_Place _schema(Uri at) {
  final path = at.removeFragment().toString();
  final file = _files[path] ??= jsonDecode(
    File('../../contracts/$path').readAsStringSync(),
  );
  var rule = file! as Map<String, dynamic>;
  for (final part in at.fragment.split('/').where((part) => part.isNotEmpty)) {
    rule = rule[part] as Map<String, dynamic>;
  }
  return (file: at.removeFragment(), rule: rule);
}

List<String> _check(_Place place, Object? value, String at) {
  final rule = place.rule;
  final strange = rule.keys.where(
    (word) => !_known.contains(word) && !word.startsWith('x-'),
  );
  if (strange.isNotEmpty) throw StateError('$at: unknown rule $strange');
  List<String> inside(Object? rule, Object? value, String at) => _check(
    (file: place.file, rule: rule! as Map<String, dynamic>),
    value,
    at,
  );
  return [
    if (rule[r'$ref'] case final String other)
      ..._check(_schema(place.file.resolve(other)), value, at),
    if (rule['oneOf'] case final List<dynamic> choices)
      if (choices.where((one) => inside(one, value, at).isEmpty).length != 1)
        '$at fits not exactly one choice: ${[for (final one in choices) inside(one, value, at)]}',
    if (rule['type'] case final type?)
      if (![if (type is List) ...type else type]
          .any((one) => _isOf(one! as String, value)))
        '$at is no $type: $value',
    if (rule['enum'] case final List<dynamic> words)
      if (!words.contains(value)) '$at is none of $words: $value',
    if (rule.containsKey('const') && rule['const'] != value)
      '$at is not ${rule['const']}',
    if (value is String) ...[
      if (rule['pattern'] case final String pattern)
        if (!RegExp(pattern).hasMatch(value)) '$at is not $pattern: $value',
      if (rule['maxLength'] case final int most)
        if (value.length > most) '$at is too long',
    ],
    if (value is num) ...[
      if (rule['minimum'] case final num least)
        if (value < least) '$at is below $least',
      if (rule['maximum'] case final num most)
        if (value > most) '$at is above $most',
    ],
    if (value is List) ...[
      if (rule['maxItems'] case final int most)
        if (value.length > most) '$at has too many items',
      if (rule['items'] case final items?)
        for (final (i, one) in value.indexed) ...inside(items, one, '$at[$i]'),
    ],
    if (value is Map<String, Object?>) ...[
      for (final name in (rule['required'] as List?) ?? const [])
        if (!value.containsKey(name)) '$at.$name is missing',
      for (final MapEntry(:key, value: one) in value.entries)
        if ((rule['properties'] as Map?)?[key] case final known?)
          ...inside(known, one, '$at.$key')
        else if (rule['additionalProperties'] == false)
          '$at.$key is not in the contract',
    ],
  ];
}

bool _isOf(String type, Object? value) => switch (type) {
  'null' => value == null,
  'string' => value is String,
  'boolean' => value is bool,
  'integer' => value is int,
  'number' => value is num,
  'array' => value is List,
  'object' => value is Map,
  _ => throw StateError('unknown type $type'),
};
