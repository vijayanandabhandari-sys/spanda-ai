"""Database schema. SQLite for development; the same models run on PostgreSQL.

Private data (users, sessions, locations, evidence) is kept in separate tables from the issue so
public queries never need to join them.
"""
import datetime as dt
import secrets

from sqlalchemy import JSON, Boolean, CheckConstraint, DateTime, Float, ForeignKey, Index, Integer, LargeBinary, String, Text, UniqueConstraint, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker
from sqlalchemy.types import TypeDecorator

from .config import settings


class UTC(TypeDecorator):
    """Aware UTC datetimes, including on SQLite, which drops the zone."""
    impl = DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, value, dialect):
        return value.astimezone(dt.timezone.utc) if value else None

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        return value if value.tzinfo else value.replace(tzinfo=dt.timezone.utc)


def now():
    return dt.datetime.now(dt.timezone.utc)


def new_id():
    return secrets.token_hex(8)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(String(16), primary_key=True, default=new_id)
    role: Mapped[str] = mapped_column(String(12), default="guest")  # guest | citizen | staff | admin
    email_hash: Mapped[str | None] = mapped_column(String(64), unique=True)  # keyed hash used for lookup
    email_enc: Mapped[bytes | None] = mapped_column(LargeBinary)
    name_enc: Mapped[bytes | None] = mapped_column(LargeBinary)
    password_hash: Mapped[str | None] = mapped_column(String(255))
    created_at: Mapped[dt.datetime] = mapped_column(UTC, default=now)
    __table_args__ = (CheckConstraint("role in ('guest','citizen','staff','admin')"),)


class Session_(Base):
    __tablename__ = "sessions"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    expires_at: Mapped[dt.datetime] = mapped_column(UTC)


class City(Base):
    __tablename__ = "cities"
    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    name_en: Mapped[str] = mapped_column(String(80))
    name_hi: Mapped[str] = mapped_column(String(80))
    state_en: Mapped[str] = mapped_column(String(80))


class Ward(Base):
    __tablename__ = "wards"
    id: Mapped[int] = mapped_column(primary_key=True)
    city_id: Mapped[str] = mapped_column(ForeignKey("cities.id"))
    number: Mapped[int]
    name: Mapped[str] = mapped_column(String(120))
    verification: Mapped[str] = mapped_column(String(20))
    __table_args__ = (UniqueConstraint("city_id", "number"),)


class Boundary(Base):
    __tablename__ = "jurisdiction_boundaries"
    id: Mapped[int] = mapped_column(primary_key=True)
    city_id: Mapped[str] = mapped_column(ForeignKey("cities.id"), index=True)
    kind: Mapped[str] = mapped_column(String(20))
    name: Mapped[str] = mapped_column(String(120))
    geometry: Mapped[dict] = mapped_column(JSON)  # GeoJSON; becomes a PostGIS geometry column at scale
    source: Mapped[str] = mapped_column(String(200))


class Authority(Base):
    __tablename__ = "authorities"
    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    city_id: Mapped[str] = mapped_column(ForeignKey("cities.id"), index=True)
    name_en: Mapped[str] = mapped_column(String(160))
    name_hi: Mapped[str] = mapped_column(String(160))
    kind: Mapped[str] = mapped_column(String(40))
    website: Mapped[str | None] = mapped_column(String(300))
    verification: Mapped[str] = mapped_column(String(20))
    source_url: Mapped[str] = mapped_column(String(400))
    last_verified: Mapped[str] = mapped_column(String(10))


class Department(Base):
    __tablename__ = "departments"
    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    authority_id: Mapped[str] = mapped_column(ForeignKey("authorities.id"), index=True)
    name_en: Mapped[str] = mapped_column(String(160))
    name_hi: Mapped[str] = mapped_column(String(160))
    verification: Mapped[str] = mapped_column(String(20))


