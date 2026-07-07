import 'package:iioen/iioen.dart';

Future<void> main() async {
  final client = IIOENDirectClient(
    baseUrl: const String.fromEnvironment(
      'IIOEN_BASE_URL',
      defaultValue: 'http://127.0.0.1:8000',
    ),
    apiKey: const String.fromEnvironment(
      'IIOEN_API_KEY',
      defaultValue: 'PASTE_IIOEN_API_KEY',
    ),
    signingSecret: const String.fromEnvironment(
      'IIOEN_SIGNING_SECRET',
      defaultValue: 'PASTE_IIOEN_SIGNING_SECRET',
    ),
  );

  final aad = {
    'purpose': 'phase4-dart-direct-sdk-example',
    'client': 'iioen-dart-sdk-direct',
  };

  final payload = {
    'customer': 'Direct Dart SDK User',
    'email': 'direct.dart@example.com',
    'amount': 999,
    'currency': 'ZAR',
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

  final decrypted = await client.decrypt(
    Map<String, dynamic>.from(encrypted['envelope'] as Map),
    aad: aad,
    segment: 'payments',
    environment: 'production',
  );

  print('\nDecrypted:');
  print(decrypted);

  print('\nUsage:');
  print(await client.usage());

  client.close();
}
