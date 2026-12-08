from fastapi import APIRouter, Depends
import middleware
from . import forms, logic
from .models import UserSession

router = APIRouter()

@router.post('/login')
async def login(data: forms.UserForm):
    return await logic.login(data)

@router.post('/signup')
async def signup(data: forms.UserForm):
    return await logic.signup(data)

@router.post('/logout')
async def logout(session: UserSession = Depends(middleware.get_session)):
    await session.delete()
    return {"message": "Logged out successfully"}

@router.get('/')
async def get_info(user: str = Depends(middleware.get_user)):
    return await logic.get_info(user)

