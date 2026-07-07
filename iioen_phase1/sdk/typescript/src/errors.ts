export class IIOENError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "IIOENError";
  }
}

export class IIOENConfigError extends IIOENError {
  constructor(message: string) {
    super(message);
    this.name = "IIOENConfigError";
  }
}

export class IIOENAPIError extends IIOENError {
  statusCode: number;
  responseText: string;

  constructor(statusCode: number, message: string, responseText = "") {
    super(`IIOEN API error ${statusCode}: ${message}`);
    this.name = "IIOENAPIError";
    this.statusCode = statusCode;
    this.responseText = responseText;
  }
}
