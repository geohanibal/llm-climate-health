/// The "describe what you need" request form: disease, region, climate
/// variables, date range, temporal aggregation, and scientific
/// data-source selection.
///
/// Author: Sergi Koniashvili (LLM-Climate-Health, bachelor thesis)
library;

import 'dart:typed_data';

import 'package:file_picker/file_picker.dart';
import 'package:flutter/material.dart';

import '../core/localization.dart';
import '../core/responsive.dart';
import '../models/admin1_unit.dart';
import '../models/data_source_info.dart';
import '../models/integration_request_params.dart';
import '../models/discovered_source.dart';
import '../models/parsed_request.dart';
import '../models/platform_options.dart';
import '../services/api_client.dart';
import 'population_search_dialog.dart';
import 'section_card.dart';
import 'source_search_dialog.dart';
import 'world_map_dialog.dart';

/// Stateful form card that collects an [IntegrationRequestParams] from the
/// user and hands it to [onSubmit] once "Run integration" is pressed. All
/// dropdown choices come from [options], which is fetched from the backend
/// at startup so nothing here is hardcoded.
class RequestFormCard extends StatefulWidget {
  final PlatformOptions options;
  final bool isSubmitting;
  final ValueChanged<IntegrationRequestParams> onSubmit;
  final Future<List<Admin1Unit>> Function(String region)? fetchAdmin1Units;

  const RequestFormCard({
    super.key,
    required this.options,
    required this.isSubmitting,
    required this.onSubmit,
    this.fetchAdmin1Units,
  });

  @override
  State<RequestFormCard> createState() => RequestFormCardState();
}

/// Public so [HomePage] can reach [applyPrefill] through a `GlobalKey` when
/// the natural-language card returns a parsed request.
class RequestFormCardState extends State<RequestFormCard> {
  static final DateTime _minDate = DateTime(1990, 1, 1);
  static final DateTime _maxDate = DateTime.now();
  static const Set<String> _admin1Regions = {'Thailand', 'Laos', 'Sri Lanka', 'El Salvador'};

  late String _disease = widget.options.diseases.keys.first;
  late String? _region = _initialRegion();
  String _spatialMode = 'country';
  List<Admin1Unit> _admin1Units = [];
  bool _loadingAdmin1Units = false;
  String? _admin1LoadError;
  String? _loadedAdmin1Region;
  final Set<String> _selectedAdmin1Codes = {};
  /// The province list is open while choosing; "Done" collapses it to a
  /// compact summary (chips) and "Edit" opens it again.
  bool _provincePanelExpanded = true;
  final TextEditingController _provinceSearchController = TextEditingController();
  String _provinceSearchQuery = '';
  final Set<String> _variables = {'temperature', 'precipitation'};

  /// Selected lags (FR-23): each adds one shifted copy of every climate
  /// variable as its own column, e.g. temperature_lag1.
  final Set<int> _lagPeriods = {};
  bool _showLagHelp = false;
  DateTime _startDate = DateTime(2015, 1, 1);
  DateTime _endDate = DateTime(2023, 12, 1);
  late String _aggregation = widget.options.aggregations.first;

  // Seeded from the region-filtered lists (not the raw, unfiltered options)
  // so the very first build can never hand a DropdownButtonFormField a
  // value that isn't among its own filtered items — that mismatch throws
  // an assertion. Both filters only need `widget.options` and `_region`,
  // already initialized above.
  late String _climateSource = _climateSourceOptions().first.id;
  late String _caseDataSource = _caseDataSourceOptions().first.id;
  late String _populationSource = _initialPopulationSource();
  String? _whoIndicatorCode;
  String? _whoIndicatorName;
  // Disease the currently-picked WHO indicator was searched/selected for —
  // used by [_reconcileSources] to drop a stale pick (see its doc).
  String? _whoIndicatorDisease;
  String? _populationIndicatorCode;
  String? _populationIndicatorName;
  final TextEditingController _customUrlController = TextEditingController();
  final TextEditingController _customPopulationUrlController = TextEditingController();
  Uint8List? _uploadedBytes;
  String? _uploadedFileName;
  Uint8List? _climateUploadBytes;
  String? _climateUploadFileName;
  Uint8List? _populationUploadBytes;
  String? _populationUploadFileName;

  String? _validationError;

  String _initialPopulationSource() {
    return widget.options.populationSources.isNotEmpty
        ? widget.options.populationSources.first.id
        : 'worldbank';
  }

  @override
  void dispose() {
    _customUrlController.dispose();
    _customPopulationUrlController.dispose();
    _provinceSearchController.dispose();
    super.dispose();
  }

  /// Every region the platform knows about, regardless of disease or
  /// source: the region is chosen first, and the source dropdowns below
  /// filter themselves to what's actually available for it (see
  /// [_climateSourceOptions] and [_caseDataSourceOptions]) — this is what
  /// keeps an incompatible region/source pair from ever being selectable
  /// in the first place, rather than only failing at submit time.
  List<String> _allRegionNames() => widget.options.regions.keys.toList()..sort();

  /// Picks a sensible default region at first load: prefer one the default
  /// disease actually has built-in data for, so the initial form is a
  /// valid, runnable combination out of the box.
  String? _initialRegion() {
    final diseaseRegions = widget.options.diseases[_disease]?.regions;
    if (diseaseRegions != null && diseaseRegions.isNotEmpty) {
      final sorted = List<String>.from(diseaseRegions)..sort();
      return sorted.first;
    }
    return _allRegionNames().firstOrNull;
  }

  /// Whether the built-in source has real case data for [_disease] in
  /// [_region] — the only case-data source whose availability depends on
  /// the region, since who_gho/custom_url/custom_upload work anywhere.
  bool _builtinAvailableForCurrentRegion() {
    return widget.options.diseases[_disease]?.regions.contains(_region) ?? false;
  }

  /// Climate sources compatible with [_region] (e.g. TMD only covers
  /// Thailand). A source with no entry in `climateSourceRegions` is global.
  List<DataSourceInfo> _climateSourceOptions() {
    return widget.options.climateSources.where((s) {
      final restriction = widget.options.climateSourceRegions[s.id];
      return restriction == null || restriction.contains(_region);
    }).toList();
  }

  /// Case-data sources compatible with [_region]: every source except
  /// "builtin" works for any region (the user supplies the data), so only
  /// "builtin" needs filtering.
  List<DataSourceInfo> _caseDataSourceOptions() {
    return widget.options.caseDataSources
        .where((s) => s.id != 'builtin' || _builtinAvailableForCurrentRegion())
        .toList();
  }

