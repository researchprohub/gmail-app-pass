from __future__ import annotations

import re

EMAIL_RE = re.compile(r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$")

# Base32 TOTP secrets: A-Z and 2-7, typically 16/32/64 chars (Google uses 32+).
_TOTP_RE = re.compile(r"^[A-Z2-7]{16,64}$")

# Proxy: scheme://host:port or host:port (has a dot or colon separator, no @email).
_PROXY_RE = re.compile(r"^(?:\w+://)?[\w.\-]+:\d{2,5}(?:/.*)?$")


def _looks_like_totp(value: str) -> bool:
    v = value.strip().upper().replace(" ", "")
    return bool(_TOTP_RE.match(v)) and not _looks_like_proxy(value)


def _looks_like_proxy(value: str) -> bool:
    v = value.strip()
    if "@" in v:
        return False
    return bool(_PROXY_RE.match(v)) or (":" in v and ("." in v or v.startswith("socks") or v.startswith("http")))


def parse_account_fields(parts: list[str]) -> dict:
    """Smart field detection for arbitrary account-list formats.

    Conventions:
      - field[0] is always the main email (validated by caller)
      - field[1] is the password (no reliable shape, so position-based)
      - every field after that is metadata, classified by SHAPE:
            * another email  -> recovery email
            * base32 [A-Z2-7]{16,64} -> TOTP / 2FA secret
            * host:port / scheme://host:port -> proxy
            * anything else -> recovery email fallback (or ignored if dup)

    This accepts any mix: with/without 2fa, recovery, proxy, in any order.
    """
    email = parts[0].strip() if len(parts) > 0 else ""
    password = parts[1].strip() if len(parts) > 1 else ""
    proxy = None
    totp = None
    recovery = None

    for raw in parts[2:]:
        val = raw.strip()
        if not val:
            continue
        if _looks_like_totp(val):
            totp = val
        elif _looks_like_proxy(val):
            proxy = val
        elif EMAIL_RE.match(val):
            # a second email is the recovery address
            if recovery is None:
                recovery = val
        else:
            # ambiguous token: treat as recovery if none yet, else totp
            if recovery is None:
                recovery = val
            elif totp is None:
                totp = val

    return {
        "email": email,
        "password": password,
        "proxy": proxy,
        "totp_secret": totp,
        "recovery_email": recovery,
    }


def _split_fields(line: str) -> list[str]:
    """Split a line into fields, keeping a proxy's scheme://host:port intact.

    email:password:proxy   -> [email, password, proxy]
    email:password:scheme://host:port:2fa -> [email, password, scheme://host:port, 2fa]
    """
    # protect scheme://host:port tokens from the ':' split
    protected = []

    def _protect(match: re.Match) -> str:
        protected.append(match.group(0))
        return f"\x00{len(protected) - 1}\x00"

    line = re.sub(r"\w+://[^\s:]+:\d{2,5}(?:/[^\s]*)?", _protect, line)
    # also protect bare host:port proxies (host has a dot)
    line = re.sub(r"[\w.\-]+\.\w+:\d{2,5}(?:/[^\s]*)?", _protect, line)

    if "," in line:
        parts = [p.strip() for p in line.split(",")]
    else:
        parts = [p.strip() for p in line.split(":")]

    out = []
    for p in parts:
        m = re.fullmatch(r"\x00(\d+)\x00", p)
        if m:
            out.append(protected[int(m.group(1))])
        else:
            out.append(p)
    return out


def parse_account_line(line: str, delimiter: str = ":") -> dict | None:
    line = line.strip()
    if not line:
        return None
    parts = _split_fields(line)
    if len(parts) < 2:
        return None
    parsed = parse_account_fields(parts)
    if EMAIL_RE.match(parsed["email"]) and parsed["password"]:
        return parsed
    return None


def make_account(parsed: dict):
    from models import Account
    return Account(
        email=parsed["email"],
        password=parsed["password"],
        proxy=parsed["proxy"] or None,
        totp_secret=parsed["totp_secret"] or None,
        recovery_email=parsed["recovery_email"] or None,
    )
