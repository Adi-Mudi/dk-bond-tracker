/// The one door to the library that sends requests; only the way to the engine uses it.
library;

import 'dart:io';

import 'package:app/core/constants/app_settings.dart';
import 'package:http/http.dart';
import 'package:http/io_client.dart';

export 'package:http/http.dart'
    show BaseClient, BaseRequest, Client, ClientException, Request, Response;

/// An address of the engine on this phone.
Uri engineAddress(int port, String path) =>
    Uri.parse('https://${AppSettings.engineHost}:$port$path');

/// The way to the engine: HTTPS, and only the certificate of its last start is
/// trusted, not the list of the phone (ADR-0065). Before the first start it
/// reaches nobody.
class EngineLine extends BaseClient {
  Client? _line;

  void trust(List<int> certificate) {
    _line?.close();
    _line = IOClient(
      HttpClient(
        context: SecurityContext(withTrustedRoots: false)
          ..setTrustedCertificatesBytes(certificate)
          ..minimumTlsProtocolVersion = TlsProtocolVersion.tls1_3,
      ),
    );
  }

  @override
  Future<StreamedResponse> send(BaseRequest request) async {
    final line = _line;
    if (line == null) throw ClientException('no certificate yet', request.url);
    try {
      return await line.send(request);
    } on TlsException {
      // Somebody else, or an engine that is going down: like no engine at all.
      throw ClientException('not our engine', request.url);
    }
  }

  @override
  void close() => _line?.close();
}