  /// Re-validates the selected climate/case-data sources against
  /// [_region]/[_disease] whenever either changes, and swaps away from
  /// whatever became invalid — so an incompatible combination can never
  /// linger in the form waiting to fail at submit time.
  void _reconcileSources() {
    final validClimate = _climateSourceOptions();
    // validClimate can't currently be empty (at least one configured
    // climate source is always region-unrestricted — see
    // test_config.py's invariant test), but guard defensively rather than
    // let a future config change throw a StateError here.
    if (validClimate.isNotEmpty && !validClimate.any((s) => s.id == _climateSource)) {
      _climateSource = validClimate.first.id;
    }
    if (_caseDataSource == 'builtin' && !_builtinAvailableForCurrentRegion()) {
      _caseDataSource = 'custom_url';
    }
    // A WHO indicator is disease-specific (e.g. "estimated malaria cases"
    // means nothing for cholera) — carrying a stale one over would submit
    // the new disease's label with the old disease's numbers. Dropping it
    // forces a fresh search; the submit-time check ("Search and pick a WHO
    // indicator first") keeps it from being submitted empty in the
    // meantime.
    if (_whoIndicatorCode != null && _whoIndicatorDisease != _disease) {
      _whoIndicatorCode = null;
      _whoIndicatorName = null;
      _whoIndicatorDisease = null;
    }
    if (!_canUseAdmin1) {
      _spatialMode = 'country';
      _resetAdmin1Selection();
    }
  }

  void _resetAdmin1Selection() {
    _selectedAdmin1Codes.clear();
    _provincePanelExpanded = true;
    _admin1Units = [];
    _loadedAdmin1Region = null;
    _admin1LoadError = null;
    _loadingAdmin1Units = false;
    _provinceSearchController.clear();
    _provinceSearchQuery = '';
  }

  Future<void> _loadAdmin1Units() async {
    final targetRegion = _region;
    if (targetRegion == null || !_canUseAdmin1) return;
    setState(() {
      _loadingAdmin1Units = true;
      _admin1LoadError = null;
    });
    try {
      final loader = widget.fetchAdmin1Units ?? (r) => const ApiClient().fetchAdmin1Units(r);
      final units = await loader(targetRegion);
      if (!mounted || _region != targetRegion) return;
      setState(() {
        _admin1Units = units;
        _loadedAdmin1Region = targetRegion;
        _loadingAdmin1Units = false;
      });
    } catch (e) {
      if (!mounted || _region != targetRegion) return;
      setState(() {
        _admin1LoadError = e.toString();
        _loadingAdmin1Units = false;
      });
    }
  }

  bool get _canUseAdmin1 => _disease == 'dengue' && _admin1Regions.contains(_region);

  /// Whether the request will run at province level; then climate and
  /// population come from bundled province files, not from the dropdowns.
  bool get _isAdmin1Mode => _canUseAdmin1 && _spatialMode != 'country';

  void _onDiseaseChanged(String disease) {
    setState(() {
      _disease = disease;
      _reconcileSources();
    });
    if (_canUseAdmin1 && _spatialMode == 'admin1_selected' && _loadedAdmin1Region != _region) {
      _loadAdmin1Units();
    }
  }

  void _onRegionChanged(String? region) {
    final regionChanged = region != _region;
    setState(() {
      _region = region;
      if (regionChanged) {
        _resetAdmin1Selection();
      }
      _reconcileSources();
    });
    if (regionChanged && _canUseAdmin1 && _spatialMode == 'admin1_selected') {
      _loadAdmin1Units();
    }
  }

  void _onCaseDataSourceChanged(String source) {
    final previous = _caseDataSource;
    setState(() => _caseDataSource = source);
    if (source == 'who_gho') {
      _openSourceSearch(revertTo: previous);
    }
  }

  /// Opens the WHO GHO / HDX search dialog. If the user cancels without
  /// picking a result, [revertTo] restores the previously selected
  /// case-data source instead of leaving `who_gho` selected with no
  /// indicator chosen (which would fail validation on submit).
  Future<void> _openSourceSearch({String? revertTo}) async {
    if (_region == null) {
      setState(() => _validationError = 'Pick a region first, then search for sources.');
      if (revertTo != null) setState(() => _caseDataSource = revertTo);
      return;
    }
    final diseaseLabel = widget.options.diseases[_disease]?.label ?? _disease;
    final picked = await showDialog<DiscoveredSource>(
      context: context,
      builder: (context) => SourceSearchDialog(
        diseaseKey: _disease,
        diseaseLabel: diseaseLabel,
        region: _region!,
      ),
    );
    if (picked == null) {
      if (revertTo != null) setState(() => _caseDataSource = revertTo);
      return;
    }
    setState(() {
      if (picked.isWhoGho) {
        _caseDataSource = 'who_gho';
        _whoIndicatorCode = picked.indicatorCode;
        _whoIndicatorName = picked.title;
        _whoIndicatorDisease = _disease;
      } else {
        _caseDataSource = 'custom_url';
        _customUrlController.text = picked.resourceUrl ?? picked.datasetUrl;
      }
    });
  }

  Future<void> _pickDate({required bool isStart}) async {
    final picked = await showDatePicker(
      context: context,
      initialDate: isStart ? _startDate : _endDate,
      firstDate: _minDate,
      lastDate: _maxDate,
      helpText: isStart ? 'Select start month' : 'Select end month',
    );
    if (picked == null) return;
    setState(() {
      if (isStart) {
        _startDate = DateTime(picked.year, picked.month, 1);
      } else {
        _endDate = DateTime(picked.year, picked.month, 1);
      }
    });
  }

  Future<void> _pickFile() async {
    final result = await FilePicker.platform.pickFiles(
      type: FileType.custom,
      allowedExtensions: ['csv'],
      withData: true,
    );
    if (result == null || result.files.isEmpty) return;
    setState(() {
      _uploadedBytes = result.files.single.bytes;
      _uploadedFileName = result.files.single.name;
    });
  }

  Future<void> _pickClimateFile() async {
    final result = await FilePicker.platform.pickFiles(
      type: FileType.custom,
      allowedExtensions: ['csv'],
      withData: true,
    );
    if (result == null || result.files.isEmpty) return;
    setState(() {
      _climateUploadBytes = result.files.single.bytes;
      _climateUploadFileName = result.files.single.name;
    });
  }

  void _onPopulationSourceChanged(String source) {
    final previous = _populationSource;
    setState(() => _populationSource = source);
    if (source == 'worldbank_indicator') {
      _openPopulationSearch(revertTo: previous);
    }
  }

