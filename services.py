from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo
from fastapi import HTTPException
from sqlalchemy import select
from models import Booking, Computer, Tariff
import csv
from io import StringIO
from pydantic import ValidationError
from schemas import ComputerForm

msk = ZoneInfo("Europe/Moscow")

def get_period(day: date, hour: int, hours: int):
    if not 10 <= hour <= 23 or hours < 1 or hour + hours > 24:
        raise HTTPException(422, "Выбери время в пределах работы клуба")

    start = datetime.combine(day, time(hour), tzinfo=msk)

    if start <= datetime.now(msk):
        raise HTTPException(422, "Выбери будущее время")

    return start, start + timedelta(hours=hours)

def busy_pcs(start, end):
    return select(Booking.computer_id).where(
        Booking.status == "active",
        Booking.start_time < end,
        Booking.end_time > start
    )

def read_pcs(text, session):
    reader = csv.DictReader(StringIO(text), strict=True)

    fields = [
        "number", "cpu", "gpu", "ram",
        "monitor_hz", "tariff", "is_active"
    ]

    if reader.fieldnames != fields:
        raise ValueError("Проверь названия и порядок столбцов csv")

    tariffs = {t.name: t.id for t in session.scalars(select(Tariff))}
    numbers = set(session.scalars(select(Computer.number)))

    pcs=[]

    for row in reader:
        line = reader.line_num

        if None in row or None in row.values():
            raise ValueError(f"Строка {line}. Неверное кол-во полей")


        name = row.pop("tariff").strip()

        if name not in tariffs:
            raise ValueError(f"Строка {line}. Неизвестный тариф {name}")

        try:
            data = ComputerForm(**row, tariff_id=tariffs[name])
        except ValidationError as e:
            field = e.errors()[0]["loc"][0]
            raise ValueError(f"Строка {line}. Проверь поле {field}") from e

        if data.number in numbers:
            raise ValueError(f"Строка {line}. ПК №{data.number} уже существует")

        numbers.add(data.number)
        pcs.append(Computer(**data.model_dump()))

    if not pcs:
        raise ValueError("В файле нет компов")

    return pcs
