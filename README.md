# Venus

Venus is a Windows desktop network monitor and authorised WireGuard client
manager, with a companion private WireGuard server installer. It is built with
Python, PySide6 and psutil.

> Venus is not a public VPN provider or Wi-Fi hotspot. The included WireGuard
> server creates a private device-to-device overlay only. It does not route
> general internet traffic, and Venus must not be used to bypass school,
> workplace or organisation network rules.

## Build the Windows app

Install Python 3.11 or newer, open PowerShell in the repository folder, and run:

```powershell
py build.py
```

The script installs any missing desktop build dependencies for the current
Python user, generates the icon, builds a single-file Windows executable and
copies it to `Venus.exe` in the repository root. No C++ compiler or administrator
rights are required for the packaging step. Windows may still ask for
administrator approval when installing or starting a WireGuard tunnel.

To run from source instead:

```powershell
py -m pip install -r requirements.txt
py main.py
```

## Venus private network

The project has two separate parts:

- `cloud_server/`: a small FastAPI control-plane test service for device
  enrolment, presence, admin listing and revocation. This is not a VPN data
  plane and does not provision WireGuard peers.
- `cloud_server/wireguard/`: an Ubuntu/Debian server installer that creates a
  real WireGuard private overlay, adds peers and produces client profiles.

Read [the WireGuard server guide](cloud_server/wireguard/README.md) before
deploying. You need a Linux host you own or are authorised to administer, a
public IP/DNS name, and an inbound UDP port. A permanently free cloud server
is not guaranteed; this repository cannot create a cloud VM or pay a provider.
A parent/guardian should help with hosting accounts and any payment.

The WireGuard clients are restricted to `10.77.0.0/24`. There is no
`0.0.0.0/0` route, NAT or internet gateway. The tunnel is for reaching the
server and other authorised devices on the private overlay. Import a generated
client profile into the official WireGuard for Windows app, then select that
profile in Venus under **Connections**.

## Wi-Fi hotspot on Windows\n\nOpen Venus **Hotspot** and choose **Open Windows Hotspot Settings**. Windows 10/11 controls the network name, password, compatible Wi-Fi adapter, and which connection is shared. In Windows, select the internet connection to share, choose Wi-Fi, and turn on Mobile hotspot. Nearby devices can then join using the credentials shown by Windows.\n\nVenus delegates hotspot operation to Windows rather than silently changing adapter or firewall settings. A compatible Wi-Fi adapter and any permissions required by Windows are still necessary. The local hotspot is separate from the remote WireGuard overlay. Use sharing only on connections and devices you are authorised to manage.\n\n## Desktop features

- Live upload/download throughput from local adapter counters.
- Latency, jitter and rolling packet-loss estimates.
- Network adapter, local IP, gateway and DNS details.
- Read-only DNS, latency and TCP/HTTPS diagnostics.
- Local interruption history and monitoring sessions.
- Explicitly configured WireGuard tunnel control.\n- Windows Mobile Hotspot integration through the native settings page.
- Settings persistence and optional system-tray behaviour.

## Local API test

Install all dependencies and start the control-plane service locally:

```powershell
py -m pip install -r requirements.txt
$env:VENUS_ENROLLMENT_KEY = py -c "import secrets; print(secrets.token_urlsafe(32))"
$env:VENUS_ADMIN_KEY = py -c "import secrets; print(secrets.token_urlsafe(32))"
py -m uvicorn cloud_server.app:app --host 127.0.0.1 --port 8765
```

The service is local-only by default. See [cloud server documentation](cloud_server/README.md).

## Tests

```powershell
py -m pip install -r requirements-dev.txt
py -m pytest -q
```

GitHub Actions also checks the Windows app/API and validates the Linux installer
script syntax.

## Security and limitations

- The project has not undergone an independent security audit.
- Keep server private keys, client profiles, enrolment keys and admin keys secret.
- Do not expose the early control-plane API directly to the public internet.
- Use only on devices and networks you own or are authorised to administer.
- Public deployment requires appropriate hosting, TLS for any public API,
  firewall review, updates, backups, monitoring and abuse controls.
