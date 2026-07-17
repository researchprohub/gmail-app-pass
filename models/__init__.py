from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
import hashlib


@dataclass
class Account:
    email: str
    password: str
    proxy: Optional[str] = None
    totp_secret: Optional[str] = None
    recovery_email: Optional[str] = None
    app_password: Optional[str] = None
    status: str = "IMPORTED"
    display_name_first: Optional[str] = None
    display_name_last: Optional[str] = None
    reply_to: Optional[str] = None
    signature: Optional[str] = None
    profile_photo_path: Optional[str] = None
    error_message: Optional[str] = None
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    retry_count: int = 0

    @property
    def email_hash(self) -> str:
        digest = hashlib.sha256(self.email.encode()).hexdigest()
        return digest[:12]

    @property
    def has_2fa_secret(self) -> bool:
        return bool(self.totp_secret)

    @property
    def has_proxy(self) -> bool:
        return bool(self.proxy)

    @property
    def has_recovery_email(self) -> bool:
        return bool(self.recovery_email)

    @property
    def is_ready(self) -> bool:
        return self.status == "COMPLETE"

    def to_dict(self, mask_secrets: bool = False) -> dict:
        pw = "••••••" if mask_secrets and self.password else self.password
        ap = "••••••" if mask_secrets and self.app_password else self.app_password
        ts = "••••••" if mask_secrets and self.totp_secret else self.totp_secret
        return {
            "email": self.email,
            "password": pw,
            "proxy": self.proxy,
            "totp_secret": ts,
            "recovery_email": self.recovery_email,
            "app_password": ap,
            "status": self.status,
            "display_name_first": self.display_name_first,
            "display_name_last": self.display_name_last,
            "reply_to": self.reply_to,
            "signature": self.signature,
            "profile_photo_path": self.profile_photo_path,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Account":
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})


@dataclass
class ProfileSettings:
    change_photo: bool = False
    photo_path: str = ""
    photo_mode: str = "same"  # same | individual | csv
    photo_csv_path: str = ""

    change_name: bool = False
    name_first: str = ""
    name_last: str = ""
    name_mode: str = "same"  # same | template
    name_template: str = "{random_first} {random_last}"

    change_signature: bool = False
    signature_html: str = ""
    signature_mode: str = "same"  # same | template
    signature_html_file: str = ""

    change_reply_to: bool = False
    reply_to_address: str = ""
    reply_to_mode: str = "same"  # same | individual | csv
    reply_to_csv_path: str = ""


@dataclass
class LicenseData:
    license_key: str = ""
    tier: str = "starter"
    email: str = ""
    expiry: int = 0
    seats: int = 1
    devices_used: int = 1
    devices_allowed: int = 1
    hardware_id: str = ""
    last_online: int = 0
    license_type: str = "TRIAL"  # TRIAL | ACTIVATED | LTD