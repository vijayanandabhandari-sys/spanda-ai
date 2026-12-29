"""Runtime settings, all overridable through SPANDA_* environment variables."""
import os
import pathlib

BASE = pathlib.Path(__file__).resolve().parents[1]
DATA = BASE / "data"


def _bool(name, default):
    return os.getenv(name, str(default)).lower() in ("1", "true", "yes", "on")


class Settings:
    def __init__(self):
        self.storage = pathlib.Path(os.getenv("SPANDA_STORAGE", BASE / "storage"))
        self.database_url = os.getenv("SPANDA_DATABASE_URL", f"sqlite:///{self.storage / 'spanda.db'}")
        self.model_path = pathlib.Path(os.getenv("SPANDA_MODEL", BASE / "models" / "siglip_vision_int8.onnx"))
        self.city = os.getenv("SPANDA_CITY", "lucknow")
        self.geocoder = os.getenv("SPANDA_GEOCODER", "nominatim")  # or "offline"
        self.demo_mode = _bool("SPANDA_DEMO_MODE", True)
        self.secure_cookies = _bool("SPANDA_SECURE_COOKIES", False)
        self.rate_limits = _bool("SPANDA_RATE_LIMITS", True)
        self.max_upload_mb = int(os.getenv("SPANDA_MAX_UPLOAD_MB", "12"))
        self.session_days = 90
        # Outgoing email. Without a host, citizens get a draft in their own email app instead.
        self.smtp_host = os.getenv("SPANDA_SMTP_HOST", "")
        self.smtp_security = os.getenv("SPANDA_SMTP_SECURITY", "starttls")  # starttls | ssl | none (local testing)
        self.smtp_port = int(os.getenv("SPANDA_SMTP_PORT") or (465 if self.smtp_security == "ssl" else 587))
        self.smtp_user = os.getenv("SPANDA_SMTP_USER", "")
        self.smtp_password = os.getenv("SPANDA_SMTP_PASSWORD", "")
        self.smtp_from = os.getenv("SPANDA_SMTP_FROM", "") or self.smtp_user
        self.storage.mkdir(parents=True, exist_ok=True)
        (self.storage / "evidence").mkdir(exist_ok=True)


settings = Settings()
