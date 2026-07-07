import 'package:iioen/iioen.dart';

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
      defaultValue: 'phase4-dart-sdk-example-user',
    ),
  );

  final aad = {
    'purpose': 'phase4-dart-sdk-example',
    'client': 'iioen-dart-sdk',
  };

  final payload = {
    'customer': 'Phase 4 Dart SDK User',
    'email': 'phase4.dart@example.com',
    'amount': 699,
    'currency': 'ZAR',
    'card_token': 'tok_phase4_dart_demo_only',
  };

  final encrypted = await client.encrypt(
    payload,
    aad: aad,
    segment: 'payments',
    environment: 'production',
    redactPreview: true,
  );

  print('Encrypted:');
  print(encrypted);

  final verified = await client.verify(
    Map<String, dynamic>.from(encrypted['envelope'] as Map),
  );

  print('\nVerified:');
  print(verified);

  final decrypted = await client.decrypt(
    Map<String, dynamic>.from(encrypted['envelope'] as Map),
    aad: aad,
    segment: 'payments',
    environment: 'production',
  );

  print('\nDecrypted:');
  print(decrypted);

  final redacted = await client.redact(payload);

  print('\nRedacted:');
  print(redacted);

  print('\nUsage:');
  print(await client.usage());

  client.close();
}
