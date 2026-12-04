# Venus Cloud 0.1 — Venus-Test

This folder contains the first server-side component for Venus. It is a small
FastAPI **control-plane prototype**, not a working VPN gateway and not a Wi-Fi
access point.

## What it does

- Exposes `GET /health` for a basic process-health check.
- Exposes `GET /v1/network` describing the `Venus-Test` network.
- Reports `waiting_for_gateway` until an endpoint is configured.
- Never returns private keys, client credentials, or personal device data.

## Run locally

Requires Python 3.11+.

```powershell
cd cloud
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
py -m uvicorn app:app --host 127.0.0.1 --port 8080
```

Open `http://127.0.0.1:8080/health` and
`http://127.0.0.1:8080/v1/network`.

## Optional configuration

Set `VENUS_NETWORK_NAME`, `VENUS_PUBLIC_ENDPOINT`, and `VENUS_VPN_PORT`
as environment variables. Setting an endpoint only changes the API's
description; it does **not** deploy or verify a WireGuard gateway.

## Important limitations

- No actual Wi-Fi radio or SSID is created by a cloud server.
- No WireGuard server is included or deployed by this API.
- No client profiles, private keys, accounts, billing, or traffic routing are
  implemented.
- Do not expose this prototype publicly as a VPN service. Authentication,
  authorization, rate limiting, operational monitoring, and a security review
  are required before public deployment.
- Only use a future VPN connection on networks and devices you own or are
  authorised to use. It must not be used to bypass school, workplace, or
  other network rules.
- A cloud host and bandwidth may cost money; free-tier availability and
  suitability are not guaranteed. Get a parent/guardian involved before
  creating hosting accounts or entering payment details.
