/// HTTP client for the Climate-Health ETL backend.
///
/// Author: Sergi Koniashvili (LLM-Climate-Health, bachelor thesis)
library;

import 'dart:convert';
import 'dart:typed_data';

import 'package:http/http.dart' as http;

import '../models/admin1_unit.dart';
import '../models/chat_models.dart';
import '../models/discovered_source.dart';
import '../models/integration_request_params.dart';
import '../models/integration_result.dart';
import '../models/literature_item.dart';
import '../models/parsed_request.dart';
import '../models/platform_options.dart';
import '../models/source_comparison.dart';

/// Base URL of the FastAPI backend. Overridable at build time with
/// `--dart-define=BACKEND_URL=https://your-deployment` for production
/// builds, defaulting to the local dev server for day-to-day development.
const String backendBaseUrl = String.fromEnvironment(
  'BACKEND_URL',
  defaultValue: 'http://127.0.0.1:8000',
);

/// Thrown when the backend rejects a request or is unreachable, carrying a
/// message that is safe to show directly to the end user.
class ApiException implements Exception {
  final String message;
  const ApiException(this.message);

  @override
  String toString() => message;
}

/// Thin wrapper around the backend's REST endpoints. Holds no state of its
/// own; every call is a fresh HTTP request.
class ApiClient {
  const ApiClient();

  Future<PlatformOptions> fetchOptions() async {
    final response = await http.get(Uri.parse('$backendBaseUrl/api/options'));
    _throwIfNotOk(response);
    return PlatformOptions.fromJson(_decodeJsonObject(response));
  }

