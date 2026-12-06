/// Builds a downloadable PDF report summarizing one integration run (steps,
/// explanation, dataset, and sources), so results can be saved/shared
/// outside the browser tab.
///
/// Author: Sergi Koniashvili (LLM-Climate-Health, bachelor thesis)
library;

import 'dart:typed_data';

import 'package:pdf/pdf.dart';
import 'package:pdf/widgets.dart' as pw;

import '../core/formatting.dart';
import '../models/integration_result.dart';
import 'browser_download_service.dart';

class ReportPdfService {
  static final PdfColor _brand = PdfColor.fromInt(0xFF1F6F5C);

  /// Injectable so tests can supply a fake and assert on what would have
  /// been downloaded, without touching the browser.
  final BrowserDownloadService download;

  const ReportPdfService({this.download = const BrowserDownloadService()});

  static String _clean(String text) => text
      .replaceAll('—', ' - ')
      .replaceAll('–', '-')
      .replaceAll('•', '-')
      .replaceAll('°C', ' deg C')
      .replaceAll('°', ' deg');

  Future<void> downloadReport({
    required IntegrationResult result,
    required String disease,
    required String region,
  }) async {
    final bytes = await buildDocumentBytes(result: result, disease: disease, region: region);
    download.downloadBytes(bytes, 'application/pdf', 'climate_health_report.pdf');
  }

  /// Builds the report's PDF bytes without triggering a browser download —
  /// the part of report generation that's actually testable on the Dart VM.
  Future<Uint8List> buildDocumentBytes({
    required IntegrationResult result,
    required String disease,
    required String region,
  }) async {
    final isAdmin1 = (result.requestEcho['spatial_level'] as String?) == 'admin1' ||
        result.data.any((r) => r.admin1Pcode != null);
    final doc = pw.Document();

    doc.addPage(
      pw.MultiPage(
        pageFormat: PdfPageFormat.a4,
        margin: const pw.EdgeInsets.all(32),
        build: (context) => [
          pw.Text(
            'Climate-Health Data Integration Report',
            style: pw.TextStyle(fontSize: 20, fontWeight: pw.FontWeight.bold, color: _brand),
          ),
          pw.SizedBox(height: 4),
          pw.Text('Disease: ${_clean(disease)}    Region: ${_clean(region)}'),
          pw.Text(
            'Generated: ${result.lastVerified}${result.cached ? " (from cache)" : ""}',
            style: const pw.TextStyle(fontSize: 9, color: PdfColors.grey700),
          ),
          pw.SizedBox(height: 16),
          _sectionTitle('Pipeline steps'),
          ..._numberedList(result.steps),
          pw.SizedBox(height: 12),
          _sectionTitle('Explanation'),
          pw.Text(_clean(result.explanation), style: const pw.TextStyle(fontSize: 10)),
          if (result.statisticalSummary != null) ...[
            pw.SizedBox(height: 12),
            _sectionTitle('Statistical & Lag Correlation Analysis'),
            if (result.statisticalSummary!.correlations.isNotEmpty)
              _statsTable(result.statisticalSummary!),
            // Mirrors backend statistics.is_significant.
            pw.Text(
              '* Significant = at least 10 pairs and p < 0.05 in both the Pearson and the Spearman test.',
              style: const pw.TextStyle(fontSize: 8, color: PdfColors.grey700),
            ),
            if (result.statisticalSummary!.scientificDisclaimer.isNotEmpty) ...[
              pw.SizedBox(height: 4),
              pw.Text(
                _clean(result.statisticalSummary!.scientificDisclaimer),
                style: const pw.TextStyle(fontSize: 8, fontStyle: pw.FontStyle.italic, color: PdfColors.grey700),
              ),
            ],
          ],
          if (result.dataCoverage.any((c) => c.missingCount > 0)) ...[
            pw.SizedBox(height: 12),
            _sectionTitle('Data Completeness & Temporal Gaps'),
            _coverageTable(result.dataCoverage.where((c) => c.missingCount > 0).toList()),
          ],
          pw.SizedBox(height: 12),
          if (isAdmin1) ...[
            pw.Text(
              'Note: Chart and correlations are only available at country level.',
              style: const pw.TextStyle(fontSize: 9, color: PdfColors.grey700),
            ),
            pw.SizedBox(height: 8),
          ],
          _sectionTitle('Integrated dataset'),
          _datasetTable(result),
          pw.SizedBox(height: 12),
          _sectionTitle('Sources'),
          ..._bulletList(result.sources),
          // FR-25: under which conditions the data may be reused, and which
          // software version produced them.
          if (result.licenses.isNotEmpty) ...[
            pw.SizedBox(height: 8),
            _sectionTitle('Licences / terms of use'),
            ..._bulletList(result.licenses),
          ],
          pw.SizedBox(height: 8),
          pw.Text(
            'System version: ${_clean(result.systemVersion)}',
            style: const pw.TextStyle(fontSize: 9, color: PdfColors.grey700),
          ),
        ],
      ),
    );

    return doc.save();
  }

  pw.Widget _sectionTitle(String text) => pw.Padding(
        padding: const pw.EdgeInsets.only(bottom: 6),
        child: pw.Text(
          _clean(text),
          style: pw.TextStyle(fontSize: 14, fontWeight: pw.FontWeight.bold, color: _brand),
        ),
      );

