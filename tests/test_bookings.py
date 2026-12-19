from datetime import datetime, timedelta

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from database import Base
from models import Booking, Computer, Tariff, Users
from routers.bookings import book, cancel
from schemas import BookingForm
from services import msk


@pytest.fixture
def session():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)

    with Session(engine) as db:
        db.add(Tariff(id=1, name="VIP", price_per_hour=150, description="Зал VIP"))
        db.add(Users(id=1, username="player", email="player@example.com", password_hash="test"))
        db.flush()
        db.add(Computer(id=1, number=12, cpu="i5", gpu="RTX 3060",
                        ram=16, monitor_hz=144, tariff_id=1))
        db.commit()
        yield db

    engine.dispose()


def make_form(hour, hours):
    day = datetime.now(msk).date() + timedelta(days=1)
    return BookingForm(computer_id=1, day=day, hour=hour, hours=hours)


def test_price(session):
    user = session.get(Users, 1)
    result = book(make_form(14, 3), user, session)
    booking = session.scalars(select(Booking)).one()

    assert result["price"] == 450
    assert booking.total_price == 450
    assert booking.user_id == user.id


def test_changed_price(session):
    user = session.get(Users, 1)
    data = make_form(14, 3)
    data.shown_price = 300

    with pytest.raises(HTTPException) as error:
        book(data, user, session)

    assert error.value.status_code == 409
    assert session.scalar(select(Booking.id)) is None


def test_overlap(session):
    user = session.get(Users, 1)
    book(make_form(14, 2), user, session)

    with pytest.raises(HTTPException) as error:
        book(make_form(15, 2), user, session)

    assert error.value.status_code == 409
    assert book(make_form(16, 1), user, session)["price"] == 150


def test_cancel(session):
    user = session.get(Users, 1)
    data = make_form(14, 2)
    book(data, user, session)
    booking = session.scalars(select(Booking)).one()

    cancel(booking.id, Users(id=2), session)
    assert booking.status == "active"

    cancel(booking.id, user, session)
    assert booking.status == "cancelled"
    assert book(data, user, session)["price"] == 300