  Future<void> _openPopulationSearch({String? revertTo}) async {
    if (_region == null) {
      setState(() => _validationError = 'Pick a region first, then search for demographic indicators.');
      if (revertTo != null) setState(() => _populationSource = revertTo);
      return;
    }
    final picked = await showDialog<DiscoveredSource>(
      context: context,
      builder: (context) => PopulationSearchDialog(region: _region!),
    );
    if (picked == null) {
      if (revertTo != null && _populationIndicatorCode == null) {
        setState(() => _populationSource = revertTo);
      }
      return;
    }
    setState(() {
      if (picked.isWorldBank && picked.indicatorCode != null) {
        _populationSource = 'worldbank_indicator';
        _populationIndicatorCode = picked.indicatorCode;
        _populationIndicatorName = picked.title;
      } else {
        _populationSource = 'custom_url';
        _customPopulationUrlController.text = picked.resourceUrl ?? picked.datasetUrl;
      }
    });
  }

  Future<void> _pickPopulationFile() async {
    final result = await FilePicker.platform.pickFiles(
      type: FileType.custom,
      allowedExtensions: ['csv'],
      withData: true,
    );
    if (result == null || result.files.isEmpty) return;
    setState(() {
      _populationUploadBytes = result.files.single.bytes;
      _populationUploadFileName = result.files.single.name;
    });
  }

  Future<void> _pickRegionOnMap() async {
    final selected = await showDialog<String>(
      context: context,
      builder: (context) => WorldMapDialog(
        regions: widget.options.regions,
        availableRegions: _allRegionNames().toSet(),
        initialRegion: _region,
      ),
    );
    if (selected != null) _onRegionChanged(selected);
  }

  /// Applies a best-effort [ParsedRequest] from the natural-language card.
  /// Only overwrites a field when the parsed value is present and valid;
  /// [_reconcileSources] runs last so an incompatible disease/region/source
  /// combination the model suggested is corrected the same way a manual
  /// pick would be.
  void applyPrefill(ParsedRequest r) {
    setState(() {
      if (r.disease != null && widget.options.diseases.containsKey(r.disease)) {
        _disease = r.disease!;
      }
      if (r.region != null && widget.options.regions.containsKey(r.region)) {
        if (r.region != _region) {
          _resetAdmin1Selection();
        }
        _region = r.region;
      }
      if (r.variables != null && r.variables!.isNotEmpty) {
        _variables
          ..clear()
          ..addAll(r.variables!.where(widget.options.variables.contains));
      }
      if (r.startDate != null) {
        _startDate = DateTime(r.startDate!.year, r.startDate!.month, 1);
      }
      if (r.endDate != null) {
        _endDate = DateTime(r.endDate!.year, r.endDate!.month, 1);
      }
      if (r.aggregation != null && widget.options.aggregations.contains(r.aggregation)) {
        _aggregation = r.aggregation!;
      }
      if (r.climateSource != null &&
          widget.options.climateSources.any((s) => s.id == r.climateSource)) {
        _climateSource = r.climateSource!;
      }
      _reconcileSources();
    });
  }

  String get currentDisease => _disease;
  String? get currentRegion => _region;
  DateTime get currentStartDate => _startDate;
  DateTime get currentEndDate => _endDate;

  void applyDateRange(DateTime start, DateTime end) {
    setState(() {
      _startDate = DateTime(start.year, start.month, start.day);
      _endDate = DateTime(end.year, end.month, end.day);
    });
  }

  void applyClimateSource(String source) {
    if (widget.options.climateSources.any((s) => s.id == source)) {
      setState(() => _climateSource = source);
    }
  }

  void openCaseSourceSearch() => _openSourceSearch();

  void openPopulationSourceSearch() => _openPopulationSearch();

  /// Public programmatic submission for callers like [HomePage] driving
  /// searches triggered directly from the Climate-Health Copilot drawer.
  void submitForm() => _submit();

