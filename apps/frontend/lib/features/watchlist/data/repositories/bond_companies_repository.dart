import 'dart:convert';

import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:app/features/watchlist/domain/entities/bond_companies.dart';
import 'package:app/features/watchlist/domain/entities/company_bonds.dart';

const _companies = 'assets/data/bond_companies.tsv';
const _bonds = 'assets/data/company_bonds.tsv';

Future<String> _read(String list) async =>
    utf8.decode(Uint8List.sublistView(await rootBundle.load(list)));

final bondCompaniesProvider = FutureProvider<BondCompanies>(
  (ref) async => BondCompanies.parse(await _read(_companies)),
);

final companyBondsProvider = FutureProvider<CompanyBonds>(
  (ref) async => CompanyBonds.parse(await _read(_bonds)),
);
