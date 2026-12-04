# Venus Network 0.1 — local control-plane test

This FastAPI service manages device enrolment and presence: registration,
documentation-only address allocation, heartbeat, admin listing and revocation.
It stores only SHA-256 hashes of device tokens.

**This API is not the VPN data plane.** It does not create WireGuard peers or
route packets. For the actual private device-to-device network, use the
[WireGuard server installer](wireguard/README.md).

## Local run (PowerShell)

From the repository root:

```powershell
py -m pip install -r requirements.txt
$env:VENUS_ENROLLMENT_KEY = py -c "import secrets; print(secrets.token_urlsafe(32))"
$env:VENUS_ADMIN_KEY = py -c "import secrets; print(secrets.token_urlsafe(32))"
$env:VENUS_DB_PATH = "$PWD\venus-network.sqlite3"
py -m uvicorn cloud_server.app:app --host 127.0.0.1 --port 8765
```

Keep it bound to localhost for local tests. Do not expose this early API
directly to the public internet. The WireGuard installer is separate and does
not currently consume API enrolment tokens.

See [the private network deployment guide](wireguard/README.md) for server
requirements, client profile creation and connection steps.
