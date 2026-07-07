import 'package:iioen/iioen.dart';

void expectCondition(bool condition, String message) {
  if (!condition) {
    throw StateError(message);
  }
}

void main() {
  final left = {
    'b': 2,
    'a': 1,
  };

  final right = {
    'a': 1,
    'b': 2,
  };

  expectCondition(
    stableJson(left) == stableJson(right),
    'Stable JSON should not depend on key order.',
  );

  final firstBody = stableJson({
    'data': {
      'email': 'first@example.com',
    },
  });

  final secondBody = stableJson({
    'data': {
      'email': 'second@example.com',
    },
  });

  expectCondition(
    firstBody != secondBody,
    'Different payloads should create different stable JSON.',
  );

  print('Phase 4 Dart SDK signing tests passed.');
}
