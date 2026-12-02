from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from enum import StrEnum

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from hfms import db


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class UserStatus(StrEnum):
    ACTIVE = "active"
    SUSPENDED = "suspended"
    INVITED = "invited"


class WorkOrderStatus(StrEnum):
    OPEN = "open"
    ASSIGNED = "assigned"
    IN_PROGRESS = "in_progress"
    ON_HOLD = "on_hold"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class Priority(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class IncidentStatus(StrEnum):
    REPORTED = "reported"
    INVESTIGATING = "investigating"
    RESOLVED = "resolved"
    CLOSED = "closed"


class TimestampMixin:
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)


user_roles = db.Table(
    "user_roles",
    db.Column("user_id", db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
    db.Column("role_id", db.Integer, db.ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True),
)


class Role(db.Model, TimestampMixin):
    __tablename__ = "roles"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(60), unique=True, nullable=False)
    description = db.Column(db.String(255))
    users = db.relationship("User", secondary=user_roles, back_populates="roles")


class User(UserMixin, db.Model, TimestampMixin):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(254), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    status = db.Column(db.String(20), nullable=False, default=UserStatus.INVITED.value, index=True)
    last_login_at = db.Column(db.DateTime(timezone=True))
    roles = db.relationship("Role", secondary=user_roles, back_populates="users", lazy="selectin")

    @property
    def is_active(self) -> bool:
        return self.status == UserStatus.ACTIVE.value

    def set_password(self, password: str) -> None:
        if len(password) < 12:
            raise ValueError("Password must contain at least 12 characters.")
        self.password_hash = generate_password_hash(password, method="scrypt")

    def verify_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    def has_role(self, role_name: str) -> bool:
        return any(role.name == role_name for role in self.roles)


class Facility(db.Model, TimestampMixin):
    __tablename__ = "facilities"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(140), nullable=False)
    code = db.Column(db.String(40), unique=True, nullable=False)
    facility_type = db.Column(db.String(60), nullable=False, default="hospital")
    address = db.Column(db.String(255))
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    buildings = db.relationship("Building", back_populates="facility", cascade="all, delete-orphan")


class Building(db.Model, TimestampMixin):
    __tablename__ = "buildings"
    __table_args__ = (db.UniqueConstraint("facility_id", "code", name="uq_building_facility_code"),)

    id = db.Column(db.Integer, primary_key=True)
    facility_id = db.Column(db.Integer, db.ForeignKey("facilities.id", ondelete="CASCADE"), nullable=False, index=True)
    name = db.Column(db.String(140), nullable=False)
    code = db.Column(db.String(40), nullable=False)
    floors_count = db.Column(db.Integer, nullable=False, default=1)
    facility = db.relationship("Facility", back_populates="buildings")
    spaces = db.relationship("Space", back_populates="building", cascade="all, delete-orphan")


class Space(db.Model, TimestampMixin):
    __tablename__ = "spaces"
    __table_args__ = (db.UniqueConstraint("building_id", "code", name="uq_space_building_code"),)

    id = db.Column(db.Integer, primary_key=True)
    building_id = db.Column(db.Integer, db.ForeignKey("buildings.id", ondelete="CASCADE"), nullable=False, index=True)
    name = db.Column(db.String(140), nullable=False)
    code = db.Column(db.String(40), nullable=False)
    floor_number = db.Column(db.Integer, nullable=False, default=0)
    space_type = db.Column(db.String(60), nullable=False, default="room")
    building = db.relationship("Building", back_populates="spaces")


class Asset(db.Model, TimestampMixin):
    __tablename__ = "assets"

    id = db.Column(db.Integer, primary_key=True)
    asset_tag = db.Column(db.String(60), unique=True, nullable=False, index=True)
    name = db.Column(db.String(140), nullable=False)
    category = db.Column(db.String(80), nullable=False)
    manufacturer = db.Column(db.String(100))
    model_number = db.Column(db.String(100))
    serial_number = db.Column(db.String(100), unique=True)
    status = db.Column(db.String(30), nullable=False, default="operational", index=True)
    purchase_cost = db.Column(db.Numeric(14, 2))
    currency = db.Column(db.String(3), nullable=False, default="NGN")
    purchased_on = db.Column(db.Date)
    space_id = db.Column(db.Integer, db.ForeignKey("spaces.id", ondelete="SET NULL"), index=True)
    space = db.relationship("Space")