  List<pw.Widget> _numberedList(List<String> items) => [
        for (var i = 0; i < items.length; i++)
          pw.Padding(
            padding: const pw.EdgeInsets.only(bottom: 4),
            child: pw.Text('${i + 1}. ${_clean(items[i])}', style: const pw.TextStyle(fontSize: 10)),
          ),
      ];

  List<pw.Widget> _bulletList(List<String> items) => [
        for (final item in items)
          pw.Padding(
            padding: const pw.EdgeInsets.only(bottom: 3),
            child: pw.Text('-  ${_clean(item)}', style: const pw.TextStyle(fontSize: 10)),
          ),
      ];

  pw.Widget _statsTable(StatisticalSummary stats) {
    return pw.TableHelper.fromTextArray(
      headers: const [
        'Variable',
        'Time Lag',
        'Pearson r',
        'p-value',
        'Spearman rho',
        'Significant*',
      ],
      data: stats.correlations
          .map((c) => [
                c.variable == 'temperature' ? 'Temperature' : 'Precipitation',
                c.lagPeriods == 0 ? 'Lag 0 (same)' : 'Lag ${c.lagPeriods}',
                c.pearsonR != null ? c.pearsonR!.toStringAsFixed(3) : '-',
                c.pearsonP != null ? (c.pearsonP! < 0.001 ? '< 0.001' : c.pearsonP!.toStringAsFixed(3)) : '-',
                c.spearmanRho != null ? c.spearmanRho!.toStringAsFixed(3) : '-',
                c.significant ? 'Yes *' : 'No',
              ])
          .toList(),
      headerStyle: pw.TextStyle(fontWeight: pw.FontWeight.bold, fontSize: 8, color: PdfColors.white),
      headerDecoration: pw.BoxDecoration(color: _brand),
      cellStyle: const pw.TextStyle(fontSize: 8),
      cellAlignment: pw.Alignment.centerLeft,
      border: null,
    );
  }

  /// Tmin/Tmax columns appear only when present (FR-24). Lag columns are left
  /// out on purpose: they would make the page too wide and are available in
  /// the CSV/JSON export.
  pw.Widget _datasetTable(IntegrationResult result) {
    final hasAdmin1 = result.data.any((r) => r.admin1Pcode != null);
    final hasMin = result.data.any((r) => r.temperatureMinC != null);
    final hasMax = result.data.any((r) => r.temperatureMaxC != null);
    String temp(double? v) => v != null ? v.toStringAsFixed(1) : '-';
    return pw.TableHelper.fromTextArray(
      headers: [
        if (hasAdmin1) 'P-code',
        if (hasAdmin1) 'Province',
        'Period',
        'Cases',
        'Population',
        'Incidence / 100k',
        'Temp mean (deg C)',
        if (hasMin) 'Temp min (deg C)',
        if (hasMax) 'Temp max (deg C)',
        'Precip sum (mm)',
      ],
      data: result.data
          .map((r) => [
                if (hasAdmin1) _clean(r.admin1Pcode ?? ''),
                if (hasAdmin1) _clean(r.admin1Name ?? ''),
                r.period,
                _clean(Formatting.caseCount(r.caseCount)),
                _clean(Formatting.population(r.population)),
                _clean(Formatting.incidenceRate(r.incidenceRatePer100k)),
                temp(r.temperatureMeanC),
                if (hasMin) temp(r.temperatureMinC),
                if (hasMax) temp(r.temperatureMaxC),
                r.precipitationSumMm != null ? r.precipitationSumMm!.toStringAsFixed(0) : '-',
              ])
          .toList(),
      headerStyle: pw.TextStyle(fontWeight: pw.FontWeight.bold, fontSize: 8, color: PdfColors.white),
      headerDecoration: pw.BoxDecoration(color: _brand),
      cellStyle: const pw.TextStyle(fontSize: 8),
      cellAlignment: pw.Alignment.centerLeft,
      border: null,
    );
  }

  pw.Widget _coverageTable(List<DataCoverage> items) {
    return pw.TableHelper.fromTextArray(
      headers: const ['Column', 'Completeness', 'Missing Periods', 'Reason'],
      headerStyle: pw.TextStyle(fontWeight: pw.FontWeight.bold, fontSize: 8, color: PdfColors.white),
      headerDecoration: const pw.BoxDecoration(color: PdfColors.grey700),
      cellStyle: const pw.TextStyle(fontSize: 8),
      cellPadding: const pw.EdgeInsets.symmetric(horizontal: 4, vertical: 3),
      data: items.map((c) {
        final ranges = c.missingRanges
            .map((r) => r.start == r.end ? r.start : '${r.start}-${r.end}')
            .join(', ');
        String reasonStr = c.reason ?? 'none';
        if (c.reason == 'outside_source_coverage' && c.availableRange != null) {
          reasonStr = 'outside coverage (${c.availableRange!['start']}..${c.availableRange!['end']})';
        }
        return [
          _clean(c.column),
          '${(100.0 - c.missingPercent).toStringAsFixed(1)}% (${c.periodsWithValue}/${c.totalPeriods})',
          _clean('${c.missingCount} ($ranges)'),
          _clean(reasonStr),
        ];
      }).toList(),
    );
  }
}
