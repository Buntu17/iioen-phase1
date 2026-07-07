import { createHash, createHmac, randomBytes } from "node:crypto";

export function stableStringify(value: unknown): string {
  if (value === null || typeof value !== "object") {
    return JSON.stringify(value);
  }

  if (Array.isArray(value)) {
    return `[${value.map(stableStringify).join(",")}]`;
  }

  const record = value as Record<string, unknown>;
  const keys = Object.keys(record).sort();

  return `{${keys
    .map((key) => `${JSON.stringify(key)}:${stableStringify(record[key])}`)
    .join(",")}}`;
}

export function sha256Hex(input: string): string {
  return createHash("sha256").update(input).digest("hex");
}

export function createNonce(): string {
  return randomBytes(16).toString("hex");
}

export function createTimestamp(): string {
  return Math.floor(Date.now() / 1000).toString();
}

export function signingMessage(
  method: string,
  path: string,
  timestamp: string,
  nonce: string,
  bodyHash: string
): string {
  return [method.toUpperCase(), path, timestamp, nonce, bodyHash].join("\n");
}

export function hmacSha256(signingSecret: string, message: string): string {
  return createHmac("sha256", signingSecret).update(message).digest("hex");
}

export function signedHeaders(
  apiKey: string,
  signingSecret: string,
  method: string,
  path: string,
  rawBody: string
): Record<string, string> {
  const timestamp = createTimestamp();
  const nonce = createNonce();
  const digest = sha256Hex(rawBody);

  const message = signingMessage(method, path, timestamp, nonce, digest);
  const signature = hmacSha256(signingSecret, message);

  return {
    "Content-Type": "application/json",
    "X-IIOEN-API-Key": apiKey,
    "X-IIOEN-Timestamp": timestamp,
    "X-IIOEN-Nonce": nonce,
    "X-IIOEN-Request-ID": `req_${nonce}`,
    "X-IIOEN-Signature": signature
  };
}
