import 'package:iioen/iioen.dart';

void expectCondition(bool condition, String message) {
  if (!condition) {
    throw StateError(message);
  }
}

Future<void> main() async {
  final client = IIOENClient(
    baseUrl: const String.fromEnvironment(
      'IIOEN_BASE_URL',
      defaultValue: 'http://127.0.0.1:8000',
    ),
    rapidApiKey: const String.fromEnvironment(
      'RAPIDAPI_KEY',
      defaultValue: 'local-dev-rapidapi-key',
    ),
    rapidApiHost: const String.fromEnvironment(
      'RAPIDAPI_HOST',
      defaultValue: 'iioen-demo.p.rapidapi.com',
    ),

    // Local dev only. RapidAPI normally injects these provider-side headers.
    devProxySecret: const String.fromEnvironment(
      'RAPIDAPI_PROXY_SECRET',
      defaultValue: 'iioen_dev_rapidapi_proxy_secret',
    ),
    devUser: const String.fromEnvironment(
      'RAPIDAPI_USER',
      defaultValue: 'phase4-dart-sdk-test-user',
    ),
  );

  final aad = {
    'purpose': 'phase4-dart-sdk-test',
    'client': 'iioen-dart-sdk',
  };

  final payload = {
    'customer': 'Phase 4 Dart Integration User',
    'email': 'phase4.dart.integration@example.com',
    'amount': 499,
    'currency': 'ZAR',
    'card_token': 'tok_phase4_dart_integration_demo',
  };

  print('Phase 4 Dart SDK test 1: usage...');
  final usage = await client.usage();
  print(usage);

  expectCondition(
    ['free', 'starter', 'pro', 'business', 'enterprise']
        .contains(usage['plan_name']),
    'Usage should return a valid plan name.',
  );

  print('\nPhase 4 Dart SDK test 2: encrypt...');
  final encrypted = await client.encrypt(
    payload,
    aad: aad,
    segment: 'payments',
    environment: 'production',
    redactPreview: true,
  );

  print(encrypted);

  final envelope = Map<String, dynamic>.from(encrypted['envelope'] as Map);

  expectCondition(
    envelope['segment'] == 'payments',
    'Envelope should contain payments segment.',
  );

  expectCondition(
    encrypted['redacted_preview'] != null,
    'Encrypt response should include redacted preview.',
  );

  print('\nPhase 4 Dart SDK test 3: verify...');
  final verified = await client.verify(envelope);
  print(verified);

  expectCondition(
    verified['valid_shape'] == true,
    'Verify should return valid_shape true.',
  );

  expectCondition(
    verified['segment'] == 'payments',
    'Verify should preserve payments segment metadata.',
  );

  print('\nPhase 4 Dart SDK test 4: decrypt...');
  final decrypted = await client.decrypt(
    envelope,
    aad: aad,
    segment: 'payments',
    environment: 'production',
  );

  print(decrypted);

  final decryptedData = Map<String, dynamic>.from(decrypted['data'] as Map);

  expectCondition(
    decryptedData['customer'] == payload['customer'],
    'Decrypted customer should match original payload.',
  );

  expectCondition(
    decryptedData['amount'] == payload['amount'],
    'Decrypted amount should match original payload.',
  );

  print('\nPhase 4 Dart SDK test 5: redact...');
  final redacted = await client.redact(payload);
  print(redacted);

  expectCondition(
    redacted['policy'] == 'IIOEN_REDACT_BASIC_V1',
    'Redact policy should match expected IIOEN policy.',
  );

  print('\nPhase 4 Dart SDK test 6: wrong segment should fail...');
  try {
    await client.decrypt(
      envelope,
      aad: aad,
      segment: 'support',
      environment: 'production',
    );

    throw StateError('Wrong segment decrypt should have failed.');
  } on IIOENApiError catch (error) {
    print('Blocked as expected:');
    print(error);
  }

  print('\nExpected result:');
  print('Dart SDK usage works.');
  print('Dart SDK encrypt works.');
  print('Dart SDK verify works.');
  print('Dart SDK decrypt works.');
  print('Dart SDK redact works.');
  print('Dart SDK wrong segment decrypt is blocked.');
  print('Phase 4 RapidAPI-first Dart SDK works.');

  client.close();
}
