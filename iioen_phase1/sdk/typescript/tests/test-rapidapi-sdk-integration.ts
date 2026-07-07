import assert from "node:assert/strict";

import { IIOENAPIError, IIOENClient } from "../src/index.js";

const client = new IIOENClient({
  baseUrl: process.env.IIOEN_BASE_URL ?? "http://127.0.0.1:8000",
  rapidapiKey: process.env.RAPIDAPI_KEY ?? "local-dev-rapidapi-key",
  rapidapiHost: process.env.RAPIDAPI_HOST ?? "iioen-demo.p.rapidapi.com",

  // Local dev only. RapidAPI normally injects these provider-side headers.
  devProxySecret:
    process.env.RAPIDAPI_PROXY_SECRET ?? "iioen_dev_rapidapi_proxy_secret",
  devUser: process.env.RAPIDAPI_USER ?? "phase4-typescript-sdk-test-user"
});

const aad = {
  purpose: "phase4-typescript-sdk-test",
  client: "iioen-typescript-sdk"
};

const payload = {
  customer: "Phase 4 TypeScript Integration User",
  email: "phase4.typescript.integration@example.com",
  amount: 399,
  currency: "ZAR",
  card_token: "tok_phase4_typescript_integration_demo"
};

console.log("Phase 4 TypeScript SDK test 1: usage...");
const usage = await client.usage();
console.log(usage);

assert.ok(["free", "starter", "pro", "business", "enterprise"].includes(usage.plan_name));

console.log("\nPhase 4 TypeScript SDK test 2: encrypt...");
const encrypted = await client.encrypt(payload, {
  aad,
  segment: "payments",
  environment: "production",
  redactPreview: true
});

console.log(encrypted);

assert.ok(encrypted.envelope);
assert.equal(encrypted.envelope.segment, "payments");
assert.ok(encrypted.redacted_preview);

console.log("\nPhase 4 TypeScript SDK test 3: verify...");
const verified = await client.verify(encrypted.envelope);
console.log(verified);

assert.equal(verified.valid_shape, true);
assert.equal(verified.segment, "payments");

console.log("\nPhase 4 TypeScript SDK test 4: decrypt...");
const decrypted = await client.decrypt<typeof payload>(encrypted.envelope, {
  aad,
  segment: "payments",
  environment: "production"
});

console.log(decrypted);

assert.equal(decrypted.data.customer, payload.customer);
assert.equal(decrypted.data.amount, payload.amount);

console.log("\nPhase 4 TypeScript SDK test 5: redact...");
const redacted = await client.redact(payload);
console.log(redacted);

assert.equal(redacted.policy, "IIOEN_REDACT_BASIC_V1");

console.log("\nPhase 4 TypeScript SDK test 6: wrong segment should fail...");
try {
  await client.decrypt(encrypted.envelope, {
    aad,
    segment: "support",
    environment: "production"
  });

  throw new Error("Wrong segment decrypt should have failed.");
} catch (caught: unknown) {
  if (caught instanceof IIOENAPIError) {
    console.log("Blocked as expected:");
    console.log(caught.message);
  } else {
    throw caught;
  }
}

console.log("\nExpected result:");
console.log("TypeScript SDK usage works.");
console.log("TypeScript SDK encrypt works.");
console.log("TypeScript SDK verify works.");
console.log("TypeScript SDK decrypt works.");
console.log("TypeScript SDK redact works.");
console.log("TypeScript SDK wrong segment decrypt is blocked.");
console.log("Phase 4 RapidAPI-first TypeScript SDK works.");
