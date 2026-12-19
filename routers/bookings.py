from typing import Annotated
from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import select, update, func
from sqlalchemy.orm import Session
from datetime import datetime
from database import get_session
from dependencies import require_user
from models import Booking, Computer, Tariff
from schemas import BookingForm
from services import get_period, busy_pcs, msk
from routers import templates


router = APIRouter()

@router.post("/bookings", status_code=201)
def book(
    data: Annotated[BookingForm, Form()],
    user=Depends(require_user),
    session: Session = Depends(get_session)
):
    pc = session.get(Computer, data.computer_id, with_for_update=True)

    if pc is None:
        raise HTTPException(404, "Компьютер не найден")

    if not pc.is_active:
        raise HTTPException(409, "Компьютер отключён")

    start, end = get_period(data.day, data.hour, data.hours)

    busy = busy_pcs(start, end).where(Booking.computer_id == pc.id)

    if session.scalar(busy) is not None:
        raise HTTPException(409, "Это время уже занято")

    tariff = session.get(Tariff, pc.tariff_id)
    price = tariff.price_per_hour * data.hours

    if data.shown_price is not None and price != data.shown_price:
        raise HTTPException(409, "Тариф изменился. Обнови страницу и проверь цену.")

    booking = Booking(
        user_id=user.id,
        computer_id=pc.id,
        start_time=start,
        end_time=end,
        total_price=price
    )

    session.add(booking)
    session.commit()

    return {"price": price}

@router.get("/bookings", response_class=HTMLResponse)
def my_bookings(
    request: Request,
    user=Depends(require_user),
    session: Session = Depends(get_session)
):
    query = (
        select(Booking, Computer.number)
        .join(Computer)
        .where(Booking.user_id == user.id)
        .order_by(Booking.start_time.desc())
    )

    return templates.TemplateResponse(
        request=request,
        name="bookings.html",
        context={
            "bookings": session.execute(query).all(),
            "now": datetime.now(msk),
            "msk": msk
        }
    )

@router.post("/bookings/{booking_id}/cancel")
def cancel(
    booking_id: int,
    user=Depends(require_user),
    session: Session = Depends(get_session)
):
    query = (
        update(Booking)
        .where(
            Booking.id == booking_id,
            Booking.user_id == user.id,
            Booking.status == "active",
            Booking.start_time > func.now()
        )
        .values(status="cancelled")
    )

    session.execute(query)
    session.commit()

    return RedirectResponse("/bookings", status_code=303)
