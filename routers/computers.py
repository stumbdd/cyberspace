from fastapi import APIRouter, Request, Depends
from fastapi.responses import HTMLResponse
from routers import templates
from dependencies import get_user

from sqlalchemy import select
from sqlalchemy.orm import Session
from database import get_session
from models import Tariff, Computer

from datetime import date, datetime
from services import get_period, busy_pcs, msk

router = APIRouter()

@router.get("/computers", response_class=HTMLResponse, dependencies=[Depends(get_user)])
def computers(request: Request, session: Session = Depends(get_session)):
    tariffs = session.scalars(
        select(Tariff).order_by(Tariff.price_per_hour)
    ).all()

    pcs = session.scalars(
        select(Computer).order_by(Computer.number)
    ).all()

    return templates.TemplateResponse(
        request=request,
        name="computers.html",
        context={
            "tariffs": tariffs,
            "pcs": pcs,
            "today": datetime.now(msk).date()
        }
    )

@router.get("/", response_class=HTMLResponse)
def home(request: Request,
         user=Depends(get_user),
         session: Session = Depends(get_session)
):
    tariffs = session.scalars(
        select(Tariff).order_by(Tariff.price_per_hour)
    ).all()

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "user": user,
            "tariffs": tariffs
        }
    )


@router.get("/api/availability")
def availability(
    day: date,
    hour: int,
    hours: int,
    session: Session = Depends(get_session)
):
    start, end = get_period(day, hour, hours)

    query = select(Computer.id).where(
        Computer.is_active,
        Computer.id.not_in(busy_pcs(start, end))
    )

    return {"free": session.scalars(query).all()}
