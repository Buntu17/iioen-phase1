import 'dart:convert';
import 'dart:math';

import 'package:crypto/crypto.dart';

String stableJson(dynamic value) {
  if (value == null || value is num || value is bool || value is String) {
    return jsonEncode(value);
  }

  if (value is List) {
    return '[${value.map(stableJson).join(',')}]';
  }

  if (value is Map) {
    final keys = value.keys.map((key) => key.toString()).toList()..sort();

    final parts = keys.map((key) {
      return '${jsonEncode(key)}:${stableJson(value[key])}';
    });

    return '{${parts.join(',')}}';
  }

  return jsonEncode(value);
}

String sha256Hex(String input) {
  return sha256.convert(utf8.encode(input)).toString();
}

String createNonce() {
  final random = Random.secure();
  final bytes = List<int>.generate(16, (_) => random.nextInt(256));

  return bytes.map((byte) {
    return byte.toRadixString(16).padLeft(2, '0');
  }).join();
}

String createTimestamp() {
  return (DateTime.now().millisecondsSinceEpoch ~/ 1000).toString();
}

String signingMessage({
  required String method,
  required String path,
  required String timestamp,
  required String nonce,
  required String bodyHash,
}) {
  return [
    method.toUpperCase(),
    path,
    timestamp,
    nonce,
    bodyHash,
  ].join('\n');
}

String hmacSha256({
  required String signingSecret,
  required String message,
}) {
  final key = utf8.encode(signingSecret);
  final bytes = utf8.encode(message);

  return Hmac(sha256, key).convert(bytes).toString();
}

Map<String, String> signedHeaders({
  required String apiKey,
  required String signingSecret,
  required String method,
  required String path,
  required String rawBody,
}) {
  final timestamp = createTimestamp();
  final nonce = createNonce();
  final digest = sha256Hex(rawBody);

  final message = signingMessage(
    method: method,
    path: path,
    timestamp: timestamp,
    nonce: nonce,
    bodyHash: digest,
  );

  final signature = hmacSha256(
    signingSecret: signingSecret,
    message: message,
  );

  return {
    'Content-Type': 'application/json',
    'X-IIOEN-API-Key': apiKey,
    'X-IIOEN-Timestamp': timestamp,
    'X-IIOEN-Nonce': nonce,
    'X-IIOEN-Request-ID': 'req_$nonce',
    'X-IIOEN-Signature': signature,
  };
}
