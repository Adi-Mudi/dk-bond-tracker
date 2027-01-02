import 'dart:async';
import 'dart:convert';
import 'dart:math';

import 'package:flutter/foundation.dart';

import 'package:app/core/constants/app_settings.dart';
import 'package:app/core/network/generated/engine_api.dart';
import 'package:app/core/network/web_client.dart' as http;
import 'package:app/core/utils/state.dart';

/// How long the app waits for the engine (config/settings/app/app-settings.json).
enum Wait {
  read(AppSettings.waitRead),
  save(AppSettings.waitSave),

  /// The engine asks an outside source.
  fetch(AppSettings.waitFetch),

  /// Backup and restore (ADR-BE-0010).
  backup(AppSettings.waitBackup);

  const Wait(this.limit);
  final Duration limit;
}

/// A value of a partial change: `Sent(null)` empties the field, leaving it out keeps the field.
@immutable
class Sent<T> {
  const Sent(this.value);
  final T? value;
}

/// What the engine sent, with the version of the item for a later change (`ifMatch`).
@immutable
class Answer<T> {
  const Answer(this.value, {this.etag});
  final T value;
  final String? etag;
}

/// Every failure of a call. [problem] is null when no proper answer came at all.
@immutable
class ApiFailure implements Exception {
  const ApiFailure({this.problem, this.timedOut = false, this.retryAfter});

  final Problem? problem;
  final bool timedOut;
  final Duration? retryAfter;

  ErrorCode get code => problem?.code ?? ErrorCode.unrecognized;

  /// No private text: only the code and the number for the log.
  @override
  String toString() =>
      'ApiFailure(${problem?.code.wire ?? (timedOut ? 'timeout' : 'no answer')}, '
      '${problem?.correlationId ?? '-'})';
}

/// The one way from the app to the engine: address, key, time limits, repeats and errors.
class ApiClient {
  ApiClient({
    required this.door,
    http.Client? client,
    this.pause = Future<void>.delayed,
    this.onFailure,
    this.ready,
    Random? random,
  }) : _client = client ?? http.Client(),
       _random = random ?? Random.secure();

  /// The port and the one-time key of this start of the engine, asked anew for every try: an engine that started
  /// again has others. Null when no engine has told them.
  final http.EngineDoor? Function() door;
  final Future<void> Function()? ready;
  final Future<void> Function(Duration) pause;

  /// Told about every call that failed for good: operation, status (null without an answer) and time.
  final void Function(String operation, int? status, ApiFailure, Duration)?
  onFailure;
  final http.Client _client;
  final Random _random;

  /// Waits before the repeats of a call that did not reach the engine. An answer, also a 500, is never
  /// asked again by the app itself (contract, retry guidance), and neither is a call that asks a
  /// website: there the engine alone repeats. All tries together stay inside the time of the call.
  static const repeats = AppSettings.repeats;

  Future<T> send<T>(
    String method,
    String path,
    Wait wait, {
    required String operation,
    required T Function(Object? json, String? etag) read,
    Map<String, Object?> query = const {},
    Map<String, dynamic>? body,
    String? ifMatch,
    String? idempotencyKey,
  }) async {
    final given = {
      for (final MapEntry(:key, :value) in query.entries)
        if (value != null) key: '$value',
    };
    final clock = Stopwatch()..start();
    Never fail(ApiFailure failure, [int? status]) {
      onFailure?.call(operation, status, failure, clock.elapsed);
      throw failure;
    }

    try {
      await ready?.call();
    } on Exception {
      fail(const ApiFailure());
    }
    clock.reset();
    // One key for all repeats: the engine then does the work only once.
    final key = idempotencyKey ?? newKey();
    var keyReadAgain = false;
    var left = wait.limit;
    final most = wait == Wait.fetch ? 0 : repeats.length;
    for (var turn = 0; ; turn++) {
      final at = door();
      if (at == null) fail(const ApiFailure());
      final address = http
          .engineAddress(at.port, path)
          .replace(queryParameters: given.isEmpty ? null : given);
      // Only a question that reads may use a kept line: if that is dead, it is asked again. A Fetch is not repeated.
      final request = http.Request(method, address)
        ..persistentConnection = wait == Wait.read
        ..headers.addAll({
          'X-DKBT-Nonce': at.nonce,
          'Accept': 'application/json, application/problem+json',
          if (method == 'POST' || method == 'PATCH') 'Idempotency-Key': key,
          'If-Match': ?ifMatch,
        });
      if (body != null) {
        request
          ..headers['Content-Type'] = 'application/json'
          ..body = jsonEncode(body);
      }
      http.Response? response;
      final round = Stopwatch()..start();
      try {
        response = await _client
            .send(request)
            .then(http.Response.fromStream)
            .timeout(left);
      } on TimeoutException {
        // The owner decides: the page shows Retry.
        fail(const ApiFailure(timedOut: true));
      } on http.ClientException {
        response = null;
      } on FormatException {
        // A packed answer that is damaged: no part of it is used.
        response = null;
      }
      if (response != null && response.statusCode < 300) {
        final T answer;
        try {
          answer = _read(response, read);
        } on ApiFailure catch (failure) {
          fail(failure, response.statusCode);
        }
        return answer;
      }
      if (response?.statusCode == 401 && !keyReadAgain) {
        keyReadAgain = true;
        continue;
      }
      final failure = response == null
          ? const ApiFailure()
          : _failure(response);
      if (response != null || turn >= most) {
        fail(failure, response?.statusCode);
      }
      final rest = repeats[turn] + Duration(milliseconds: _random.nextInt(250));
      left -= round.elapsed + rest;
      if (left <= Duration.zero) fail(failure);
      await pause(rest);
    }
  }

  T _read<T>(
    http.Response response,
    T Function(Object? json, String? etag) read,
  ) {
    try {
      final bytes = response.bodyBytes;
      final json = bytes.isEmpty ? null : jsonDecode(utf8.decode(bytes));
      return read(json, response.headers['etag']);
      // An answer that does not follow the contract: a wrong cast is an Error, not an Exception.
      // ignore: avoid_catches_without_on_clauses
    } catch (_) {
      throw const ApiFailure();
    }
  }

  ApiFailure _failure(http.Response response) {
    final seconds = int.tryParse(response.headers['retry-after'] ?? '');
    Problem? problem;
    try {
      problem = Problem.fromJson(
        jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>,
      );
      // An answer that cannot be read is no problem report, whatever the reason.
      // ignore: avoid_catches_without_on_clauses
    } catch (_) {
      problem = null;
    }
    return ApiFailure(
      problem: problem,
      retryAfter: seconds == null ? null : Duration(seconds: seconds),
    );
  }

  String newKey() => randomKey(_random);
}

/// A random UUID, version 4.
String randomKey(Random random) {
  final b = [for (var i = 0; i < 16; i++) random.nextInt(256)];
  b[6] = b[6] & 0x0f | 0x40;
  b[8] = b[8] & 0x3f | 0x80;
  final hex = [for (final x in b) x.toRadixString(16).padLeft(2, '0')].join();
  return [
    hex.substring(0, 8),
    hex.substring(8, 12),
    hex.substring(12, 16),
    hex.substring(16, 20),
    hex.substring(20),
  ].join('-');
}

/// The engine for all features; main.dart fills it in.
final apiProvider = SharedProvider<EngineApi>(
  (ref) => throw StateError('main.dart gives the engine'),
);
