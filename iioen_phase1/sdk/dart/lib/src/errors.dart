class IIOENError implements Exception {
  final String message;

  IIOENError(this.message);

  @override
  String toString() => 'IIOENError: $message';
}

class IIOENConfigError extends IIOENError {
  IIOENConfigError(super.message);
}

class IIOENApiError extends IIOENError {
  final int statusCode;
  final String responseText;

  IIOENApiError(
    this.statusCode,
    String message, [
    this.responseText = '',
  ]) : super(message);

  @override
  String toString() => 'IIOENApiError($statusCode): $message';
}
