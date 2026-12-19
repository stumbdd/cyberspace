from typing import Annotated
from datetime import datetime, timedelta, UTC
from secrets import token_urlsafe
from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import select, delete
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from database import get_session
from dependencies import get_user
from models import Users, UserSession
from routers import templates
from schemas import RegisterForm, LoginForm
from security import hash_password, check_password, hash_token


router = APIRouter(dependencies=[Depends(get_user)])

def show_form(request, error=None, code=200):
    return templates.TemplateResponse(
        request=request,
        name="login.html" if request.url.path == "/login" else "register.html",
        context={"error": error},
        status_code=code
    )

@router.get("/register", response_class=HTMLResponse)
def register_form(request: Request):
    return show_form(request)

@router.post("/register")
def register(
    request: Request,
    data: Annotated[RegisterForm, Form()],
    session: Session = Depends(get_session)
):
    if data.password != data.confirm:
        return show_form(request, "Пароли не совпадают", 422)

    user = Users(
        username=data.username,
        email=data.email,
        password_hash=hash_password(data.password)
    )

    session.add(user)

    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        return show_form(request, "Логин или почта уже заняты", 409)

    return RedirectResponse("/login", status_code=303)

@router.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    return show_form(request)

@router.post("/login")
def login_form(
    request: Request,
    data: Annotated[LoginForm, Form()],
    session: Session = Depends(get_session)
):
    user = session.scalar(
        select(Users).where(Users.username == data.username)
    )

    if user is None or not check_password(data.password, user.password_hash):
        return show_form(request, "Неверный логин или пароль", 401)

    token = token_urlsafe(32)
    lifetime = timedelta(days=7)

    session.add(UserSession(
        user_id=user.id,
        token_hash=hash_token(token),
        expires_at=datetime.now(UTC) + lifetime
    ))

    session.commit()

    response = RedirectResponse("/", status_code=303)

    response.set_cookie(
        key="token",
        value=token,
        max_age=int(lifetime.total_seconds()),
        httponly=True,
        samesite='lax'
    )

    return response

@router.post("/logout")
def logout(request: Request, session: Session = Depends(get_session)):
    token = request.cookies.get("token")
    if token:
        session.execute(
            delete(UserSession).where(
                UserSession.token_hash == hash_token(token)
            )
        )
        session.commit()

    response = RedirectResponse("/", status_code=303)
    response.delete_cookie("token")

    return response