  /// Applies a best-effort [ParsedRequest] and immediately triggers form submission.
  void applyPrefillAndSubmit(ParsedRequest r) {
    applyPrefill(r);
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted) {
        _submit();
      }
    });
  }

  void _submit() {
    if (_region == null) {
      setState(
        () => _validationError =
            'No built-in data is available for this disease yet — switch to a '
            'custom URL or file upload, or pick a different disease.',
      );
      return;
    }
    if (_variables.isEmpty) {
      setState(() => _validationError = 'Select at least one climate variable.');
      return;
    }
    if (_caseDataSource == 'custom_url' && _customUrlController.text.trim().isEmpty) {
      setState(() => _validationError = 'Enter a URL for the custom data source.');
      return;
    }
    if (_caseDataSource == 'custom_upload' && _uploadedBytes == null) {
      setState(() => _validationError = 'Upload a CSV file for the custom data source.');
      return;
    }
    if (_climateSource == 'custom_upload' && _climateUploadBytes == null && _uploadedBytes == null) {
      setState(() => _validationError = 'Upload a CSV file for the custom weather source.');
      return;
    }
    if (_caseDataSource == 'who_gho' && _whoIndicatorCode == null) {
      setState(() => _validationError = 'Search and pick a WHO indicator first.');
      return;
    }
    if (_populationSource == 'worldbank_indicator' && _populationIndicatorCode == null) {
      setState(() => _validationError = 'Search and pick a demographic indicator first.');
      return;
    }
    if (_populationSource == 'custom_url' && _customPopulationUrlController.text.trim().isEmpty) {
      setState(() => _validationError = 'Enter a URL for the custom population data source.');
      return;
    }
    if (_populationSource == 'custom_upload' && _populationUploadBytes == null) {
      setState(() => _validationError = 'Upload a CSV file for the custom population data source.');
      return;
    }
    setState(() => _validationError = null);

    widget.onSubmit(
      IntegrationRequestParams(
        disease: _disease,
        region: _region!,
        variables: _variables.toList(),
        lagPeriods: (_lagPeriods.toList()..sort()),
        startDate: _startDate,
        endDate: _endDate,
        aggregation: _aggregation,
        // Province mode always uses the bundled ERA5 file (backend rule).
        climateSource: _isAdmin1Mode ? 'open-meteo-era5' : _climateSource,
        caseDataSource: _caseDataSource,
        populationSource: _populationSource,
        customSourceUrl:
            _caseDataSource == 'custom_url' ? _customUrlController.text.trim() : null,
        uploadedFileBytes: _caseDataSource == 'custom_upload' ? _uploadedBytes : null,
        uploadedFileName: _caseDataSource == 'custom_upload' ? _uploadedFileName : null,
        climateUploadBytes:
            _climateSource == 'custom_upload' ? (_climateUploadBytes ?? _uploadedBytes) : null,
        climateUploadFileName:
            _climateSource == 'custom_upload' ? (_climateUploadFileName ?? _uploadedFileName) : null,
        whoIndicatorCode: _caseDataSource == 'who_gho' ? _whoIndicatorCode : null,
        whoIndicatorName: _caseDataSource == 'who_gho' ? _whoIndicatorName : null,
        customPopulationUrl:
            _populationSource == 'custom_url' ? _customPopulationUrlController.text.trim() : null,
        populationIndicatorCode:
            _populationSource == 'worldbank_indicator' ? _populationIndicatorCode : null,
        populationIndicatorName:
            _populationSource == 'worldbank_indicator' ? _populationIndicatorName : null,
        populationUploadBytes:
            _populationSource == 'custom_upload' ? _populationUploadBytes : null,
        populationUploadFileName:
            _populationSource == 'custom_upload' ? _populationUploadFileName : null,
        spatialLevel: _isAdmin1Mode ? 'admin1' : 'country',
        admin1Codes: (_canUseAdmin1 && _spatialMode == 'admin1_selected')
            ? (_selectedAdmin1Codes.toList()..sort())
            : null,
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return SectionCard(
      title: 'Describe what you need',
      leading: Icons.tune,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'Choose a disease, a region of the world, the time span and '
            'granularity, and the scientific data sources you want it built from.',
            style: Theme.of(context).textTheme.bodySmall?.copyWith(color: Colors.grey[600]),
          ),
          const SizedBox(height: 16),
          ResponsiveFieldRow(
            columns: 2,
            children: [
              _buildDiseaseDropdown(),
              _buildRegionField(),
            ],
          ),
          if (_canUseAdmin1) ...[
            const SizedBox(height: 12),
            _buildSpatialLevelSelector(),
            if (_spatialMode == 'admin1_selected') ...[
              const SizedBox(height: 10),
              _buildProvinceSelector(),
            ],
          ],
          const SizedBox(height: 16),
          Text('Climate variables', style: Theme.of(context).textTheme.labelLarge),
          _buildVariableChips(),
          const SizedBox(height: 12),
          _buildLagSection(),
          const SizedBox(height: 16),
          ResponsiveFieldRow(
            columns: 3,
            children: [
              _buildDateButton('From', _startDate, () => _pickDate(isStart: true)),
              _buildDateButton('To', _endDate, () => _pickDate(isStart: false)),
              _buildAggregationDropdown(),
            ],
          ),
          if (_aggregation == 'daily') ...[
            const SizedBox(height: 10),
            _buildDailyDownscalingNotice(),
          ],
          const SizedBox(height: 16),
          if (_isAdmin1Mode)
            _buildAdmin1SourcesNotice()
          else ...[
            _buildClimateSourceDropdown(),
            if (_climateSource == 'custom_upload') _buildClimateUploadPicker(),
            const SizedBox(height: 16),
            _buildPopulationSourceDropdown(),
            if (_populationSource == 'worldbank_indicator') _buildPopulationIndicatorStatus(),
            if (_populationSource == 'custom_url') _buildCustomPopulationUrlField(),
            if (_populationSource == 'custom_upload') _buildPopulationUploadPicker(),
          ],
          const SizedBox(height: 16),
          Text('Case-count data source', style: Theme.of(context).textTheme.labelLarge),
          const SizedBox(height: 4),
          Text(
            'Only scientific / official surveillance sources. Bring your own '
            'via a link or an uploaded file if you prefer.',
            style: Theme.of(context).textTheme.bodySmall?.copyWith(color: Colors.grey[600]),
          ),
          const SizedBox(height: 8),
          _buildCaseDataSourceDropdown(),
          const SizedBox(height: 8),
          _buildAvailabilityStatus(),
          if (_caseDataSource == 'custom_url') _buildCustomUrlField(),
          if (_caseDataSource == 'custom_upload') _buildUploadPicker(),
          const SizedBox(height: 20),
          if (_validationError != null) _buildValidationError(),
          if (_canUseAdmin1 &&
              _spatialMode == 'admin1_selected' &&
              _selectedAdmin1Codes.isEmpty)
            ValueListenableBuilder<AppLanguage>(
              valueListenable: appLocale,
              builder: (context, lang, _) => Padding(
                key: const Key('selected_provinces_hint'),
                padding: const EdgeInsets.only(bottom: 8),
                child: Text(
                  I18n.t('selectAtLeastOneProvinceHint', lang: lang),
                  style: TextStyle(fontSize: 12, color: Colors.orange[800]),
                ),
              ),
            ),
          FilledButton.icon(
            onPressed: (widget.isSubmitting ||
                    (_canUseAdmin1 &&
                        _spatialMode == 'admin1_selected' &&
                        _selectedAdmin1Codes.isEmpty))
                ? null
                : _submit,
            icon: const Icon(Icons.play_arrow),
            label: const Text('Run integration'),
          ),
        ],
      ),
    );
  }

  Widget _buildSpatialLevelSelector() {
    return ValueListenableBuilder<AppLanguage>(
      valueListenable: appLocale,
      builder: (context, lang, _) {
        return DropdownButtonFormField<String>(
          key: const Key('spatial_level_selector'),
          initialValue: _spatialMode,
          isExpanded: true,
          decoration: InputDecoration(
            labelText: I18n.t('spatialLevel', lang: lang),
            border: const OutlineInputBorder(),
          ),
          items: [
            DropdownMenuItem(
              value: 'country',
              child: Text(I18n.t('spatialLevelCountry', lang: lang)),
            ),
            DropdownMenuItem(
              value: 'admin1_all',
              child: Text(I18n.t('spatialLevelAdmin1', lang: lang)),
            ),
            DropdownMenuItem(
              value: 'admin1_selected',
              child: Text(I18n.t('spatialLevelSelectedProvinces', lang: lang)),
            ),
          ],
          onChanged: (v) {
            if (v == null) return;
            setState(() {
              _spatialMode = v;
              if (v != 'country') {
                _aggregation = 'native';
                _climateSource = 'open-meteo-era5';
                _caseDataSource = 'builtin';
              }
            });
            if (v == 'admin1_selected' && _loadedAdmin1Region != _region) {
              _loadAdmin1Units();
            }
          },
        );
      },
    );
  }

  Widget _buildProvinceSelector() {
    return ValueListenableBuilder<AppLanguage>(
      valueListenable: appLocale,
      builder: (context, lang, _) {
        if (_loadingAdmin1Units) {
          return Padding(
            padding: const EdgeInsets.symmetric(vertical: 8),
            child: Row(
              children: [
                const SizedBox(
                  width: 16,
                  height: 16,
                  child: CircularProgressIndicator(strokeWidth: 2),
                ),
                const SizedBox(width: 8),
                Text(I18n.t('loadingProvinces', lang: lang)),
              ],
            ),
          );
        }
        if (_admin1LoadError != null) {
          return Padding(
            padding: const EdgeInsets.symmetric(vertical: 8),
            child: Row(
              children: [
                Expanded(
                  child: Text(
                    I18n.t('failedToLoadProvinces', lang: lang),
                    style: const TextStyle(color: Colors.red),
                  ),
                ),
                TextButton(
                  onPressed: _loadAdmin1Units,
                  child: const Text('Retry'),
                ),
              ],
            ),
          );
        }
        if (!_provincePanelExpanded && _selectedAdmin1Codes.isNotEmpty) {
          return _buildProvinceSummary(lang);
        }
        final q = _provinceSearchQuery.trim().toLowerCase();
        final filtered = q.isEmpty
            ? _admin1Units
            : _admin1Units
                .where(
                  (u) =>
                      u.admin1Name.toLowerCase().contains(q) ||
                      u.admin1Pcode.toLowerCase().contains(q),
                )
                .toList();
        return Container(
          key: const Key('province_selector_panel'),
          padding: const EdgeInsets.all(10),
          decoration: BoxDecoration(
            border: Border.all(color: Colors.grey.shade300),
            borderRadius: BorderRadius.circular(8),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              TextField(
                key: const Key('province_search_field'),
                controller: _provinceSearchController,
                decoration: InputDecoration(
                  hintText: I18n.t('provinceSearchHint', lang: lang),
                  prefixIcon: const Icon(Icons.search, size: 18),
                  isDense: true,
                  border: const OutlineInputBorder(),
                ),
                onChanged: (val) => setState(() => _provinceSearchQuery = val),
              ),
              const SizedBox(height: 6),
              Row(
                children: [
                  Expanded(
                    child: Text(
                      I18n.t('provincesSelectedCount', lang: lang)
                          .replaceAll('{selected}', '${_selectedAdmin1Codes.length}')
                          .replaceAll('{total}', '${_admin1Units.length}'),
                      key: const Key('province_selection_counter'),
                      style: Theme.of(context).textTheme.bodySmall,
                    ),
                  ),
                  TextButton(
                    key: const Key('province_select_all_button'),
                    onPressed: _admin1Units.isEmpty
                        ? null
                        : () => setState(() {
                              _selectedAdmin1Codes
                                  .addAll(_admin1Units.map((u) => u.admin1Pcode));
                            }),
                    child: Text(I18n.t('selectAll', lang: lang)),
                  ),
                  TextButton(
                    key: const Key('province_clear_button'),
                    onPressed: _selectedAdmin1Codes.isEmpty
                        ? null
                        : () => setState(() => _selectedAdmin1Codes.clear()),
                    child: Text(I18n.t('clearSelection', lang: lang)),
                  ),
                ],
              ),
              SizedBox(
                height: 200,
                child: ListView.builder(
                  itemCount: filtered.length,
                  itemBuilder: (context, index) {
                    final unit = filtered[index];
                    final checked = _selectedAdmin1Codes.contains(unit.admin1Pcode);
                    return CheckboxListTile(
                      key: Key('province_checkbox_${unit.admin1Pcode}'),
                      dense: true,
                      controlAffinity: ListTileControlAffinity.leading,
                      value: checked,
                      title: Text('${unit.admin1Name} (${unit.admin1Pcode})'),
                      onChanged: (val) {
                        setState(() {
                          if (val == true) {
                            _selectedAdmin1Codes.add(unit.admin1Pcode);
                          } else {
                            _selectedAdmin1Codes.remove(unit.admin1Pcode);
                          }
                        });
                      },
                    );
                  },
                ),
              ),
              Align(
                alignment: Alignment.centerRight,
                child: FilledButton.tonal(
                  key: const Key('province_done_button'),
                  onPressed: _selectedAdmin1Codes.isEmpty
                      ? null
                      : () => setState(() => _provincePanelExpanded = false),
                  child: Text(I18n.t('provincesDone', lang: lang)),
                ),
              ),
            ],
          ),
        );
      },
    );
  }

  /// Collapsed view after "Done": one removable chip per selected province
  /// and an "Edit" button that reopens the list.
  Widget _buildProvinceSummary(AppLanguage lang) {
    final nameByCode = {for (final u in _admin1Units) u.admin1Pcode: u.admin1Name};
    final codes = _selectedAdmin1Codes.toList()
      ..sort((a, b) => (nameByCode[a] ?? a).compareTo(nameByCode[b] ?? b));
    return Container(
      key: const Key('province_summary'),
      padding: const EdgeInsets.all(10),
      decoration: BoxDecoration(
        border: Border.all(color: Colors.grey.shade300),
        borderRadius: BorderRadius.circular(8),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Expanded(
            child: Wrap(
              spacing: 6,
              runSpacing: 6,
              children: [
                for (final code in codes)
                  InputChip(
                    key: Key('province_chip_$code'),
                    label: Text(nameByCode[code] ?? code),
                    deleteIcon: const Icon(Icons.close, size: 16),
                    onDeleted: () => setState(() {
                      _selectedAdmin1Codes.remove(code);
                      // Nothing left to summarise: reopen the list.
                      if (_selectedAdmin1Codes.isEmpty) _provincePanelExpanded = true;
                    }),
                  ),
              ],
            ),
          ),
          TextButton.icon(
            key: const Key('province_edit_button'),
            onPressed: () => setState(() => _provincePanelExpanded = true),
            icon: const Icon(Icons.edit, size: 16),
            label: Text(I18n.t('provincesEdit', lang: lang)),
          ),
        ],
      ),
    );
  }

  Widget _buildDiseaseDropdown() {
    return DropdownButtonFormField<String>(
      initialValue: _disease,
      isExpanded: true,
      decoration: const InputDecoration(labelText: 'Disease', border: OutlineInputBorder()),
      items: widget.options.diseases.values
          .map((d) => DropdownMenuItem(value: d.key, child: Text(d.label)))
          .toList(),
      onChanged: (v) => _onDiseaseChanged(v!),
    );
  }

  Widget _buildRegionField() {
    final regionNames = _allRegionNames();
    final countLabel = 'any of ${regionNames.length} countries — the sources below '
        'adapt to what has data here';

    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Expanded(
          child: Autocomplete<String>(
            // Region can change from outside this field too (map picker,
            // AI prefill) — Autocomplete only reads `initialValue` once
            // when created, so the key must include `_region` or an
            // external change would update the app's state but leave this
            // text field showing the old country.
            key: ValueKey(_region),
            initialValue: TextEditingValue(text: _region ?? ''),
            optionsBuilder: (value) {
              if (value.text.isEmpty) return regionNames;
              return regionNames.where(
                (r) => r.toLowerCase().contains(value.text.toLowerCase()),
              );
            },
            onSelected: _onRegionChanged,
            fieldViewBuilder: (context, controller, focusNode, onSubmit) {
              return TextField(
                controller: controller,
                focusNode: focusNode,
                decoration: InputDecoration(
                  labelText: 'Region (country)',
                  border: const OutlineInputBorder(),
                  helperText: 'Type to search — $countLabel',
                ),
              );
            },
          ),
        ),
        const SizedBox(width: 8),
        Padding(
          padding: const EdgeInsets.only(top: 4),
          child: IconButton.outlined(
            tooltip: 'Choose region on a world map',
            icon: const Icon(Icons.public),
            onPressed: _pickRegionOnMap,
          ),
        ),
      ],
    );
  }

  Widget _buildVariableChips() {
    return Wrap(
      spacing: 8,
      children: widget.options.variables.map((v) {
        final label = I18n.t(v);
        return FilterChip(
          label: Text(label),
          selected: _variables.contains(v),
          onSelected: (sel) => setState(() {
            sel ? _variables.add(v) : _variables.remove(v);
          }),
        );
      }).toList(),
    );
  }

  /// Resolution the result will have, mirroring the backend rule used by
  /// [_buildAggregationDropdown]; lags are counted in these periods.
  String _effectiveResolution() {
    switch (_aggregation) {
      case 'daily':
        return 'day';
      case 'yearly':
        return 'year';
      case 'decadal':
        return 'decade';
    }
    return _caseDataSource == 'who_gho'
        ? 'year'
        : (widget.options.diseases[_disease]?.nativeResolution ?? 'year');
  }

  /// Lag selection (FR-23) with a short, expandable explanation and a
  /// preview of the columns that will be added, so a user without a
  /// modelling background can see what the option does before running.
  Widget _buildLagSection() {
    final theme = Theme.of(context);
    final colors = theme.colorScheme;
    final unit = I18n.t('lagUnit_${_effectiveResolution()}');
    final lags = _lagPeriods.toList()..sort();
    final preview = [
      for (final v in _variables.toList()..sort())
        for (final lag in lags) '${v}_lag$lag',
    ];

    return Container(
      padding: const EdgeInsets.fromLTRB(14, 10, 14, 12),
      decoration: BoxDecoration(
        color: colors.surfaceContainerHighest.withAlpha(60),
        borderRadius: BorderRadius.circular(10),
        border: Border.all(color: colors.outlineVariant.withAlpha(90)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(Icons.calendar_month, size: 18, color: colors.primary),
              const SizedBox(width: 8),
              Expanded(
                child: Text(
                  '${I18n.t('lagColumns')} (${I18n.t('lagOptional')})',
                  style: theme.textTheme.labelLarge,
                ),
              ),
              TextButton.icon(
                key: const Key('lag_help_toggle'),
                onPressed: () => setState(() => _showLagHelp = !_showLagHelp),
                icon: Icon(_showLagHelp ? Icons.expand_less : Icons.help_outline, size: 18),
                label: Text(I18n.t('lagWhatIsThis')),
              ),
            ],
          ),
          if (_showLagHelp) ...[
            const SizedBox(height: 4),
            Text(I18n.t('lagHelpText'), style: theme.textTheme.bodySmall),
            const SizedBox(height: 8),
          ],
          const SizedBox(height: 6),
          Wrap(
            spacing: 8,
            runSpacing: 6,
            children: [
              for (var lag = 1; lag <= 6; lag++)
                FilterChip(
                  key: Key('lag_chip_$lag'),
                  label: Text('$lag $unit'),
                  selected: _lagPeriods.contains(lag),
                  onSelected: (sel) => setState(() {
                    sel ? _lagPeriods.add(lag) : _lagPeriods.remove(lag);
                  }),
                ),
            ],
          ),
          const SizedBox(height: 8),
          Text(
            preview.isEmpty
                ? I18n.t('lagNoneSelected')
                : '${I18n.t('lagAddsColumns')}: ${preview.join(', ')}',
            style: theme.textTheme.bodySmall?.copyWith(color: colors.onSurfaceVariant),
          ),
        ],
      ),
    );
  }

  Widget _buildDateButton(String label, DateTime date, VoidCallback onTap) {
    final formatted = '${date.year}-${date.month.toString().padLeft(2, '0')}';
    return OutlinedButton.icon(
      onPressed: onTap,
      icon: const Icon(Icons.calendar_month),
      label: Text('$label: $formatted'),
    );
  }

  Widget _buildAggregationDropdown() {
    // Mirrors the backend's own resolution rule (etl.py's run_integration):
    // WHO GHO indicators are always yearly regardless of the disease's
    // usual native resolution; otherwise it's the disease's own
    // (dengue = monthly, malaria/cholera = yearly) — spelling that out
    // here means "As reported" never leaves the user guessing what
    // resolution they're actually about to get.
    final nativeResolution = _caseDataSource == 'who_gho'
        ? 'year'
        : (widget.options.diseases[_disease]?.nativeResolution ?? 'year');
    final labels = {
      'native': nativeResolution == 'month' ? 'As reported (monthly)' : 'As reported (yearly)',
      'daily': 'Daily (day-by-day)',
      'yearly': 'Yearly',
      'decadal': 'Decadal',
    };
    return DropdownButtonFormField<String>(
      initialValue: _aggregation,
      isExpanded: true,
      decoration: const InputDecoration(labelText: 'Time granularity', border: OutlineInputBorder()),
      items: widget.options.aggregations
          .map((a) => DropdownMenuItem(value: a, child: Text(labels[a] ?? a)))
          .toList(),
      onChanged: (v) => setState(() => _aggregation = v!),
    );
  }

  /// In province mode the climate and population dropdowns do not apply:
  /// the backend uses its bundled province files. Say so instead of showing
  /// a choice that would be silently ignored.
  Widget _buildAdmin1SourcesNotice() {
    final hasProvincePopulation = _region == 'Thailand';
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        _statusChip(
          icon: Icons.info_outline,
          color: Colors.blueGrey,
          text: 'Province climate: ERA5 via Open-Meteo, one representative point '
              'per province (bundled file).',
        ),
        _statusChip(
          icon: Icons.info_outline,
          color: Colors.blueGrey,
          text: hasProvincePopulation
              ? 'Province population: registered population (DOPA) from the NSO '
                  'Statistical Yearbook Thailand (bundled file).'
              : 'No province population for $_region: population and incidence '
                  'stay empty.',
        ),
      ],
    );
  }

  Widget _buildClimateSourceDropdown() {
    return DropdownButtonFormField<String>(
      initialValue: _climateSource,
      isExpanded: true,
      decoration: const InputDecoration(
        labelText: 'Climate data source',
        border: OutlineInputBorder(),
      ),
      // Only sources that actually cover `_region` are offered — e.g. TMD
      // is hidden unless the region is Thailand — so an incompatible pair
      // can't be selected in the first place.
      items: _climateSourceOptions()
          .map((s) => DropdownMenuItem(
                value: s.id,
                child: Text(s.label, overflow: TextOverflow.ellipsis),
              ))
          .toList(),
      onChanged: (v) => setState(() => _climateSource = v!),
    );
  }

  Widget _buildPopulationSourceDropdown() {
    final defaultOptions = [
      const DataSourceInfo(
        id: 'worldbank',
        label: 'World Bank (Total Population - SP.POP.TOTL)',
        citation: 'World Bank Group (2024), World Development Indicators: Population, total (SP.POP.TOTL), data.worldbank.org',
      ),
      const DataSourceInfo(
        id: 'un_wpp',
        label: 'United Nations Population Division (UN WPP 2024)',
        citation: 'United Nations, Department of Economic and Social Affairs, Population Division (2024). World Population Prospects 2024 (population.un.org)',
      ),
      const DataSourceInfo(
        id: 'worldbank_indicator',
        label: 'Search Online (World Bank Indicators & HDX)',
        citation: 'Official World Bank Demographic Indicators & HDX Datasets',
      ),
      const DataSourceInfo(
        id: 'custom_upload',
        label: 'Upload custom CSV file (custom_upload)',
        citation: 'User-uploaded demographic CSV',
      ),
      const DataSourceInfo(
        id: 'custom_url',
        label: 'Custom Demographic URL (custom_url)',
        citation: 'User-provided demographic URL',
      ),
    ];

    final sourceMap = <String, DataSourceInfo>{};
    for (final opt in defaultOptions) {
      sourceMap[opt.id] = opt;
    }
    for (final opt in widget.options.populationSources) {
      sourceMap[opt.id] = opt;
    }
    final items = sourceMap.values.toList();

    return DropdownButtonFormField<String>(
      initialValue: _populationSource,
      isExpanded: true,
      decoration: InputDecoration(
        labelText: I18n.t('populationSource'),
        border: const OutlineInputBorder(),
        helperText: 'Demographic source for calculating disease incidence per 100,000',
      ),
      items: items
          .map((s) => DropdownMenuItem(
                value: s.id,
                child: Text(s.label, overflow: TextOverflow.ellipsis),
              ))
          .toList(),
      onChanged: (v) => _onPopulationSourceChanged(v!),
    );
  }

  Widget _buildPopulationIndicatorStatus() {
    return Padding(
      padding: const EdgeInsets.only(top: 8),
      child: Container(
        padding: const EdgeInsets.all(10),
        decoration: BoxDecoration(
          color: Colors.indigo.withAlpha(20),
          borderRadius: BorderRadius.circular(8),
          border: Border.all(color: Colors.indigo.withAlpha(60)),
        ),
        child: Row(
          children: [
            Icon(
              _populationIndicatorCode != null ? Icons.verified_outlined : Icons.search,
              size: 18,
              color: Colors.indigo,
            ),
            const SizedBox(width: 8),
            Expanded(
              child: Text(
                _populationIndicatorCode != null
                    ? '${_populationIndicatorName ?? _populationIndicatorCode} ($_populationIndicatorCode)'
                    : I18n.t('searchPopulationHint'),
                style: TextStyle(
                  fontSize: 12,
                  fontWeight: _populationIndicatorCode != null ? FontWeight.w600 : FontWeight.normal,
                  color: Colors.indigo.shade900,
                ),
              ),
            ),
            FilledButton.tonal(
              onPressed: () => _openPopulationSearch(),
              style: FilledButton.styleFrom(
                padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                visualDensity: VisualDensity.compact,
              ),
              child: Text(_populationIndicatorCode != null ? I18n.t('change') : I18n.t('searchPopulationOnline')),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildPopulationUploadPicker() {
    return Padding(
      padding: const EdgeInsets.only(top: 8),
      child: Row(
        children: [
          OutlinedButton.icon(
            onPressed: _pickPopulationFile,
            icon: const Icon(Icons.upload_file),
            label: Text(I18n.t('uploadPopulationCsv')),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: _populationUploadFileName != null
                ? Chip(
                    label: Text(_populationUploadFileName!, overflow: TextOverflow.ellipsis),
                    avatar: const Icon(Icons.check_circle, size: 16, color: Colors.green),
                    onDeleted: () => setState(() {
                      _populationUploadBytes = null;
                      _populationUploadFileName = null;
                    }),
                  )
                : const Text('No population file chosen (CSV with year/date and population)', style: TextStyle(fontSize: 12, color: Colors.grey)),
          ),
        ],
      ),
    );
  }

  Widget _buildCustomPopulationUrlField() {
    return Padding(
      padding: const EdgeInsets.only(top: 8),
      child: TextFormField(
        controller: _customPopulationUrlController,
        decoration: InputDecoration(
          labelText: I18n.t('customPopulationUrl'),
          hintText: I18n.t('customPopulationUrlHint'),
          border: const OutlineInputBorder(),
          isDense: true,
          prefixIcon: const Icon(Icons.link),
        ),
      ),
    );
  }

  Widget _buildDailyDownscalingNotice() {
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: Colors.amber.withAlpha(25),
        borderRadius: BorderRadius.circular(8),
        border: Border.all(color: Colors.amber.shade400.withAlpha(120)),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(Icons.info_outline, size: 20, color: Colors.amber.shade800),
          const SizedBox(width: 10),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  I18n.t('dailyDownscalingWarningTitle'),
                  style: TextStyle(
                    fontSize: 12,
                    fontWeight: FontWeight.bold,
                    color: Colors.amber.shade900,
                  ),
                ),
                const SizedBox(height: 2),
                Text(
                  I18n.t('dailyDownscalingWarningBody'),
                  style: TextStyle(
                    fontSize: 12,
                    color: Colors.brown.shade900,
                    height: 1.3,
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildCaseDataSourceDropdown() {
    return DropdownButtonFormField<String>(
      initialValue: _caseDataSource,
      isExpanded: true,
      decoration: const InputDecoration(border: OutlineInputBorder()),
      // "builtin" only appears when the disease actually has case data for
      // `_region`; who_gho/custom_url/custom_upload always work.
      items: _caseDataSourceOptions()
          .map((s) => DropdownMenuItem(
                value: s.id,
                child: Text(s.label, overflow: TextOverflow.ellipsis),
              ))
          .toList(),
      onChanged: (v) => _onCaseDataSourceChanged(v!),
    );
  }

  /// Live "does this source actually have data for what I picked" readout,
  /// so the user never has to submit and hit an error to find out.
  Widget _buildAvailabilityStatus() {
    final diseaseLabel = widget.options.diseases[_disease]?.label ?? _disease;

    if (_caseDataSource == 'who_gho') {
      return Padding(
        padding: const EdgeInsets.only(bottom: 4),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Icon(
              _whoIndicatorCode != null ? Icons.verified_outlined : Icons.cancel_outlined,
              size: 16,
              color: _whoIndicatorCode != null ? Colors.green[700] : Colors.red,
            ),
            const SizedBox(width: 6),
            Expanded(
              child: Text(
                _whoIndicatorCode != null
                    ? 'WHO GHO indicator: $_whoIndicatorName ($_whoIndicatorCode)'
                    : 'No WHO indicator selected yet.',
                style: TextStyle(
                  fontSize: 12,
                  color: _whoIndicatorCode != null ? Colors.green[700] : Colors.red,
                ),
              ),
            ),
            TextButton(
              onPressed: () => _openSourceSearch(),
              style: TextButton.styleFrom(
                padding: EdgeInsets.zero,
                minimumSize: const Size(0, 0),
                tapTargetSize: MaterialTapTargetSize.shrinkWrap,
                textStyle: const TextStyle(fontSize: 12),
              ),
              child: const Text('Change'),
            ),
          ],
        ),
      );
    }

    if (_caseDataSource != 'builtin') {
      return _statusChip(
        icon: Icons.info_outline,
        color: Colors.blueGrey,
        text: 'Using a source you provide — case counts come from your '
            'link/file; the region is only used to fetch climate data.',
      );
    }

    if (_region == null) {
      return _statusChip(
        icon: Icons.cancel_outlined,
        color: Colors.red,
        text: 'No built-in $diseaseLabel data for any region yet.',
      );
    }

    final available = _builtinAvailableForCurrentRegion();
    if (!available) {
      return _statusChip(
        icon: Icons.cancel_outlined,
        color: Colors.red,
        text: '$_region has no built-in $diseaseLabel data — pick another '
            'region, or switch to a custom URL/upload.',
      );
    }

    // Province files cover a different window than the national series.
    final diseaseInfo = widget.options.diseases[_disease];
    final coverage = _isAdmin1Mode
        ? diseaseInfo?.admin1Coverage[_region]
        : diseaseInfo?.regionCoverage[_region];
    final levelNote = _isAdmin1Mode ? ' at province level' : '';
    if (coverage != null && coverage.length == 2 && !_overlapsCoverage(coverage)) {
      return _statusChip(
        icon: Icons.warning_amber_outlined,
        color: Colors.orange[800]!,
        text: '$_region has built-in $diseaseLabel data$levelNote, but only for '
            '${coverage[0]} to ${coverage[1]} — your selected period does not '
            'overlap that, so you will get climate data with no case counts. '
            'Adjust the dates or pick a different region.',
      );
    }

    return _statusChip(
      icon: Icons.check_circle_outline,
      color: Colors.green[700]!,
      text: coverage != null && coverage.length == 2
          ? '$_region has built-in $diseaseLabel data$levelNote (${coverage[0]} to ${coverage[1]}).'
          : '$_region has built-in $diseaseLabel data.',
    );
  }

  /// Whether [_startDate]..[_endDate] overlaps a "YYYY-MM" or "YYYY"
  /// [earliest, latest] coverage span from the backend.
  bool _overlapsCoverage(List<String> coverage) {
    DateTime? parsePeriod(String period) {
      final parts = period.split('-');
      final year = int.tryParse(parts[0]);
      if (year == null) return null;
      final month = parts.length > 1 ? int.tryParse(parts[1]) ?? 1 : 1;
      return DateTime(year, month, 1);
    }

    final coverageStart = parsePeriod(coverage[0]);
    final coverageEnd = parsePeriod(coverage[1]);
    if (coverageStart == null || coverageEnd == null) return true;
    return !_endDate.isBefore(coverageStart) && !_startDate.isAfter(coverageEnd);
  }

  Widget _statusChip({required IconData icon, required Color color, required String text}) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 4),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(icon, size: 16, color: color),
          const SizedBox(width: 6),
          Expanded(child: Text(text, style: TextStyle(fontSize: 12, color: color))),
        ],
      ),
    );
  }

  Widget _buildCustomUrlField() {
    return Padding(
      padding: const EdgeInsets.only(top: 12),
      child: TextField(
        controller: _customUrlController,
        decoration: const InputDecoration(
          labelText: 'CSV URL (columns: date, cases)',
          border: OutlineInputBorder(),
          hintText: 'https://example.org/cases.csv',
        ),
      ),
    );
  }

  Widget _buildUploadPicker() {
    return Padding(
      padding: const EdgeInsets.only(top: 12),
      child: Row(
        children: [
          OutlinedButton.icon(
            onPressed: _pickFile,
            icon: const Icon(Icons.upload_file),
            label: const Text('Choose CSV file'),
          ),
          const SizedBox(width: 12),
          if (_uploadedFileName != null) Text(_uploadedFileName!),
        ],
      ),
    );
  }

  Widget _buildClimateUploadPicker() {
    return Padding(
      padding: const EdgeInsets.only(top: 8),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              OutlinedButton.icon(
                onPressed: _pickClimateFile,
                icon: const Icon(Icons.cloud_upload_outlined),
                label: const Text('Choose Weather CSV'),
              ),
              const SizedBox(width: 12),
              if (_climateUploadFileName != null)
                Expanded(
                  child: Text(
                    _climateUploadFileName!,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(fontWeight: FontWeight.w600),
                  ),
                ),
            ],
          ),
          const SizedBox(height: 4),
          Text(
            'Upload local meteorological station observations with date, temperature, and/or precipitation columns.',
            style: Theme.of(context).textTheme.bodySmall?.copyWith(color: Colors.grey[600]),
          ),
        ],
      ),
    );
  }

  Widget _buildValidationError() {
    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: Text(_validationError!, style: const TextStyle(color: Colors.red)),
    );
  }
}
