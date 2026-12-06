/// Model for a subnational Admin1 unit (province) returned by `/api/admin1-units`.
///
/// Author: Sergi Koniashvili (LLM-Climate-Health, bachelor thesis)
library;

class Admin1Unit {
  final String admin1Pcode;
  final String admin1Name;

  const Admin1Unit({
    required this.admin1Pcode,
    required this.admin1Name,
  });

  factory Admin1Unit.fromJson(Map<String, dynamic> json) {
    return Admin1Unit(
      admin1Pcode: json['admin1_pcode'] as String,
      admin1Name: json['admin1_name'] as String,
    );
  }
}
