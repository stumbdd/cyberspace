from datetime import datetime, timedelta
from unittest.mock import Mock

import pytest
from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy.orm import Session

from dependencies import AccessError, require_admin, require_user
from models import Tariff, Users
from schemas import RegisterForm
from security import check_password, hash_password
from services import get_period, msk, read_pcs


def test_password():
    saved = hash_password("club-test-2026")
    assert saved != "club-test-2026"
    assert check_password("club-test-2026", saved)
    assert not check_password("wrong", saved)


def test_short_password():
    with pytest.raises(ValidationError) as error:
        RegisterForm(username="player", email="player@example.com",
                     password="short", confirm="short")

    assert error.value.errors()[0]["loc"] == ("password",)


def test_guest():
    with pytest.raises(AccessError) as error:
        require_user(None)

    assert error.value.status_code == 401


def test_roles():
    user = Users(role="user")
    admin = Users(role="admin")

    with pytest.raises(AccessError) as error:
        require_admin(user)

    assert error.value.status_code == 403
    assert require_admin(admin) is admin


def test_midnight():
    day = datetime.now(msk).date() + timedelta(days=1)
    start, end = get_period(day, 23, 1)

    assert start.hour == 23
    assert end.hour == 0
    assert end.date() == day + timedelta(days=1)
    assert end - start == timedelta(hours=1)


@pytest.mark.parametrize("hour, hours", [(9, 1), (12, 0), (23, 2)])
def test_bad_hours(hour, hours):
    day = datetime.now(msk).date() + timedelta(days=1)

    with pytest.raises(HTTPException) as error:
        get_period(day, hour, hours)

    assert error.value.status_code == 422


def test_past():
    yesterday = datetime.now(msk).date() - timedelta(days=1)

    with pytest.raises(HTTPException) as error:
        get_period(yesterday, 15, 2)

    assert error.value.status_code == 422


header = "number,cpu,gpu,ram,monitor_hz,tariff,is_active\n"
row = "22,Core i5,RTX 3060,16,144,VIP,true\n"


@pytest.fixture
def csv_session():
    session = Mock(spec=Session)
    session.scalars.side_effect = [[Tariff(id=7, name="VIP")], [1, 2]]
    return session


def test_csv(csv_session):
    pcs = read_pcs(header + row, csv_session)

    assert len(pcs) == 1
    assert pcs[0].number == 22
    assert pcs[0].tariff_id == 7
    assert pcs[0].ram == 16
    assert pcs[0].is_active is True


def test_csv_bad_ram(csv_session):
    bad_row = row.replace(",16,", ",abc,")

    with pytest.raises(ValueError, match="Строка 2.*ram"):
        read_pcs(header + bad_row, csv_session)


def test_csv_duplicate(csv_session):
    with pytest.raises(ValueError, match="Строка 3.*№22"):
        read_pcs(header + row + row, csv_session)
