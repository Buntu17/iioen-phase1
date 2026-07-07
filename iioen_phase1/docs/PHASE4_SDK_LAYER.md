# IIOEN Phase 4 — RapidAPI-First SDK Layer

Phase 4 turns IIOEN from a working RapidAPI-ready backend into an easy developer product.

## Product philosophy

Simple on the outside.
Powerful underneath.

Developers should not manually build request bodies, RapidAPI headers, HMAC signatures, timestamps, nonces, or body hashes.

They should call:

```python
client.encrypt(data)
client.decrypt(envelope)
client.redact(data)
client.verify(envelope)
client.usage()

