"""Venus Network 0.1 control plane.

This service manages device enrollment and presence only. It does NOT route packets,
create a Wi-Fi access point, or provide internet access.
"""
from __future__ import annotations

import hashlib
import ipaddress
import os
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

from fastapi import Depends, FastAPI, Header, HTTPException, status
from pydantic import BaseModel, Field

NETWORK_ID = "venus-test"
NETWORK_CIDR = ipaddress.ip_network("10.77.0.0/24")
SERVER_ADDRESS = "10.77.0.1"
DB_PATH = Path(os.environ.get("VENUS_DB_PATH", "./venus-network.sqlite3"))
ENROLLMENT_KEY = os.environ.get("VENUS_ENROLLMENT_KEY", "")
ADMIN_KEY = os.environ.get("VENUS_ADMIN_KEY", "")

app = FastAPI(
    title="Venus Network API",
    version="0.1.0",
    description="Private device enrollment and presence for the Venus test network.",
    docs_url=None,
    redoc_url=None,
)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


@contextmanager
def database() -> Iterator[sqlite3.Connection]:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH, timeout=10)
    connection.row_factory = sqlite3.Row
    try:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS devices (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                address TEXT NOT NULL UNIQUE,
                token_hash TEXT NOT NULL,
                created_at TEXT NOT NULL,
                last_seen TEXT,
                revoked INTEGER NOT NULL DEFAULT 0
            )
        """)
        yield connection
        connection.commit()
    finally:
        connection.close()


def require_configured_keys() -> None:
    if len(ENROLLMENT_KEY) < 24 or len(ADMIN_KEY) < 24:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Server keys are not configured. Set VENUS_ENROLLMENT_KEY and VENUS_ADMIN_KEY to random values of at least 24 characters.",
        )


def require_admin(x_venus_admin_key: str = Header(default="")) -> None:
    require_configured_keys()
    if not secrets.compare_digest(x_venus_admin_key, ADMIN_KEY):
        raise HTTPException(status_code=401, detail="Invalid admin key")


def current_device(authorization: str = Header(default="")) -> sqlite3.Row:
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Device token required")
    supplied = authorization[7:].strip()
    if not supplied:
        raise HTTPException(status_code=401, detail="Device token required")
    with database() as db:
        row = db.execute(
            "SELECT * FROM devices WHERE token_hash = ? AND revoked = 0",
            (token_hash(supplied),),
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=401, detail="Unknown or revoked device token")
    return row


class EnrollRequest(BaseModel):
    name: str = Field(min_length=1, max_length=48, pattern=r"^[A-Za-z0-9 _.-]+$")


class HeartbeatRequest(BaseModel):
    status: str = Field(default="online", pattern="^online$")


def device_public(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "name": row["name"],
        "address": row["address"],
        "created_at": row["created_at"],
        "last_seen": row["last_seen"],
        "status": "online" if row["last_seen"] and
            (datetime.now(timezone.utc) - datetime.fromisoformat(row["last_seen"])).total_seconds() < 90
            else "offline",
    }


@app.get("/health")
def health() -> dict:
    return {"ok": True, "service": "Venus Network API", "version": "0.1.0"}


@app.get("/v1/network")
def network() -> dict:
    return {
        "id": NETWORK_ID,
        "name": "Venus Test Network",
        "subnet": str(NETWORK_CIDR),
        "server_address": SERVER_ADDRESS,
        "mode": "control-plane-only",
        "packet_routing": False,
        "wifi": False,
    }


@app.post("/v1/devices/register", status_code=201)
def register_device(
    request: EnrollRequest,
    x_venus_enrollment_key: str = Header(default=""),
) -> dict:
    require_configured_keys()
    if not secrets.compare_digest(x_venus_enrollment_key, ENROLLMENT_KEY):
        raise HTTPException(status_code=403, detail="Invalid enrollment key")

    with database() as db:
        rows = db.execute("SELECT address FROM devices").fetchall()
        used = {row["address"] for row in rows}
        address = next(
            (str(candidate) for candidate in NETWORK_CIDR.hosts()
             if candidate not in {ipaddress.ip_address(SERVER_ADDRESS)} and str(candidate) not in used),
            None,
        )
        if address is None:
            raise HTTPException(status_code=409, detail="Test network is full")

        device_id = secrets.token_hex(8)
        device_token = secrets.token_urlsafe(32)
        created = utc_now()
        db.execute(
            """INSERT INTO devices (id, name, address, token_hash, created_at, last_seen)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (device_id, request.name.strip(), address, token_hash(device_token), created, created),
        )
        return {
            "device": {
                "id": device_id,
                "name": request.name.strip(),
                "address": address,
                "created_at": created,
                "status": "online",
            },
            "device_token": device_token,
            "warning": "Save this token securely. It is shown only once. This is registration, not a routed VPN connection.",
        }


@app.get("/v1/devices")
def list_devices(_: None = Depends(require_admin)) -> dict:
    with database() as db:
        rows = db.execute(
            "SELECT id, name, address, created_at, last_seen FROM devices WHERE revoked = 0 ORDER BY created_at"
        ).fetchall()
    return {"devices": [device_public(row) for row in rows]}


@app.get("/v1/devices/me")
def my_device(device: sqlite3.Row = Depends(current_device)) -> dict:
    with database() as db:
        db.execute("UPDATE devices SET last_seen = ? WHERE id = ?", (utc_now(), device["id"]))
    return {"device": device_public({**dict(device), "last_seen": utc_now()})}


@app.post("/v1/devices/heartbeat")
def heartbeat(
    request: HeartbeatRequest,
    device: sqlite3.Row = Depends(current_device),
) -> dict:
    seen = utc_now()
    with database() as db:
        db.execute("UPDATE devices SET last_seen = ? WHERE id = ?", (seen, device["id"]))
    return {"ok": True, "device_id": device["id"], "last_seen": seen}


@app.delete("/v1/devices/{device_id}")
def revoke_device(device_id: str, _: None = Depends(require_admin)) -> dict:
    with database() as db:
        result = db.execute(
            "UPDATE devices SET revoked = 1 WHERE id = ? AND revoked = 0",
            (device_id,),
        )
        if result.rowcount == 0:
            raise HTTPException(status_code=404, detail="Active device not found")
    return {"ok": True, "revoked_device_id": device_id}
