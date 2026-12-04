# Venus Network 0.1 — local test server

This is the first backend for the Venus private test network. It provides a small
control plane for enrolling devices, assigning test addresses, checking presence,
listing devices, and revoking a device.

## Important limitation

**This is not yet a working VPN or Wi-Fi network.** The API assigns addresses from
the documentation subnet `10.77.0.0/24), but it does not create a network adapter,
route packets, forward internet traffic, or establish WireGuard peers. Those are
a later networking milestone. Do not treat the assigned addresses as reachable.

The server binds to `127.0.0.1` by default. Keep this first test local; do not
expose it to the public internet.

## Requirements

Python 3.11+.

Install dependencies from the repository root:

```powershell
py -m pip install -r requirements.txt
```

## Start the server (PowerShell)

Create fresh local test keys. Do not publish these values or commit them:

```powershell
$env:VENUS_ENROLLMENT_KEY = py -c "import secrets; print(secrets.token_urlsafe(32))"
$env:VENUS_ADMIN_KEY = py -c "import secrets; print(secrets.token_urlsafe(32))"
$env:VENUS_DB_PATH = "$PWD\venus-network.sqlite3"
py -m uvicorn cloud_server.app:app --host 127.0.0.1 --port 8765
```

Leave that PowerShell window open while testing. The server is running locally,
not in the cloud. The SQLite database is created on first use.

Check the health endpoint in a second PowerShell window:

```powershell
Invoke-RestMethod http://127.0.0.1:8765/health
Invoke-RestMethod http://127.0.0.1:8765/v1/network
```

## Register a test device

Use the enrollment key from the server window (PowerShell environment variables
are scoped to that window, so copy its value into the second window):

```powershell
$enrol = "PASTE_THE_LOCAL_ENROLLMENT_KEY"
$body = @{ name = "My Windows PC" } | ConvertTo-Json
$device = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8765/v1/devices/register -Headers @{ "X-Venus-Enrollment-Key" = $enrol } -ContentType "application/json" -Body $body
$device
```

The response contains a one-time device token. Store it privately; anyone holding
it can act as that enrolled device. Never paste it into GitHub or a public chat.

Check in as the device:

```powershell
$token = $device.device_token
Invoke-RestMethod http://127.0.0.1:8765/v1/devices/me -Headers @{ Authorization = "Bearer $token" }
```

List enrolled devices using the admin key:

```powershell
$admin = "PASTE_THE_LOCAL_ADMIN_KEY"
Invoke-RestMethod http://127.0.0.1:8765/v1/devices -Headers @{ "X-Venus-Admin-Key" = $admin }
```

## Next milestone

Add a proper WireGuard data plane: locally generated device keys, server peer
configuration, authenticated provisioning, and verified tunnel tests. Private
keys must remain on the device. Only deploy to a cloud host after reviewing
firewall rules, TLS, key rotation, abuse controls, backups, and hosting costs.
