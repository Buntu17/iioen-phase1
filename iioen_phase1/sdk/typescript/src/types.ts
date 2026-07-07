export type JsonMap = Record<string, unknown>;

export type IIOENEnvelope = {
  iioen?: string;
  alg?: string;
  kid?: string;
  nonce?: string;
  ciphertext?: string;
  aad_sha256?: string;
  created_at?: string;
  segment?: string;
  segment_policy?: string;
  environment?: string;
};

export type EncryptOptions = {
  aad?: JsonMap | null;
  redactPreview?: boolean;
  segment?: string;
  environment?: string;
};

export type DecryptOptions = {
  aad?: JsonMap | null;
  segment?: string | null;
  environment?: string | null;
};

export type EncryptResponse = {
  envelope: IIOENEnvelope;
  redacted_preview?: JsonMap | null;
};

export type DecryptResponse<T = unknown> = {
  data: T;
};

export type VerifyResponse = {
  valid_shape: boolean;
  alg?: string | null;
  kid?: string | null;
  segment?: string | null;
  segment_policy?: string | null;
};

export type RedactResponse = {
  redacted: unknown;
  policy: string;
  note: string;
};

export type UsageResponse = {
  tenant_id: number;
  company_name: string;
  plan_name: string;
  subscription_status: string;
  requests_used: number;
  monthly_request_limit: number;
  requests_remaining: number;
  rate_limit_per_minute: number;
  billing_period_start?: string | null;
  billing_period_end?: string | null;
};
