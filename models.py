from sqlalchemy import (
    String, Integer, ForeignKey, Boolean,
    DateTime, func, CheckConstraint
)
from sqlalchemy.orm import Mapped, mapped_column
from database import Base
from datetime import datetime

class Tariff(Base):
    __tablename__ = "tariffs"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50), unique=True)
    price_per_hour: Mapped[int] = mapped_column(Integer)
    description: Mapped[str] = mapped_column(String(235))

class Computer(Base):
    __tablename__ = "computers"

    id: Mapped[int] = mapped_column(primary_key=True)
    number: Mapped[int] = mapped_column(unique=True)
    cpu: Mapped[str] = mapped_column(String(100))
    gpu: Mapped[str] = mapped_column(String(100))
    ram: Mapped[int] = mapped_column(Integer)
    monitor_hz: Mapped[int] = mapped_column(Integer)
    tariff_id: Mapped[int] = mapped_column(ForeignKey("tariffs.id"))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

class Users(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True)
    email: Mapped[str] = mapped_column(String(100), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(20), default="user")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

class UserSession(Base):
    __tablename__ = "sessions"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

class Booking(Base):
    __tablename__ = "bookings"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    computer_id: Mapped[int] = mapped_column(ForeignKey("computers.id"))
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    end_time: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    total_price: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(20), default="active")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        CheckConstraint("end_time > start_time"),
        CheckConstraint("total_price > 0"),
        CheckConstraint("status IN ('active', 'cancelled')")
    )