  /// Sends the user's free-text description to the LLM-backed parser and
  /// returns a best-effort request plan for the form to prefill. Throws
  /// [ApiException] (e.g. 503) if the server has no LLM configured.
  Future<ParsedRequest> parseRequest(String text) async {
    final response = await http.post(
      Uri.parse('$backendBaseUrl/api/parse-request'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({'text': text}),
    );
    _throwIfNotOk(response);
    return ParsedRequest.fromJson(_decodeJsonObject(response));
  }

  /// Sends conversation messages and UI state context to the Copilot AI assistant,
  /// receiving an intelligent, multilingual response with suggested actions/prompts.
  Future<ChatResponse> sendChatMessage({
    required List<ChatMessage> messages,
    ChatContext? context,
  }) async {
    final response = await http.post(
      Uri.parse('$backendBaseUrl/api/chat'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({
        'messages': messages.map((m) => m.toJson()).toList(),
        if (context != null) 'context': context.toJson(),
      }),
    );
    _throwIfNotOk(response);
    return ChatResponse.fromJson(_decodeJsonObject(response));
  }


  /// Searches WHO GHO and HDX for real, citable case-data sources for a
  /// disease/region, so the user can pick one instead of being limited to
  /// the single built-in source. Best-effort on the backend — an empty
  /// list here means nothing was found, not necessarily an error.
  Future<List<DiscoveredSource>> searchCaseSources(String disease, String region) async {
    final uri = Uri.parse('$backendBaseUrl/api/search-case-sources').replace(
      queryParameters: {'disease': disease, 'region': region},
    );
    final response = await http.get(uri);
    _throwIfNotOk(response);
    final decoded = jsonDecode(utf8.decode(response.bodyBytes)) as List;
    return decoded
        .map((e) => DiscoveredSource.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  /// Searches official World Bank demographic indicators and HDX demographic datasets
  /// for the selected region and optional query keywords.
  Future<List<DiscoveredSource>> searchPopulationSources(String region, [String? query]) async {
    final qParams = <String, String>{'region': region};
    if (query != null && query.trim().isNotEmpty) {
      qParams['query'] = query.trim();
    }
    final uri = Uri.parse('$backendBaseUrl/api/search-population-sources').replace(
      queryParameters: qParams,
    );
    final response = await http.get(uri);
    _throwIfNotOk(response);
    final decoded = jsonDecode(utf8.decode(response.bodyBytes)) as List;
    return decoded
        .map((e) => DiscoveredSource.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  /// Fetches the sorted list of Admin1 provinces available for [region].
  Future<List<Admin1Unit>> fetchAdmin1Units(String region) async {
    final uri = Uri.parse('$backendBaseUrl/api/admin1-units').replace(
      queryParameters: {'region': region},
    );
    final response = await http.get(uri);
    _throwIfNotOk(response);
    final decoded = jsonDecode(utf8.decode(response.bodyBytes)) as List;
    return decoded
        .map((e) => Admin1Unit.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  Future<IntegrationResult> runIntegration(IntegrationRequestParams params) async {
    if (params.caseDataSource == 'custom_upload' ||
        params.climateSource == 'custom_upload' ||
        params.populationSource == 'custom_upload' ||
        params.populationUploadBytes != null) {
      return _runIntegrationWithUpload(params);
    }
    return _runIntegrationJson(params);
  }

  Future<IntegrationResult> _runIntegrationJson(IntegrationRequestParams params) async {
    final response = await http.post(
      Uri.parse('$backendBaseUrl/api/integrate'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({
        'disease': params.disease,
        'region': params.region,
        'variables': params.variables,
        'start_date': _formatDate(params.startDate),
        'end_date': _formatDate(params.endDate),
        'scenario': 'historical',
        'aggregation': params.aggregation,
        'climate_source': params.climateSource,
        'case_data_source': params.caseDataSource,
        'population_source': params.populationSource,
        'custom_source_url': params.customSourceUrl,
        'who_indicator_code': params.whoIndicatorCode,
        'who_indicator_name': params.whoIndicatorName,
        'custom_population_url': params.customPopulationUrl,
        'population_indicator_code': params.populationIndicatorCode,
        'population_indicator_name': params.populationIndicatorName,
        'lag_periods': params.lagPeriods,
        'spatial_level': params.spatialLevel,
        if (params.admin1Codes != null && params.admin1Codes!.isNotEmpty)
          'admin1_codes': params.admin1Codes,
      }),
    );
    _throwIfNotOk(response);
    return IntegrationResult.fromJson(_decodeJsonObject(response));
  }

  Future<IntegrationResult> _runIntegrationWithUpload(
    IntegrationRequestParams params,
  ) async {
    final request = http.MultipartRequest(
      'POST',
      Uri.parse('$backendBaseUrl/api/integrate/upload'),
    )
      ..fields['disease'] = params.disease
      ..fields['region'] = params.region
      ..fields['variables'] = params.variables.join(',')
      ..fields['start_date'] = _formatDate(params.startDate)
      ..fields['end_date'] = _formatDate(params.endDate)
      ..fields['aggregation'] = params.aggregation
      ..fields['climate_source'] = params.climateSource
      ..fields['case_data_source'] = params.caseDataSource
      ..fields['population_source'] = params.populationSource;

    if (params.lagPeriods.isNotEmpty) {
      // The multipart endpoint expects a comma-separated list ("1,3").
      request.fields['lag_periods'] = params.lagPeriods.join(',');
    }

    if (params.customPopulationUrl != null) {
      request.fields['custom_population_url'] = params.customPopulationUrl!;
    }
    if (params.populationIndicatorCode != null) {
      request.fields['population_indicator_code'] = params.populationIndicatorCode!;
    }
    if (params.populationIndicatorName != null) {
      request.fields['population_indicator_name'] = params.populationIndicatorName!;
    }

    if (params.uploadedFileBytes != null) {
      request.files.add(
        http.MultipartFile.fromBytes(
          'file',
          params.uploadedFileBytes!,
          filename: params.uploadedFileName ?? 'cases.csv',
        ),
      );
    }

    if (params.climateUploadBytes != null) {
      request.files.add(
        http.MultipartFile.fromBytes(
          'climate_file',
          params.climateUploadBytes!,
          filename: params.climateUploadFileName ?? 'weather.csv',
        ),
      );
    }

    if (params.populationUploadBytes != null) {
      request.files.add(
        http.MultipartFile.fromBytes(
          'population_file',
          params.populationUploadBytes!,
          filename: params.populationUploadFileName ?? 'population.csv',
        ),
      );
    }

    final streamed = await request.send();
    final response = await http.Response.fromStream(streamed);
    _throwIfNotOk(response);
    return IntegrationResult.fromJson(_decodeJsonObject(response));
  }

  /// Sends a document file (PDF/TXT) or a literature URL to the AI extraction
  /// service to automatically parse and return structured bibliographic metadata.
  Future<LiteratureExtractionResult> extractLiterature({
    Uint8List? fileBytes,
    String? fileName,
    String? url,
  }) async {
    final uri = Uri.parse('$backendBaseUrl/api/extract-literature');
    final request = http.MultipartRequest('POST', uri);
    if (url != null && url.trim().isNotEmpty) {
      request.fields['url'] = url.trim();
    }
    if (fileBytes != null) {
      request.files.add(
        http.MultipartFile.fromBytes(
          'file',
          fileBytes,
          filename: fileName ?? 'document.pdf',
        ),
      );
    }
    final streamed = await request.send();
    final response = await http.Response.fromStream(streamed);
    _throwIfNotOk(response);
    return LiteratureExtractionResult.fromJson(_decodeJsonObject(response));
  }

  /// Compares two data sources (FR-27 / A19) over their temporal overlap.
  Future<SourceComparisonResponse> compareSources(
    SourceComparisonRequest req,
  ) async {
    final uri = Uri.parse('$backendBaseUrl/api/compare-sources');
    final response = await http.post(
      uri,
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode(req.toJson()),
    );
    _throwIfNotOk(response);
    return SourceComparisonResponse.fromJson(_decodeJsonObject(response));
  }

  /// Compares two sources with Source B provided as an uploaded CSV file (multipart).
  Future<SourceComparisonResponse> compareSourcesWithUpload(
    SourceComparisonRequest req,
    Uint8List fileBytes,
    String fileName,
  ) async {
    final uri = Uri.parse('/api/compare-sources/upload');
    final request = http.MultipartRequest('POST', uri)
      ..fields['request'] = jsonEncode(req.toJson())
      ..files.add(
        http.MultipartFile.fromBytes(
          'file',
          fileBytes,
          filename: fileName,
        ),
      );
    final streamed = await request.send();
    final response = await http.Response.fromStream(streamed);
    _throwIfNotOk(response);
    return SourceComparisonResponse.fromJson(_decodeJsonObject(response));
  }

  String _formatDate(DateTime d) =>
      '${d.year.toString().padLeft(4, '0')}-${d.month.toString().padLeft(2, '0')}-01';

  Map<String, dynamic> _decodeJsonObject(http.Response response) =>
      jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;

  void _throwIfNotOk(http.Response response) {
    if (response.statusCode == 200) return;
    final body = utf8.decode(response.bodyBytes);
    String detail = body;
    try {
      detail = (jsonDecode(body) as Map<String, dynamic>)['detail']?.toString() ?? body;
    } catch (_) {
      // Body wasn't JSON; fall back to the raw text already assigned above.
    }
    throw ApiException('Request failed (${response.statusCode}): $detail');
  }
}
