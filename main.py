from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from dependencies import AccessError
from database import get_session
from routers import computers, auth, templates, admin, bookings

from fastapi.responses import RedirectResponse
from fastapi.exceptions import RequestValidationError
from fastapi.exception_handlers import request_validation_exception_handler

app = FastAPI(title="CyberSpace")
app.mount("/static", StaticFiles(directory=Path(__file__).parent / "static"), name="static")
app.include_router(computers.router)
app.include_router(auth.router)
app.include_router(admin.router)
app.include_router(bookings.router)


@app.get("/api/status")
def status(session: Session = Depends(get_session)):
    try:
        session.execute(text("SELECT 1"))
    except OperationalError:
        raise HTTPException(status_code=503, detail="База данных недоступна")
    return {"status": "ok"}

@app.exception_handler(RequestValidationError)
async def form_error(request, exc):
    if request.url.path == "/register":
        return auth.show_form(request, "Проверь логин, почту и длину пароля", 422)

    if request.url.path == "/login":
        return auth.show_form(request, "Проверь логин и пароль", 422)

    if request.url.path.startswith("/admin/"):
        return templates.TemplateResponse(
            request=request,
            name="error.html",
            context={"error": "Проверь значения в форме и попробуй снова.", "code": 422},
            status_code=422
        )

    return await request_validation_exception_handler(request, exc)

@app.exception_handler(AccessError)
def access_error(request: Request, exc: AccessError):
    if exc.status_code == 401:
        return RedirectResponse("/login", status_code=303)

    return templates.TemplateResponse(
        request=request,
        name="error.html",
        context={"error": exc.detail},
        status_code=exc.status_code
    )
