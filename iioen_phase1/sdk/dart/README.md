# IIOEN Dart SDK

Dart SDK for IIOEN — Intelligently Integrated Online Encrypted Network.

IIOEN is launching RapidAPI-first, so the default SDK client is the RapidAPI client.

## RapidAPI-first usage

```dart
import 'package:iioen/iioen.dart';

final client = IIOENClient(
  baseUrl: 'https://your-rapidapi-endpoint',
  rapidApiKey: 'YOUR_RAPIDAPI_KEY',
  rapidApiHost: 'iioen-demo.p.rapidapi.com',
);

final encrypted = await client.encrypt(
  {
    'email': 'user@example.com',
  },
  segment: 'identity',
);

print(encrypted['envelope']);
