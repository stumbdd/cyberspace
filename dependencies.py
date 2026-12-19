from fastapi import Depends, Request, HTTPException
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from database import get_session
from models import Users, UserSession
from security import hash_token

class AccessError(HTTPException):
    pass

def get_user(request: Request,
             session: Session = Depends(get_session)):
    token = request.cookies.get("token")
    if not token:
        return None

    query = select(Users).join(UserSession).where(
        UserSession.token_hash == hash_token(token),
        UserSession.expires_at > func.now()
    )

    user = session.scalar(query)
    request.state.user = user
    return user

def require_user(user=Depends(get_user)):
    if user is None:
        raise AccessError(401)

    return user

def require_admin(user=Depends(require_user)):
    if user.role != "admin":
        raise AccessError(403, "Доступ только для админа")

    return user
