import 'dart:io';

import 'package:path_provider/path_provider.dart';

/// The private folder of the app on the phone; the one door to its library.
Future<Directory> appFolder() => getApplicationSupportDirectory();
