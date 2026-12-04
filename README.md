# Venus

Venus is a Windows desktop prototype for monitoring your network connection and managing an explicitly configured, authorised WireGuard tunnel. It is built with Python, PySide6 and psutil.

> **Important:** Venus is not yet a hosted VPN service. The new Venus Network 0.1 backend is a local control-plane test for device enrollment and presence; it does not route packets, create Wi-Fi, or provide internet access. Venus does not bypass school, workplace or organisation network restrictions.

## Run from source

1. Install Python 3.11 or newer.
2. Open PowerShell in this folder.
3. Install dependencies:

   ```powershell
   py -m pip install -r requirements.txt
   ```

4. Start Venus:

   ```powershell
   py main.py
   ```

You can also use the helper script:

```powershell
py make.py --run
```

## Build Venus.exe

```powershell
py make.py
```

The build script installs PySide6, psutil and PyInstaller for the current Python user, creates the app icon and packages Venus into a Windows executable. The output is copied to `Venus.exe` in the project folder.

## Prototype features

- **Live throughput:** measures upload and download byte-rate changes on the computer's network interfaces.
- **Connection checks:** measures latency using ICMP ping with a TCP fallback.
- **Jitter:** calculates average variation between recent successful latency samples.
- **Packet loss:** calculates a rolling percentage from the last 20 connection probes.
- **Network details:** displays hostname, active IPv4 adapter, local IP, default gateway and a detected DNS server (where Windows exposes it).
- **Diagnostics:** read-only DNS, latency and TCP/HTTPS reachability checks.
- **Interruption history:** records detected online/offline transitions and recent monitor samples locally.
- **Session controls:** starts and stops a monitoring session, or requests a WireGuard tunnel service using a selected profile.
- **Settings:** configurable probe interval and latency target, with local JSON persistence.
- **System tray:** optional minimise-to-tray behaviour where a tray is available.

## Venus Network 0.1 — local test backend

The `cloud_server/` folder contains a FastAPI control-plane prototype. It can create a test network record, enrol named devices, allocate documentation-only test addresses, report device presence, list devices with an admin key, and revoke devices.

Follow [cloud_server/README.md](cloud_server/README.md) to run it locally. It binds to `127.0.0.1` by default and requires locally generated enrollment/admin keys.

**Important:** this milestone is not a data plane. Assigned test addresses are not reachable; there is no WireGuard peer provisioning, virtual adapter, packet routing, Wi-Fi access point, internet sharing, or deployed cloud host yet. Do not expose this prototype publicly.

## Tunnel setup

1. Install the official WireGuard for Windows application.
2. Obtain a valid `.conf` client profile from a WireGuard server you own or are authorised to access.
3. In Venus, open **Connections**, select **WireGuard**, choose the profile and save.
4. Start the session. Windows may require administrator approval to install the WireGuard tunnel service.
5. Venus checks whether the Windows service reports as running. If it cannot confirm that state, it reports that honestly rather than displaying a secure connection.

The monitor-only provider is selected by default. A monitor-only session does **not** encrypt traffic, change your public IP or route traffic through a cloud server.

## Local data and privacy

Settings, monitoring history and the application log are stored under:

```
%APPDATA%\\Venus
```

The local network API stores its device registry in a SQLite file (by default `venus-network.sqlite3` in the server's working directory). Device tokens are stored as SHA-256 hashes. The raw token is returned only at enrolment and must be kept private. Do not commit keys, tokens or database files.

## Project structure

```
main.py
make.py
requirements.txt
cloud_server/
  app.py
  README.md
venus/
  constants.py
  core/
  ui/
```

## Limitations and safety

- The local backend is an early development prototype, not an independently audited security product.
- No production cloud gateway, billing, subscriptions or public sign-up service exists.
- A real private network still needs secure peer provisioning and a tested WireGuard data plane.
- Any eventual public deployment needs TLS, firewall review, key rotation, abuse controls, backups, monitoring and a cost review.
- Use only on devices and networks you own or are authorised to administer. Do not use Venus to evade school, workplace or organisation network rules.
