from sqlalchemy import select
from database import Base, engine, SessionLocal
from models import Tariff, Computer, Users, UserSession, Booking
from getpass import getpass
from security import hash_password
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

Base.metadata.create_all(bind=engine)

def add_tariffs(session):
    tariffs = [
        Tariff(name="Standard", price_per_hour=100, description="Основной зал"),
        Tariff(name="VIP", price_per_hour=150, description="Зона повышенного комфорта"),
        Tariff(name="Bootcamp", price_per_hour=200, description="Командный зал")
    ]

    names = session.scalars(select(Tariff.name)).all()

    for tariff in tariffs:
        if tariff.name not in names:
            session.add(tariff)

    session.flush()


def add_computers(session):
    tariffs = session.scalars(select(Tariff)).all()
    numbers = session.scalars(select(Computer.number)).all()

    specs = {
        "Standard": (10, "Intel Core i5-12400F", "RTX 3060", 16, 144),
        "VIP": (6, "Intel Core i5-14600KF", "RTX 4070", 32, 240),
        "Bootcamp": (4, "Ryzen 7 7800X3D", "RTX 4080", 32, 360)
    }

    computers = []
    number = 1

    for name, data in specs.items():
        count, cpu, gpu, ram, hz = data

        for tariff in tariffs:
            if tariff.name == name:
                tariff_id = tariff.id
                break
        else:
            raise ValueError(f"Тариф {name} не найден")

        for i in range(count):
            if number not in numbers:
                computer = Computer(
                    number=number,
                    cpu=cpu,
                    gpu=gpu,
                    ram=ram,
                    monitor_hz=hz,
                    tariff_id=tariff_id
                )
                computers.append(computer)

            number += 1

    session.add_all(computers)
    session.flush()


def add_users(session):
    users = [
        ("admin", "admin@example.com", "admin"),
        ("maxim", "maxim@example.com", "user"),
        ("artem", "artem@example.com", "user")
    ]

    names = session.scalars(select(Users.username)).all()

    for name, email, role in users:
        if name not in names:
            password = getpass(f"Введите пароль для {name}: ")

            if len(password) < 8:
                raise ValueError("Пароль должен быть не короче 8-ми символов")

            user = Users(
                username=name,
                email=email,
                password_hash=hash_password(password),
                role=role
            )

            session.add(user)

    session.flush()


def add_bookings(session):
    if session.scalar(select(Booking.id).limit(1)) is not None:
        return

    tomorrow = datetime.now(ZoneInfo("Europe/Moscow")) + timedelta(days=1)

    bookings = [
        ("maxim", 3, 12, 2),
        ("artem", 12, 15, 3),
        ("maxim", 18, 19, 2)
    ]

    for name, number, hour, hours in bookings:
        user = session.scalar(select(Users).where(Users.username == name))
        pc = session.scalar(select(Computer).where(Computer.number == number))
        tariff = session.get(Tariff, pc.tariff_id)

        start = tomorrow.replace(hour=hour, minute=0, second=0, microsecond=0)
        end = start + timedelta(hours=hours)

        booking = Booking(
            user_id=user.id,
            computer_id=pc.id,
            start_time=start,
            end_time=end,
            total_price=tariff.price_per_hour * hours
        )

        session.add(booking)



if __name__ == "__main__":
    with SessionLocal() as session:
        add_tariffs(session)
        add_computers(session)
        add_users(session)
        add_bookings(session)
        session.commit()

    print("БД заполнена")