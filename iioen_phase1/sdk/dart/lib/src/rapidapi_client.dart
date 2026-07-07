import 'dart:convert';

import 'package:http/http.dart' as http;

import 'errors.dart';
import 'types.dart';

class IIOENRapidAPIClient {
  final String baseUrl;
  final String? rapidApiKey;
  final String? rapidApiHost;
  final Duration timeout;

  /// Local development only. RapidAPI normally injects this provider-side header.
  final String? devProxySecret;

  /// Local development only. RapidAPI normally injects this provider-side user header.
  final String? devUser;

  final http.Client _http;

  IIOENRapidAPIClient({
    required this.baseUrl,
    this.rapidApiKey,
    this.rapidApiHost,
    this.timeout = const Duration(seconds: 30),
    this.devProxySecret,
    this.devUser,
    http.Client? httpClient,
  }) : _http = httpClient ?? http.Client() {
    if (baseUrl.isEmpty) {
      throw IIOENConfigError('baseUrl is required');
    }
  }

  String get _cleanBaseUrl {
    if (baseUrl.endsWith('/')) {
      return baseUrl.substring(0, baseUrl.length - 1);
    }

    return baseUrl;
  }

  Map<String, String> _headers() {
    final headers = <String, String>{
      'Content-Type': 'application/json',
    };

    if (rapidApiKey != null && rapidApiKey!.isNotEmpty) {
      headers['X-RapidAPI-Key'] = rapidApiKey!;
    }

    if (rapidApiHost != null && rapidApiHost!.isNotEmpty) {
      headers['X-RapidAPI-Host'] = rapidApiHost!;
    }

    if (devProxySecret != null && devProxySecret!.isNotEmpty) {
      headers['X-RapidAPI-Proxy-Secret'] = devProxySecret!;
    }

    if (devUser != null && devUser!.isNotEmpty) {
      headers['X-RapidAPI-User'] = devUser!;
    }

    return headers;
  }

  Future<JsonMap> _request(
    String method,
    String path, [
    JsonMap? body,
  ]) async {
    final uri = Uri.parse('$_cleanBaseUrl$path');
    final upperMethod = method.toUpperCase();

    late http.Response response;

    if (upperMethod == 'GET') {
      response = await _http.get(uri, headers: _headers()).timeout(timeout);
    } else if (upperMethod == 'POST') {
      response = await _http
          .post(
            uri,
            headers: _headers(),
            body: jsonEncode(body ?? <String, dynamic>{}),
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
      '/rapidapi/v1/encrypt',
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
      '/rapidapi/v1/decrypt',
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
      '/rapidapi/v1/verify',
      {
        'envelope': envelope,
      },
    );
  }

  Future<JsonMap> redact(dynamic data) {
    return _request(
      'POST',
      '/rapidapi/v1/redact',
      {
        'data': data,
      },
    );
  }

  Future<JsonMap> usage() {
    return _request('GET', '/rapidapi/v1/usage');
  }

  void close() {
    _http.close();
  }
}

/// RapidAPI-first launch default.
typedef IIOENClient = IIOENRapidAPIClient;