class WorkOrder(db.Model, TimestampMixin):
    __tablename__ = "work_orders"

    id = db.Column(db.Integer, primary_key=True)
    reference = db.Column(db.String(40), unique=True, nullable=False, index=True)
    title = db.Column(db.String(180), nullable=False)
    description = db.Column(db.Text)
    category = db.Column(db.String(60), nullable=False)
    priority = db.Column(db.String(20), nullable=False, default=Priority.MEDIUM.value, index=True)
    status = db.Column(db.String(24), nullable=False, default=WorkOrderStatus.OPEN.value, index=True)
    requested_by_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"))
    assigned_to_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), index=True)
    asset_id = db.Column(db.Integer, db.ForeignKey("assets.id", ondelete="SET NULL"), index=True)
    space_id = db.Column(db.Integer, db.ForeignKey("spaces.id", ondelete="SET NULL"), index=True)
    due_at = db.Column(db.DateTime(timezone=True))
    completed_at = db.Column(db.DateTime(timezone=True))
    requester = db.relationship("User", foreign_keys=[requested_by_id])
    assignee = db.relationship("User", foreign_keys=[assigned_to_id])
    asset = db.relationship("Asset")
    space = db.relationship("Space")


class InventoryItem(db.Model, TimestampMixin):
    __tablename__ = "inventory_items"

    id = db.Column(db.Integer, primary_key=True)
    sku = db.Column(db.String(60), unique=True, nullable=False, index=True)
    name = db.Column(db.String(160), nullable=False)
    category = db.Column(db.String(80), nullable=False)
    unit = db.Column(db.String(30), nullable=False, default="unit")
    quantity_on_hand = db.Column(db.Numeric(14, 3), nullable=False, default=Decimal("0"))
    reorder_level = db.Column(db.Numeric(14, 3), nullable=False, default=Decimal("0"))
    unit_cost = db.Column(db.Numeric(14, 2))
    currency = db.Column(db.String(3), nullable=False, default="NGN")
    is_active = db.Column(db.Boolean, nullable=False, default=True)


class StockMovement(db.Model):
    __tablename__ = "stock_movements"

    id = db.Column(db.Integer, primary_key=True)
    item_id = db.Column(db.Integer, db.ForeignKey("inventory_items.id", ondelete="RESTRICT"), nullable=False, index=True)
    movement_type = db.Column(db.String(20), nullable=False)
    quantity = db.Column(db.Numeric(14, 3), nullable=False)
    reference = db.Column(db.String(80))
    notes = db.Column(db.String(500))
    performed_by_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"))
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    item = db.relationship("InventoryItem")
    performed_by = db.relationship("User")


class Incident(db.Model, TimestampMixin):
    __tablename__ = "incidents"

    id = db.Column(db.Integer, primary_key=True)
    reference = db.Column(db.String(40), unique=True, nullable=False, index=True)
    title = db.Column(db.String(180), nullable=False)
    description = db.Column(db.Text, nullable=False)
    incident_type = db.Column(db.String(60), nullable=False)
    severity = db.Column(db.String(20), nullable=False, default=Priority.MEDIUM.value, index=True)
    status = db.Column(db.String(24), nullable=False, default=IncidentStatus.REPORTED.value, index=True)
    reported_by_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"))
    space_id = db.Column(db.Integer, db.ForeignKey("spaces.id", ondelete="SET NULL"), index=True)
    resolved_at = db.Column(db.DateTime(timezone=True))
    reporter = db.relationship("User")
    space = db.relationship("Space")


class AuditLog(db.Model):
    __tablename__ = "audit_logs"

    id = db.Column(db.BigInteger, primary_key=True)
    actor_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), index=True)
    action = db.Column(db.String(80), nullable=False, index=True)
    resource_type = db.Column(db.String(80), nullable=False)
    resource_id = db.Column(db.String(80))
    details = db.Column(db.JSON)
    ip_address = db.Column(db.String(45))
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, index=True)
    actor = db.relationship("User")
