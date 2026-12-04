# Venus

Venus is a Windows desktop prototype for monitoring your network connection and managing an explicitly configured, authorised WireGuard tunnel. It is built with Python, PySide6 and psutil.

> **Important:** Venus is not a hosted VPN service. It does not provide VPN servers, accounts, subscriptions or internet access. A real WireGuard tunnel needs a server and a valid client profile that you own or are authorised to use. Venus does not bypass school, workplace or organisation network restrictions.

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

Venus does not need a Venus account or cloud backend for local monitoring. Network probes contact the configured latency target and the public test hosts shown in Diagnostics. No background speed test is included.

## Project structure

```
main.py
make.py
requirements.txt
venus/
  constants.py
  core/
    context.py
    diagnostics.py
    history.py
    monitor.py
    netservice.py
    probes.py
    session.py
    settings.py
    tasks.py
    tunnel.py
  ui/
    icons.py
    main_window.py
```

## Prototype limitations

- No cloud gateway is included or hosted by this repository.
- No user accounts, billing, device portal or multi-region network exists yet.
- WireGuard setup depends on Windows, the official WireGuard application, a valid profile and Windows permissions.
- Network metrics are estimates from local adapter counters and periodic probes; they are not a carrier-grade measurement system.
- The prototype has not undergone an independent security audit. Do not treat it as a production VPN product.
