import { IIOENAPIError, IIOENConfigError } from "./errors.js";
import { signedHeaders, stableStringify } from "./signing.js";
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

export type IIOENDirectClientOptions = {
  baseUrl: string;
  apiKey: string;
  signingSecret: string;
  timeoutMs?: number;
};

export class IIOENDirectClient {
  private baseUrl: string;
  private apiKey: string;
  private signingSecret: string;
  private timeoutMs: number;

  constructor(options: IIOENDirectClientOptions) {
    if (!options.baseUrl) {
      throw new IIOENConfigError("baseUrl is required");
    }

    if (!options.apiKey) {
      throw new IIOENConfigError("apiKey is required");
    }

    if (!options.signingSecret) {
      throw new IIOENConfigError("signingSecret is required");
    }

    this.baseUrl = options.baseUrl.replace(/\/$/, "");
    this.apiKey = options.apiKey;
    this.signingSecret = options.signingSecret;
    this.timeoutMs = options.timeoutMs ?? 30000;
  }

  private async request<T>(
    method: string,
    path: string,
    body?: JsonMap
  ): Promise<T> {
    const upperMethod = method.toUpperCase();

    // For GET requests, fetch cannot send a body. So we sign the exact empty
    // body that the backend receives.
    const rawBody = upperMethod === "GET" ? "" : stableStringify(body ?? {});

    const headers = signedHeaders(
      this.apiKey,
      this.signingSecret,
      upperMethod,
      path,
      rawBody
    );

    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), this.timeoutMs);

    const init: RequestInit = {
      method: upperMethod,
      headers,
      signal: controller.signal
    };

    if (upperMethod !== "GET") {
      init.body = rawBody;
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
    return this.request<EncryptResponse>("POST", "/v1/encrypt", {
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
    return this.request<DecryptResponse<T>>("POST", "/v1/decrypt", {
      envelope,
      aad: options.aad ?? null,
      segment: options.segment ?? null,
      environment: options.environment ?? null
    });
  }

  verify(envelope: IIOENEnvelope): Promise<VerifyResponse> {
    return this.request<VerifyResponse>("POST", "/v1/verify", {
      envelope
    });
  }

  redact(data: unknown): Promise<RedactResponse> {
    return this.request<RedactResponse>("POST", "/v1/redact", {
      data
    });
  }

  usage(): Promise<UsageResponse> {
    return this.request<UsageResponse>("GET", "/v1/usage");
  }
}
