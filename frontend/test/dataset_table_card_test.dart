/// Widget test for the dataset table: province columns get readable headers
/// on screen, while the exported files keep the machine names
/// (admin1_pcode / admin1_name, see dataset_export_service_test.dart).
///
/// Author: Sergi Koniashvili (LLM-Climate-Health, bachelor thesis)
library;

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:climate_health_frontend/models/integration_result.dart';
import 'package:climate_health_frontend/models/period_record.dart';
import 'package:climate_health_frontend/widgets/dataset_table_card.dart';

IntegrationResult _result(List<PeriodRecord> data) => IntegrationResult(
      disease: 'dengue',
      region: 'Thailand',
      resolution: 'month',
      requestEcho: const {'spatial_level': 'admin1'},
      steps: const ['step'],
      explanation: 'test',
      explanationSource: 'fallback',
      data: data,
      sources: const ['src'],
      licenses: const ['lic'],
      cached: false,
      lastVerified: '2026-12-08T00:00:00Z',
    );

Future<void> _pump(WidgetTester tester, IntegrationResult result) async {
  await tester.pumpWidget(MaterialApp(
    home: Scaffold(body: SingleChildScrollView(child: DatasetTableCard(result: result))),
  ));
}

void main() {
  testWidgets('admin1 table shows P-code and Province headers, not the CSV names', (tester) async {
    await _pump(
      tester,
      _result(const [
        PeriodRecord(period: '2015-01', admin1Pcode: 'TH15', admin1Name: 'Ang Thong', caseCount: 9.0),
      ]),
    );

    expect(find.text('P-code'), findsOneWidget);
    expect(find.text('Province'), findsOneWidget);
    expect(find.text('admin1_pcode'), findsNothing);
    expect(find.text('admin1_name'), findsNothing);
    expect(find.text('Ang Thong'), findsOneWidget);
  });

  testWidgets('country table has no province columns', (tester) async {
    await _pump(tester, _result(const [PeriodRecord(period: '2015-01', caseCount: 9.0)]));

    expect(find.text('P-code'), findsNothing);
    expect(find.text('Province'), findsNothing);
  });
}
