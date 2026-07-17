from __future__ import annotations

import json
import time
import secrets
import hashlib

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from pydantic import BaseModel, EmailStr

from constants import APP_VERSION

app = FastAPI(docs_url=None, redoc_url=None)

FAKE_RATE_LIMITER: dict[str, list[float]] = {}
FAKE_LICENSES: dict[str, dict] = {}
FAKE_TRIALS: set[str] = set()
FAKE_CHECKOUT_SESSIONS: dict[str, dict] = {}


class ActivationRequest(BaseModel):
    license_key: str
    email: str
    hardware_id: str
    machine_name: str = ""
    os_info: str = ""
    app_version: str = APP_VERSION
    activation_time: int = 0


class HeartbeatRequest(BaseModel):
    license_key: str
    hardware_id: str
    app_version: str = APP_VERSION
    timestamp: int = 0


class DeactivationRequest(BaseModel):
    license_key: str
    hardware_id: str


class TamperReport(BaseModel):
    hardware_id: str
    reason: str
    timestamp: int = 0


class TrialStartRequest(BaseModel):
    email: str
    hardware_id: str
    app_version: str = APP_VERSION


class CheckoutRequest(BaseModel):
    tier: str
    billing: str
    email: str


class AnalyticsEvent(BaseModel):
    event: str
    anon_id: str
    properties: dict = {}
    version: str = APP_VERSION
    timestamp: int = 0


def _rate_limit(ip: str, endpoint: str, max_hits: int = 5, window: int = 3600) -> bool:
    key = f"{endpoint}:{ip}"
    now = time.time()
    if key not in FAKE_RATE_LIMITER:
        FAKE_RATE_LIMITER[key] = []
    FAKE_RATE_LIMITER[key] = [t for t in FAKE_RATE_LIMITER[key] if now - t < window]
    if len(FAKE_RATE_LIMITER[key]) >= max_hits:
        return False
    FAKE_RATE_LIMITER[key].append(now)
    return True


@app.post("/v1/license/activate")
async def activate(request: Request, data: ActivationRequest):
    ip = request.client.host if request.client else "unknown"
    if not _rate_limit(ip, "activate", 5, 3600):
        raise HTTPException(429, "Too many attempts. Try again in an hour.")

    key = data.license_key
    if key.startswith("FORGE-"):
        cloak_license = f"CLOAK-{secrets.token_hex(4).upper()}-{secrets.token_hex(4).upper()}-{secrets.token_hex(4).upper()}"
        license_data = {
            "license_key": key,
            "tier": "pro",
            "email": data.email,
            "expiry": int(time.time()) + 365 * 86400,
            "seats": 2,
            "status": "ACTIVE",
            "devices_used": 1,
            "devices_allowed": 2,
            "issued_at": int(time.time()),
            "hardware_id": data.hardware_id,
            "cloak_license": cloak_license,
        }
        FAKE_LICENSES[key] = {"devices": [data.hardware_id], "data": license_data}

        return {
            "license_token": json.dumps(license_data, separators=(",", ":")),
            "tier": "pro",
            "expiry": license_data["expiry"],
            "seats": 2,
            "devices_used": 1,
            "devices_allowed": 2,
            "cloak_license": cloak_license,
        }

    raise HTTPException(403, {"error": "INVALID_KEY"})


@app.post("/v1/license/heartbeat")
async def heartbeat(data: HeartbeatRequest):
    key = data.license_key
    if key in FAKE_LICENSES and FAKE_LICENSES[key]["data"]["status"] == "BANNED":
        return {"status": "REVOKED"}
    return {"status": "VALID", "expiry": int(time.time()) + 365 * 86400}


@app.post("/v1/license/deactivate")
async def deactivate(data: DeactivationRequest):
    key = data.license_key
    if key in FAKE_LICENSES:
        FAKE_LICENSES[key]["devices"] = [
            d for d in FAKE_LICENSES[key]["devices"] if d != data.hardware_id
        ]
    return {"status": "DEACTIVATED"}


@app.post("/v1/tamper")
async def report_tamper(data: TamperReport):
    return {"status": "logged"}


@app.post("/v1/trial/start")
async def start_trial(data: TrialStartRequest):
    if data.hardware_id in FAKE_TRIALS:
        raise HTTPException(409, {"error": "Trial already used on this machine."})
    FAKE_TRIALS.add(data.hardware_id)
    return {
        "status": "TRIAL_STARTED",
        "expiry": int(time.time()) + 7 * 86400,
        "trial_token": secrets.token_hex(16),
    }


@app.post("/v1/billing/checkout")
async def create_checkout(data: CheckoutRequest):
    session_id = secrets.token_hex(12)
    FAKE_CHECKOUT_SESSIONS[session_id] = {
        "status": "PENDING",
        "tier": data.tier,
        "email": data.email,
        "created": int(time.time()),
    }
    return {
        "checkout_url": f"https://{APP_DOMAIN}.com/checkout/{session_id}",
        "session_id": session_id,
    }


@app.get("/v1/billing/status/{session_id}")
async def checkout_status(session_id: str):
    session = FAKE_CHECKOUT_SESSIONS.get(session_id)
    if not session:
        raise HTTPException(404)
    elapsed = time.time() - session["created"]
    if elapsed > 10:
        session["status"] = "PAID"
        license_key = f"FORGE-{secrets.token_hex(2).upper()}-{secrets.token_hex(2).upper()}-{secrets.token_hex(2).upper()}-{secrets.token_hex(2).upper()}-{secrets.token_hex(2).upper()}"
        session["license_key"] = license_key
    return session


@app.post("/v1/analytics/event")
async def analytics_event(data: AnalyticsEvent):
    return {"status": "logged"}


@app.get("/health")
async def health():
    return {"status": "OK", "version": APP_VERSION}