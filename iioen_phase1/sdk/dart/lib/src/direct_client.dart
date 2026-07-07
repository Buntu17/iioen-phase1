import 'dart:convert';

import 'package:http/http.dart' as http;

import 'errors.dart';
import 'signing.dart';
import 'types.dart';

class IIOENDirectClient {
  final String baseUrl;
  final String apiKey;
  final String signingSecret;
  final Duration timeout;
  final http.Client _http;

  IIOENDirectClient({
    required this.baseUrl,
    required this.apiKey,
    required this.signingSecret,
    this.timeout = const Duration(seconds: 30),
    http.Client? httpClient,
  }) : _http = httpClient ?? http.Client() {
    if (baseUrl.isEmpty) {
      throw IIOENConfigError('baseUrl is required');
    }

    if (apiKey.isEmpty) {
      throw IIOENConfigError('apiKey is required');
    }

    if (signingSecret.isEmpty) {
      throw IIOENConfigError('signingSecret is required');
    }
  }

  String get _cleanBaseUrl {
    if (baseUrl.endsWith('/')) {
      return baseUrl.substring(0, baseUrl.length - 1);
    }

    return baseUrl;
  }

  Future<JsonMap> _request(
    String method,
    String path, [
    JsonMap? body,
  ]) async {
    final upperMethod = method.toUpperCase();

    final rawBody = upperMethod == 'GET'
        ? ''
        : stableJson(body ?? <String, dynamic>{});

    final headers = signedHeaders(
      apiKey: apiKey,
      signingSecret: signingSecret,
      method: upperMethod,
      path: path,
      rawBody: rawBody,
    );

    final uri = Uri.parse('$_cleanBaseUrl$path');

    late http.Response response;

    if (upperMethod == 'GET') {
      response = await _http.get(uri, headers: headers).timeout(timeout);
    } else if (upperMethod == 'POST') {
      response = await _http
          .post(
            uri,
            headers: headers,
            body: rawBody,
          )
          .timeout(timeout);
    } else {
      throw IIOENConfigError('Unsupported HTTP method: $method');
    }

    final text = response.body;

    dynamic parsed = <String, dynamic>{};

    if (text.isNotEmpty) {
      try {
        parsed = jsonDecode(text);
      } catch (_) {
        parsed = {'detail': text};
      }
    }

    if (response.statusCode >= 400) {
      final detail = parsed is Map && parsed.containsKey('detail')
          ? parsed['detail'].toString()
          : text;

      throw IIOENApiError(
        response.statusCode,
        detail,
        text,
      );
    }

    if (parsed is Map) {
      return Map<String, dynamic>.from(parsed);
    }

    return {
      'data': parsed,
    };
  }

  Future<JsonMap> encrypt(
    dynamic data, {
    JsonMap? aad,
    bool redactPreview = false,
    String segment = 'general',
    String environment = 'default',
  }) {
    return _request(
      'POST',
      '/v1/encrypt',
      {
        'data': data,
        'aad': aad,
        'redact_preview': redactPreview,
        'segment': segment,
        'environment': environment,
      },
    );
  }

  Future<JsonMap> decrypt(
    JsonMap envelope, {
    JsonMap? aad,
    String? segment,
    String? environment,
  }) {
    return _request(
      'POST',
      '/v1/decrypt',
      {
        'envelope': envelope,
        'aad': aad,
        'segment': segment,
        'environment': environment,
      },
    );
  }

  Future<JsonMap> verify(JsonMap envelope) {
    return _request(
      'POST',
      '/v1/verify',
      {
        'envelope': envelope,
      },
    );
  }

  Future<JsonMap> redact(dynamic data) {
    return _request(
      'POST',
      '/v1/redact',
      {
        'data': data,
      },
    );
  }

  Future<JsonMap> usage() {
    return _request('GET', '/v1/usage');
  }

  void close() {
    _http.close();
  }
}
