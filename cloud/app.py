"""Venus Cloud control-plane prototype.

This is a read-only discovery API for the Venus-Test network. It does not
create a Wi-Fi radio, provide internet access, or start a WireGuard tunnel.
"""
from __future__ import annotations

import os
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(
    title="Venus Cloud",
    version="0.1.0",
    description="Read-only prototype API for the Venus-Test private network.",
)

NETWORK_NAME = os.getenv("VENUS_NETWORK_NAME", "Venus-Test")
PUBLIC_ENDPOINT = os.getenv("VENUS_PUBLIC_ENDPOINT", "").strip()
VPN_PORT = int(os.getenv("VENUS_VPN_PORT", "51820"))


class NetworkInfo(BaseModel):
    name: str
    kind: str
    state: str
    endpoint: str | None
    port: int
    message: str


@app.get("/health")
def health() -> dict[str, str]:
    """Basic process health; this does not imply VPN availability."""
    return {"status": "ok", "service": "venus-cloud", "version": "0.1.0"}


@app.get("/v1/network", response_model=NetworkInfo)
def network_info() -> NetworkInfo:
    """Describe the test network without exposing keys or user data."""
    configured = bool(PUBLIC_ENDPOINT)
    return NetworkInfo(
        name=NETWORK_NAME,
        kind="wireguard-vpn",
        state="gateway_configured" if configured else "waiting_for_gateway",
        endpoint=PUBLIC_ENDPOINT or None,
        port=VPN_PORT,
        message=(
            "A gateway endpoint is configured. A working tunnel still requires "
            "a separately provisioned and secured WireGuard server."
            if configured
            else "API test network only. No cloud VPN gateway is deployed yet."
        ),
    )
