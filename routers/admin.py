from typing import Annotated
from fastapi import APIRouter, Depends, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import select, update, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from database import get_session
from dependencies import require_admin
from models import Booking, Computer, Tariff, Users
from routers import templates
from schemas import ComputerForm
from datetime import datetime
from services import msk, read_pcs
import csv

router = APIRouter(
    prefix="/admin",
    dependencies=[Depends(require_admin)]
)

@router.get("", response_class=HTMLResponse)
def panel(request: Request, session: Session = Depends(get_session)):
    return show_panel(request, session)

def show_panel(request, session, error=None):
    pcs = select(Computer, Tariff.name).join(Tariff).order_by(Computer.number)

    tariffs = select(Tariff).order_by(Tariff.id)

    bookings = (
        select(Booking, Users.username, Computer.number)
        .join(Users)
        .join(Computer)
        .order_by(Booking.start_time.desc())
    )

    return templates.TemplateResponse(
        request=request,
        name="admin.html",
        status_code=422 if error else 200,
        context={
            "error": error,
            "pcs": session.execute(pcs).all(),
            "tariffs": session.scalars(tariffs).all(),
            "bookings": session.execute(bookings).all(),
            "now": datetime.now(msk),
            "msk": msk
        }
    )

def pc_form(request, session, pc=None, error=None):
    tariffs = session.scalars(
        select(Tariff).order_by(Tariff.id)
    ).all()

    return templates.TemplateResponse(
        request=request,
        name="computer_form.html",
        context={
            "pc": pc,
            "tariffs": tariffs,
            "error": error
        },
        status_code=409 if error else 200
    )

@router.get("/computers/new")
def new_pc(request: Request, session: Session = Depends(get_session)):
    return pc_form(request, session)

@router.get("/computers/{pc_id}")
def view_pc(
    pc_id: int,
    request: Request,
    session: Session = Depends(get_session)
):
    pc = session.get(Computer, pc_id)

    if pc is None:
        raise HTTPException(404, "Компьютер не найден")

    return pc_form(request, session, pc)

@router.post("/computers")
def save_pc(
    request: Request,
    data: Annotated[ComputerForm, Form()],
    session: Session = Depends(get_session),
    pc_id: int | None = None
):
    if pc_id is None:
        pc = Computer()
        session.add(pc)
    else:
        pc = session.get(Computer, pc_id, with_for_update=True)

        if pc is None:
            raise HTTPException(404, "Компьютер не найден")

    pc.number = data.number
    pc.cpu = data.cpu
    pc.gpu = data.gpu
    pc.ram = data.ram
    pc.monitor_hz = data.monitor_hz
    pc.tariff_id = data.tariff_id
    pc.is_active = data.is_active

    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        return pc_form(request, session, pc, "Проверь номер ПК и тариф")

    return RedirectResponse("/admin", status_code=303)

@router.post("/computers/{pc_id}/delete")
def delete_pc(
    pc_id: int,
    request: Request,
    session: Session = Depends(get_session)
):
    pc = session.get(Computer, pc_id, with_for_update=True)

    if pc is None:
        raise HTTPException(404, "Компьютер не найден")

    query = select(Booking.id).where(

        Booking.computer_id == pc_id
    ).limit(1)

    if session.scalar(query) is not None:
        return pc_form(
            request, session, pc,
            "У ПК есть история бронирований. Его можно отключить"
        )

    session.delete(pc)
    session.commit()

    return RedirectResponse("/admin", status_code=303)

@router.post("/tariffs/{tariff_id}")
def edit_price(
    tariff_id: int,
    price: Annotated[int, Form(gt=0, le=100000)],
    session: Session = Depends(get_session)
):
    tariff = session.get(Tariff, tariff_id)

    if tariff is None:
        raise HTTPException(404, "Тариф не найден")

    tariff.price_per_hour = price

    session.commit()

    return RedirectResponse("/admin#tariffs", status_code=303)

@router.post("/bookings/{booking_id}/cancel")
def cancel_booking(
    booking_id: int,
    session: Session = Depends(get_session)
):
    query = (
        update(Booking).where(
            Booking.id == booking_id,
            Booking.status == "active",
            Booking.start_time > func.now()
        ).values(status="cancelled")
    )

    session.execute(query)
    session.commit()

    return RedirectResponse("/admin#bookings", status_code=303)

@router.post("/computers/import")
def import_pcs(
    request: Request,
    file: UploadFile,
    session: Session = Depends(get_session)
):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        return show_panel(request, session, "Выбери файл .csv")

    try:
        text = file.file.read().decode('utf-8-sig')

        pcs = read_pcs(text, session)

        session.add_all(pcs)
        session.commit()
    except UnicodeDecodeError:
        return show_panel(request, session, "Сохрани файл в UTF-8")

    except csv.Error:
        return show_panel(request, session, "Проверь формат CSV")

    except ValueError as exc:
        return show_panel(request, session, str(exc))

    except IntegrityError:
        session.rollback()
        return show_panel(request, session, "Проверь номера ПК и тарифы")

    return RedirectResponse("/admin#computers", status_code=303)
