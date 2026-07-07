# IIOEN Python SDK

Python SDK for IIOEN — Intelligently Integrated Online Encrypted Network.

IIOEN is launching RapidAPI-first, so the default SDK client is the RapidAPI client.

## RapidAPI-first usage

```python
from iioen import IIOENClient

client = IIOENClient(
    base_url="https://your-rapidapi-endpoint",
    rapidapi_key="YOUR_RAPIDAPI_KEY",
    rapidapi_host="iioen-demo.p.rapidapi.com",
)

encrypted = client.encrypt(
    {"email": "user@example.com"},
    segment="identity",
)

print(encrypted["envelope"])
