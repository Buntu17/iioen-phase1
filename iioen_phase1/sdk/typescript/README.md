# IIOEN TypeScript SDK

TypeScript SDK for IIOEN — Intelligently Integrated Online Encrypted Network.

IIOEN is launching RapidAPI-first, so the default SDK client is the RapidAPI client.

## RapidAPI-first usage

```ts
import { IIOENClient } from "@iioen/sdk";

const client = new IIOENClient({
  baseUrl: "https://your-rapidapi-endpoint",
  rapidapiKey: process.env.RAPIDAPI_KEY!,
  rapidapiHost: "iioen-demo.p.rapidapi.com",
});

const encrypted = await client.encrypt(
  { email: "user@example.com" },
  { segment: "identity" }
);

console.log(encrypted.envelope);
