import { IIOENAPIError, IIOENConfigError } from "./errors.js";
import type {
  DecryptOptions,
  DecryptResponse,
  EncryptOptions,
  EncryptResponse,
  IIOENEnvelope,
  JsonMap,
  RedactResponse,
  UsageResponse,
  VerifyResponse
} from "./types.js";

export type IIOENRapidAPIClientOptions = {
  baseUrl: string;
  rapidapiKey?: string;
  rapidapiHost?: string;
  timeoutMs?: number;

  // Local development only. RapidAPI normally injects these provider-side headers.
  devProxySecret?: string;
  devUser?: string;
};

export class IIOENRapidAPIClient {
  private baseUrl: string;
  private rapidapiKey?: string;
  private rapidapiHost?: string;
  private timeoutMs: number;
  private devProxySecret?: string;
  private devUser?: string;

  constructor(options: IIOENRapidAPIClientOptions) {
    if (!options.baseUrl) {
      throw new IIOENConfigError("baseUrl is required");
    }

    this.baseUrl = options.baseUrl.replace(/\/$/, "");
    this.rapidapiKey = options.rapidapiKey;
    this.rapidapiHost = options.rapidapiHost;
    this.timeoutMs = options.timeoutMs ?? 30000;
    this.devProxySecret = options.devProxySecret;
    this.devUser = options.devUser;
  }

  private headers(): Record<string, string> {
    const headers: Record<string, string> = {
      "Content-Type": "application/json"
    };

    if (this.rapidapiKey) {
      headers["X-RapidAPI-Key"] = this.rapidapiKey;
    }

    if (this.rapidapiHost) {
      headers["X-RapidAPI-Host"] = this.rapidapiHost;
    }

    if (this.devProxySecret) {
      headers["X-RapidAPI-Proxy-Secret"] = this.devProxySecret;
    }

    if (this.devUser) {
      headers["X-RapidAPI-User"] = this.devUser;
    }

    return headers;
  }

  private async request<T>(
    method: string,
    path: string,
    body?: JsonMap
  ): Promise<T> {
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), this.timeoutMs);

    const init: RequestInit = {
      method,
      headers: this.headers(),
      signal: controller.signal
    };

    if (body !== undefined && method.toUpperCase() !== "GET") {
      init.body = JSON.stringify(body);
    }

    try {
      const response = await fetch(`${this.baseUrl}${path}`, init);
      const text = await response.text();

      let parsed: unknown = {};
      try {
        parsed = text ? JSON.parse(text) : {};
      } catch {
        parsed = { detail: text };
      }

      if (!response.ok) {
        const detail =
          typeof parsed === "object" &&
          parsed !== null &&
          "detail" in parsed
            ? String((parsed as { detail: unknown }).detail)
            : text;

        throw new IIOENAPIError(response.status, detail, text);
      }

      return parsed as T;
    } finally {
      clearTimeout(timeout);
    }
  }

  encrypt(data: unknown, options: EncryptOptions = {}): Promise<EncryptResponse> {
    return this.request<EncryptResponse>("POST", "/rapidapi/v1/encrypt", {
      data,
      aad: options.aad ?? null,
      redact_preview: options.redactPreview ?? false,
      segment: options.segment ?? "general",
      environment: options.environment ?? "default"
    });
  }

  decrypt<T = unknown>(
    envelope: IIOENEnvelope,
    options: DecryptOptions = {}
  ): Promise<DecryptResponse<T>> {
    return this.request<DecryptResponse<T>>("POST", "/rapidapi/v1/decrypt", {
      envelope,
      aad: options.aad ?? null,
      segment: options.segment ?? null,
      environment: options.environment ?? null
    });
  }

  verify(envelope: IIOENEnvelope): Promise<VerifyResponse> {
    return this.request<VerifyResponse>("POST", "/rapidapi/v1/verify", {
      envelope
    });
  }

  redact(data: unknown): Promise<RedactResponse> {
    return this.request<RedactResponse>("POST", "/rapidapi/v1/redact", {
      data
    });
  }

  usage(): Promise<UsageResponse> {
    return this.request<UsageResponse>("GET", "/rapidapi/v1/usage");
  }
}
