"""Passwords, sessions, field encryption, rate limits and safe image handling."""
import base64
import collections
import hashlib
import hmac
import io
import os
import secrets
import threading
import time

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from cryptography.fernet import Fernet
from PIL import ExifTags, Image, ImageOps, UnidentifiedImageError

from .config import settings

Image.MAX_IMAGE_PIXELS = 50_000_000
_hasher = PasswordHasher()
_DUMMY = _hasher.hash("not a real password")


def _key():
    env = os.getenv("SPANDA_SECRET_KEY")
    if env:
        return base64.urlsafe_b64encode(hashlib.sha256(env.encode()).digest())
    path = settings.storage / "secret.key"
    if not path.exists():
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as f:
            f.write(Fernet.generate_key())
    return path.read_bytes()


_raw = _key()
_fernet = Fernet(_raw)


def encrypt(text):
    return _fernet.encrypt(text.encode()) if text else None


def decrypt(blob):
    return _fernet.decrypt(blob).decode() if blob else None


def lookup_hash(text):
    return hmac.new(_raw, text.strip().lower().encode(), hashlib.sha256).hexdigest()


def hash_password(p):
    return _hasher.hash(p)


def check_password(stored, p):
    try:
        _hasher.verify(stored or _DUMMY, p)  # same work for unknown accounts
        return bool(stored)
    except (VerificationError, InvalidHashError):
        return False


def new_token():
    t = secrets.token_urlsafe(32)
    return t, token_hash(t)


def token_hash(t):
    return hashlib.sha256(t.encode()).hexdigest()


class RateLimiter:
    """Sliding window in memory. One process only; use Redis when running several workers."""
    def __init__(self):
        self.hits, self.lock = collections.defaultdict(collections.deque), threading.Lock()

    def allow(self, key, limit, seconds):
        if not settings.rate_limits:
            return True
        t = time.monotonic()
        with self.lock:
            if len(self.hits) > 20_000:
                self.hits.clear()
            q = self.hits[key]
            while q and q[0] < t - seconds:
                q.popleft()
            if len(q) >= limit:
                return False
            q.append(t)
            return True


limiter = RateLimiter()


class BadImage(ValueError):
    pass


def _gps(exif):
    try:
        g = exif.get_ifd(ExifTags.IFD.GPSInfo)
        lat, lon = (float(v[0]) + float(v[1]) / 60 + float(v[2]) / 3600 for v in (g[2], g[4]))
        lat, lon = (-lat if g.get(1) == "S" else lat), (-lon if g.get(3) == "W" else lon)
        return (round(lat, 6), round(lon, 6)) if (lat or lon) and abs(lat) <= 90 and abs(lon) <= 180 else None
    except (KeyError, TypeError, ValueError, ZeroDivisionError, IndexError):
        return None


def clean_image(raw: bytes):
    """Decode, re-encode as a fresh JPEG (drops metadata and any hidden payload), and return the photo's GPS if present."""
    try:
        im = Image.open(io.BytesIO(raw), formats=("JPEG", "PNG", "WEBP"))
        gps = _gps(im.getexif())
        im = ImageOps.exif_transpose(im).convert("RGB")
    except (UnidentifiedImageError, OSError, ValueError, SyntaxError, Image.DecompressionBombError) as e:
        raise BadImage("not a readable JPEG, PNG or WebP image") from e
    if min(im.size) < 100:
        raise BadImage("image too small")
    im.thumbnail((1600, 1600))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=85)
    return im, buf.getvalue(), gps