class Channel(Base):
    __tablename__ = "complaint_channels"
    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    authority_id: Mapped[str] = mapped_column(ForeignKey("authorities.id"), index=True)
    type: Mapped[str] = mapped_column(String(20))
    value: Mapped[str] = mapped_column(String(300))
    api_available: Mapped[bool] = mapped_column(Boolean, default=False)
    verification: Mapped[str] = mapped_column(String(20))
    source_url: Mapped[str] = mapped_column(String(400))
    last_verified: Mapped[str] = mapped_column(String(10))


class RoutingRule(Base):
    __tablename__ = "routing_rules"
    id: Mapped[int] = mapped_column(primary_key=True)
    city_id: Mapped[str] = mapped_column(ForeignKey("cities.id"), index=True)
    category: Mapped[str] = mapped_column(String(30), index=True)
    authority_id: Mapped[str] = mapped_column(ForeignKey("authorities.id"))
    department_id: Mapped[str | None] = mapped_column(ForeignKey("departments.id"))
    confidence: Mapped[float]


class Issue(Base):
    __tablename__ = "issues"
    id: Mapped[str] = mapped_column(String(16), primary_key=True, default=new_id)
    code: Mapped[str] = mapped_column(String(20), unique=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    city_id: Mapped[str] = mapped_column(ForeignKey("cities.id"))
    category: Mapped[str | None] = mapped_column(String(30), index=True)
    category_source: Mapped[str | None] = mapped_column(String(20))  # ai | citizen
    status: Mapped[str] = mapped_column(String(24), default="draft", index=True)
    description: Mapped[str] = mapped_column(Text, default="")  # the citizen's own words
    severity: Mapped[str | None] = mapped_column(String(10))
    severity_factors: Mapped[list] = mapped_column(JSON, default=list)
    analysis: Mapped[dict] = mapped_column(JSON, default=dict)
    answers: Mapped[dict] = mapped_column(JSON, default=dict)
    routing: Mapped[dict | None] = mapped_column(JSON)
    authority_id: Mapped[str | None] = mapped_column(ForeignKey("authorities.id"))
    complaint: Mapped[dict | None] = mapped_column(JSON)  # subject/body in hi and en
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    share_publicly: Mapped[bool] = mapped_column(Boolean, default=False)
    support_count: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[dt.datetime] = mapped_column(UTC, default=now, index=True)
    updated_at: Mapped[dt.datetime] = mapped_column(UTC, default=now, onupdate=now)

    location: Mapped["Location"] = relationship(uselist=False, cascade="all, delete-orphan")
    evidence: Mapped[list["Evidence"]] = relationship(cascade="all, delete-orphan")
    submissions: Mapped[list["Submission"]] = relationship(cascade="all, delete-orphan", order_by="Submission.created_at")
    history: Mapped[list["StatusHistory"]] = relationship(cascade="all, delete-orphan", order_by="StatusHistory.id")
    __table_args__ = (CheckConstraint(
        "status in ('draft','awaiting_confirmation','submitted','acknowledged','in_progress','resolved','rejected','needs_attention')"),)


class Location(Base):
    __tablename__ = "locations"
    issue_id: Mapped[str] = mapped_column(ForeignKey("issues.id", ondelete="CASCADE"), primary_key=True)
    lat: Mapped[float] = mapped_column(Float)
    lon: Mapped[float] = mapped_column(Float)
    accuracy_m: Mapped[float | None] = mapped_column(Float)
    source: Mapped[str] = mapped_column(String(12))  # gps | map | photo
    locality_en: Mapped[str | None] = mapped_column(String(160))
    locality_hi: Mapped[str | None] = mapped_column(String(160))
    road: Mapped[str | None] = mapped_column(String(160))
    ward_id: Mapped[int | None] = mapped_column(ForeignKey("wards.id"))  # only ever chosen by the citizen
    details: Mapped[dict] = mapped_column(JSON, default=dict)
    __table_args__ = (Index("ix_locations_lat_lon", "lat", "lon"),)


class Evidence(Base):
    __tablename__ = "evidence"
    id: Mapped[str] = mapped_column(String(16), primary_key=True, default=new_id)
    issue_id: Mapped[str] = mapped_column(ForeignKey("issues.id", ondelete="CASCADE"), index=True)
    filename: Mapped[str] = mapped_column(String(80))
    width: Mapped[int]
    height: Mapped[int]
    sha256: Mapped[str] = mapped_column(String(64), index=True)
    embedding: Mapped[bytes | None] = mapped_column(LargeBinary)
    created_at: Mapped[dt.datetime] = mapped_column(UTC, default=now)


class Submission(Base):
    __tablename__ = "submissions"
    id: Mapped[str] = mapped_column(String(16), primary_key=True, default=new_id)
    issue_id: Mapped[str] = mapped_column(ForeignKey("issues.id", ondelete="CASCADE"), index=True)
    channel_id: Mapped[str | None] = mapped_column(ForeignKey("complaint_channels.id"))
    connector: Mapped[str] = mapped_column(String(30))
    state: Mapped[str] = mapped_column(String(24))
    simulated: Mapped[bool] = mapped_column(Boolean, default=False)
    consent_at: Mapped[dt.datetime] = mapped_column(UTC)
    reference: Mapped[str | None] = mapped_column(String(80))
    reference_source: Mapped[str | None] = mapped_column(String(20))  # citizen_entered | official_api | simulator
    created_at: Mapped[dt.datetime] = mapped_column(UTC, default=now)
    __table_args__ = (
        CheckConstraint("state in ('ready','manual_action_required','successful','failed')"),
        # The database itself refuses a success that has no evidence behind it.
        CheckConstraint("state != 'successful' or (reference is not null and reference_source is not null)", name="success_needs_reference"),
        CheckConstraint("(reference_source = 'simulator') = simulated or reference_source is null", name="simulator_is_labelled"),
    )


class StatusHistory(Base):
    __tablename__ = "status_history"
    id: Mapped[int] = mapped_column(primary_key=True)
    issue_id: Mapped[str] = mapped_column(ForeignKey("issues.id", ondelete="CASCADE"), index=True)
    status: Mapped[str] = mapped_column(String(24))
    source: Mapped[str] = mapped_column(String(20))  # citizen | staff | system | simulator
    note: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[dt.datetime] = mapped_column(UTC, default=now)


class Duplicate(Base):
    __tablename__ = "duplicate_links"
    id: Mapped[int] = mapped_column(primary_key=True)
    issue_id: Mapped[str] = mapped_column(ForeignKey("issues.id", ondelete="CASCADE"), index=True)
    other_id: Mapped[str] = mapped_column(ForeignKey("issues.id", ondelete="CASCADE"), index=True)
    distance_m: Mapped[float]
    similarity: Mapped[float | None]
    __table_args__ = (UniqueConstraint("issue_id", "other_id"),)


class Support(Base):
    __tablename__ = "issue_support"
    issue_id: Mapped[str] = mapped_column(ForeignKey("issues.id", ondelete="CASCADE"), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)


class AuditLog(Base):
    __tablename__ = "audit_logs"
    id: Mapped[int] = mapped_column(primary_key=True)
    at: Mapped[dt.datetime] = mapped_column(UTC, default=now, index=True)
    user_id: Mapped[str | None] = mapped_column(String(16))
    action: Mapped[str] = mapped_column(String(40), index=True)
    target: Mapped[str | None] = mapped_column(String(40))
    detail: Mapped[dict] = mapped_column(JSON, default=dict)


_sqlite = settings.database_url.startswith("sqlite")
engine = create_engine(settings.database_url, connect_args={"check_same_thread": False} if _sqlite else {})
SessionLocal = sessionmaker(engine, expire_on_commit=False)


@event.listens_for(engine, "connect")
def _pragmas(conn, _):
    if _sqlite:
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA journal_mode=WAL")
