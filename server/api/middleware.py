from fastapi import Depends, Header, HTTPException, status
import jwt, os
from uuid import UUID
from modules.user.models import UserSession

def sign_jwt(data: dict):
    return jwt.encode(data, os.environ["SECRET"], algorithm="HS256")

async def get_session(authorization: str | None = Header(default=None)) -> UserSession:
    if not authorization:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail={"message": "Unauthorized access"})
    try:
        payload = jwt.decode(
            authorization, os.environ["SECRET"], algorithms=["HS256"],
            options={"require": ["uid", "jti", "exp"]},
        )
        user_uid = UUID(payload["uid"])
        session_uid = UUID(payload["jti"])
    except (jwt.InvalidTokenError, ValueError, TypeError, AttributeError):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail={"message": "Credential validation failed"})

    session = await UserSession.get_or_none(uid=session_uid, user__uid=user_uid)
    if session is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail={"message": "Session is no longer valid"})
    return session


async def get_user(session: UserSession = Depends(get_session)):
    user = await session.user
    return str(user.uid)
    

def check_admin(authorization: str | None = Header(default=None)):
    if not authorization:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail={"message": "Unauthorized access"})
    try:
        payload = jwt.decode(authorization, os.environ["SECRET"], algorithms=["HS256"])
        if payload.get("username") != os.environ["ADMIN_USERNAME"] or payload.get("password") != os.environ["ADMIN_PASSWORD"]:
            raise HTTPException(status.HTTP_403_FORBIDDEN, detail={"message": "Admin access required"})
    
    except jwt.InvalidTokenError:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail={"message": "Credential validation failed"})