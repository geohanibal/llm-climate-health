/// Widget tests for KpiSummaryCard with several provinces.
///
/// Author: Sergi Koniashvili (LLM-Climate-Health, bachelor thesis)
library;

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:climate_health_frontend/models/period_record.dart';
import 'package:climate_health_frontend/widgets/kpi_summary_card.dart';

void main() {
  Future<void> pump(WidgetTester tester, List<PeriodRecord> data) async {
    tester.view.physicalSize = const Size(1400, 900);
    tester.view.devicePixelRatio = 1.0;
    addTearDown(tester.view.reset);
    await tester.pumpWidget(MaterialApp(
      home: Scaffold(body: KpiSummaryCard(data: data, resolution: 'month')),
    ));
  }

  testWidgets('several provinces: population is summed, rainfall averaged', (tester) async {
    // Two provinces, two months; population grows slightly in month 2.
    await pump(tester, const [
      PeriodRecord(period: '2022-01', admin1Pcode: 'TH10', caseCount: 10, population: 5000000, precipitationSumMm: 100),
      PeriodRecord(period: '2022-02', admin1Pcode: 'TH10', caseCount: 20, population: 5100000, precipitationSumMm: 200),
      PeriodRecord(period: '2022-01', admin1Pcode: 'TH37', caseCount: 1, population: 400000, precipitationSumMm: 50),
      PeriodRecord(period: '2022-02', admin1Pcode: 'TH37', caseCount: 2, population: 400000, precipitationSumMm: 50),
    ]);

    expect(find.text('33'), findsOneWidget); // total cases
    // Latest population of both provinces: 5.1M + 0.4M = 5.5M (not the 2.7M mean).
    expect(find.text('2 provinces, 2 periods (Pop: 5.5M)'), findsOneWidget);
    expect(find.text('Avg Rainfall'), findsOneWidget);
    expect(find.text('100.0 mm'), findsOneWidget); // (100+200+50+50)/4
    expect(find.text('Total Rainfall'), findsNothing);
  });

  testWidgets('one series keeps the total rainfall', (tester) async {
    await pump(tester, const [
      PeriodRecord(period: '2022-01', caseCount: 10, population: 1000, precipitationSumMm: 100),
      PeriodRecord(period: '2022-02', caseCount: 20, population: 1000, precipitationSumMm: 200),
    ]);

    expect(find.text('Total Rainfall'), findsOneWidget);
    expect(find.text('300 mm'), findsOneWidget);
  });
}
