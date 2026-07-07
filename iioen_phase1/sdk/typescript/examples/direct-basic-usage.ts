import { IIOENDirectClient } from "../src/index.js";

const client = new IIOENDirectClient({
  baseUrl: process.env.IIOEN_BASE_URL ?? "http://127.0.0.1:8000",
  apiKey: process.env.IIOEN_API_KEY ?? "PASTE_IIOEN_API_KEY",
  signingSecret: process.env.IIOEN_SIGNING_SECRET ?? "PASTE_IIOEN_SIGNING_SECRET"
});

const aad = {
  purpose: "phase4-typescript-direct-sdk-example",
  client: "iioen-typescript-sdk-direct"
};

const payload = {
  customer: "Direct TypeScript SDK User",
  email: "direct.typescript@example.com",
  amount: 899,
  currency: "ZAR"
};

const encrypted = await client.encrypt(payload, {
  aad,
  segment: "payments",
  environment: "production",
  redactPreview: true
});

console.log("Encrypted:");
console.log(encrypted);

const decrypted = await client.decrypt(encrypted.envelope, {
  aad,
  segment: "payments",
  environment: "production"
});

console.log("\nDecrypted:");
console.log(decrypted);

console.log("\nUsage:");
console.log(await client.usage());
