APP_NAME = "Gmail SMTP Forge Pro"
APP_VERSION = "1.0.0"
BUILD_DATE = "2026-07-07"
APP_AUTHOR = "Forge Labs LLC"
APP_DOMAIN = "gmailsmtpforge.com"

GOOGLE_URLS = {
    "LOGIN": "https://accounts.google.com/signin",
    "SECURITY": "https://myaccount.google.com/security",
    "2SV_SETUP": "https://myaccount.google.com/signinoptions/two-step-verification",
    "APP_PASSWORDS": "https://myaccount.google.com/apppasswords",
    "PERSONAL_INFO": "https://myaccount.google.com/personal-info",
    "GMAIL_SETTINGS": "https://mail.google.com/mail/u/0/#settings/general",
    "GMAIL_ACCOUNTS": "https://mail.google.com/mail/u/0/#settings/accounts",
}

ACCOUNT_STATUSES = [
    "IMPORTED", "QUEUED", "LOGGING_IN", "LOGGED_IN", "CHECKING_2FA",
    "2FA_REQUIRED", "WAITING_2FA", "2FA_COMPLETE",
    "CREATING_APP_PASSWORD", "APP_PASSWORD_CREATED", "EXPORTED",
    "EDITING_PROFILE", "COMPLETE",
    "LOGIN_FAILED", "2FA_FAILED", "2FA_NOT_ENABLED",
    "APP_PASSWORD_FAILED", "PROFILE_EDIT_FAILED",
    "CAPTCHA_DETECTED", "PROXY_ERROR",
]

DEFAULT_SETTINGS = {
    "headless": False,
    "humanize": True,
    "min_delay": 30,
    "max_delay": 120,
    "max_retries": 3,
    "page_timeout": 30000,
    "operation_timeout": 300,
    "auto_export_csv": True,
    "auto_export_txt": True,
    "auto_export_json": False,
    "export_dir": "exports",
    "csv_delimiter": ",",
    "txt_delimiter": ":",
    "encrypt_passwords": True,
    "clear_cache_between": True,
    "take_screenshots_on_error": True,
    "app_name_label": "SMTP Client",
    "telemetry_enabled": True,
    "update_channel": "stable",
    "theme": "dark",
    "proxy_default": "",
    "cloak_license": "",
    "cloak_mode": "auto",
    "cloak_manager_url": "http://localhost:8080",
    "device_profile": "",
    "captcha_api_key": "",
    "captcha_provider": "2captcha",
    "change_password_value": "",
}