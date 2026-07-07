import assert from "node:assert/strict";

import {
  hmacSha256,
  sha256Hex,
  signingMessage,
  stableStringify
} from "../src/signing.js";

function testStableJsonIsStable() {
  const left = {
    b: 2,
    a: 1
  };

  const right = {
    a: 1,
    b: 2
  };

  assert.equal(stableStringify(left), stableStringify(right));
}

function testSignatureIsStableForSameMessage() {
  const body = stableStringify({
    data: {
      email: "phase4@example.com"
    }
  });

  const digest = sha256Hex(body);

  const message = signingMessage(
    "POST",
    "/v1/encrypt",
    "1780000000",
    "abc123",
    digest
  );

  const first = hmacSha256("secret", message);
  const second = hmacSha256("secret", message);

  assert.equal(first, second);
}

function testSignatureChangesWhenBodyChanges() {
  const firstBody = stableStringify({
    data: {
      email: "first@example.com"
    }
  });

  const secondBody = stableStringify({
    data: {
      email: "second@example.com"
    }
  });

  const firstMessage = signingMessage(
    "POST",
    "/v1/encrypt",
    "1780000000",
    "abc123",
    sha256Hex(firstBody)
  );

  const secondMessage = signingMessage(
    "POST",
    "/v1/encrypt",
    "1780000000",
    "abc123",
    sha256Hex(secondBody)
  );

  assert.notEqual(
    hmacSha256("secret", firstMessage),
    hmacSha256("secret", secondMessage)
  );
}

testStableJsonIsStable();
testSignatureIsStableForSameMessage();
testSignatureChangesWhenBodyChanges();

console.log("Phase 4 TypeScript SDK signing tests passed.");
