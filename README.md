# Venus

A minimalist white cloud-networking application for Windows, built with Python and PySide6.
Venus measures your real connection (throughput, latency, packet loss, interruptions) and is
architected to connect to an authorised cloud server through a tunnel provider.

## Run

    py make.py --run

## Build Venus.exe (no admin rights needed)

    py make.py

`make.py` installs PySide6, psutil and PyInstaller with `pip --user`, generates `assets/venus.ico`
from the planet logo, and produces `Venus.exe` in this folder.

## What is real

* Live download/upload: byte counters of the active network adapter.
* Latency, jitter, packet loss: ICMP ping to the monitoring target (TCP fallback if ICMP is filtered).
* Speed test: real transfers to Cloudflare's speed servers.
* Diagnostics: adapter, router, DNS, raw internet reachability, HTTPS (captive-portal / filtering detection),
  latency, and the recorded interruption log.
* Connect: verifies internet access and the selected endpoint, then starts a measured session.
  Without a tunnel profile it runs in monitor-only mode and says so; it never shows a fake "secure" state.

## Tunnels

`venus/core/tunnel.py` defines `TunnelProvider`. Two providers ship:

* Monitor only (default)
* WireGuard: drives the official WireGuard for Windows service from a `.conf` profile. Windows requires
  administrator rights to install a tunnel service, so on a locked-down PC this will report that clearly.

Add OpenVPN, IKEv2 or your own cloud agent by subclassing `TunnelProvider` and registering it in `PROVIDERS`.
Venus does not bypass school or organisation network restrictions, sign-in pages or security controls.

## Layout

    main.py                 entry point (single instance, theme, window)
    make.py                 build script
    venus/core/             settings, history, probes, monitor, session, tunnel, diagnostics
    venus/ui/               theme, icons, widgets, main window, tray
    venus/ui/pages/         overview, network, connections, diagnostics, settings, about

Data (settings, history, log) lives in `%APPDATA%\Venus`.
