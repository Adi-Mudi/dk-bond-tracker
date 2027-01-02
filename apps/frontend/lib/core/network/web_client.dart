/// The one door to the library that sends requests; only the way to the engine uses it.
library;

import 'dart:io';

import 'package:app/core/constants/app_settings.dart';
import 'package:http/http.dart';
import 'package:http/io_client.dart';

export 'package:http/http.dart'
    show BaseClient, BaseRequest, Client, ClientException, Request, Response;

/// Where the engine of this start is, and its one-time key. They belong together:
/// each start has another port and another key (ADR-0073).
typedef EngineDoor = ({int port, String nonce});

/// An address of the engine on this phone.
Uri engineAddress(int port, String path) =>
    Uri.parse('https://${AppSettings.engineHost}:$port$path');

/// The way to the engine: HTTPS, and only the certificate of its last start is
/// trusted, not the list of the phone (ADR-0068). Before the first start it
/// reaches nobody.
///
/// A new line costs a new handshake, so questions that only read share one. It
/// ends with the certificate: a new start of the engine never meets an old line.
/// Dart takes a line that is open also for a request that keeps none, so a
/// Fetch and a Save, which must not meet a dead line, have a client of their own.
class EngineLine extends BaseClient {
  Client? _kept;
  Client? _once;

  void trust(List<int> certificate) {
    close();
    _kept = _client(certificate);
    _once = _client(certificate);
  }

  Client _client(List<int> certificate) => IOClient(
    HttpClient(
      context: SecurityContext(withTrustedRoots: false)
        ..setTrustedCertificatesBytes(certificate)
        ..minimumTlsProtocolVersion = TlsProtocolVersion.tls1_3,
    ),
  );

  @override
  Future<StreamedResponse> send(BaseRequest request) async {
    final line = request.persistentConnection ? _kept : _once;
    if (line == null) throw ClientException('no certificate yet', request.url);
    try {
      return await line.send(request);
    } on TlsException {
      // Somebody else, or an engine that is going down: like no engine at all.
      throw ClientException('not our engine', request.url);
    }
  }

  @override
  void close() {
    _kept?.close();
    _once?.close();
  }
}
