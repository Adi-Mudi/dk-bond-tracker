import 'dart:convert';

import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:app/features/watchlist/domain/entities/bond_companies.dart';

const _list = 'assets/data/bond_companies.tsv';

final bondCompaniesProvider = FutureProvider<BondCompanies>((ref) async {
  final bytes = await rootBundle.load(_list);
  return BondCompanies.parse(utf8.decode(Uint8List.sublistView(bytes)));
});
