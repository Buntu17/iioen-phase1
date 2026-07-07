import { IIOENClient } from "../src/index.js";

const client = new IIOENClient({
  baseUrl: process.env.IIOEN_BASE_URL ?? "http://127.0.0.1:8000",
  rapidapiKey: process.env.RAPIDAPI_KEY ?? "local-dev-rapidapi-key",
  rapidapiHost: process.env.RAPIDAPI_HOST ?? "iioen-demo.p.rapidapi.com",

  // Local dev only. RapidAPI normally injects these provider-side headers.
  devProxySecret:
    process.env.RAPIDAPI_PROXY_SECRET ?? "iioen_dev_rapidapi_proxy_secret",
  devUser: process.env.RAPIDAPI_USER ?? "phase4-typescript-sdk-example-user"
});

const aad = {
  purpose: "phase4-typescript-sdk-example",
  client: "iioen-typescript-sdk"
};

const payload = {
  customer: "Phase 4 TypeScript SDK User",
  email: "phase4.typescript@example.com",
  amount: 599,
  currency: "ZAR",
  card_token: "tok_phase4_typescript_demo_only"
};

const encrypted = await client.encrypt(payload, {
  aad,
  segment: "payments",
  environment: "production",
  redactPreview: true
});

console.log("Encrypted:");
console.log(encrypted);

const verified = await client.verify(encrypted.envelope);

console.log("\nVerified:");
console.log(verified);

const decrypted = await client.decrypt(encrypted.envelope, {
  aad,
  segment: "payments",
  environment: "production"
});

console.log("\nDecrypted:");
console.log(decrypted);

const redacted = await client.redact(payload);

console.log("\nRedacted:");
console.log(redacted);

console.log("\nUsage:");
console.log(await client.usage());
