/// The one door to the library that sends requests; only the way to the engine uses it.
library;

import 'package:app/core/constants/app_settings.dart';

export 'package:http/http.dart' show Client, ClientException, Request, Response;

/// An address of the engine on this phone.
Uri engineAddress(int port, String path) =>
    Uri.parse('http://${AppSettings.engineHost}:$port$path');
