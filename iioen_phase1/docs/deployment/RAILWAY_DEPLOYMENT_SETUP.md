# IIOEN Railway Deployment Setup

## Launch mode

RapidAPI-first.

Railway will host the public HTTPS backend. RapidAPI will sit in front of the `/rapidapi/v1/...` endpoints.

## Railway services needed

Create one Railway project with:

```txt
IIOEN API service
Postgres database service
Redis database service
