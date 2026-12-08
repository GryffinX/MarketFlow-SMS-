import jwt, os, json
from datetime import datetime, timedelta, timezone
from fastapi import HTTPException
from tortoise.exceptions import IntegrityError
from tortoise.transactions import in_transaction

from . import models, forms
from modules.stock import models as stock_models
from modules.transaction import models as transaction_models

async def create_session(user: models.User):
    now = datetime.now(timezone.utc)
    await models.UserSession.filter(expires_at__lte=now).delete()
    session = await models.UserSession.create(user=user, expires_at=now + timedelta(hours=8))
    return jwt.encode({
        "uid": user.uid.hex,
        "jti": session.uid.hex,
        "exp": session.expires_at,
    }, os.environ['SECRET'], algorithm='HS256')


async def login(data: forms.UserForm):
    user = await models.User.get_or_none(username=data.username)
    if not user: raise HTTPException(404, detail={"message": "Username not found!"})
    if not user.verify(data.password): raise HTTPException(401, detail={"message": "Incorrect password"})

    return {"token": await create_session(user)}


async def signup(data: forms.UserForm):
    try:
        async with in_transaction():
            user = models.User(username=data.username, password=data.password)
            await user.save()
            token = await create_session(user)
        return {"token": token}
    
    except IntegrityError:
        raise HTTPException(400, detail={"message": "Username already taken!"})

    
async def get_info(user_id: str):
    user = await models.User.get_or_none(uid=user_id)
    if not user: raise HTTPException(404, detail={"message": "User not found!"})

    holdings = await transaction_models.Holding.filter(user=user).all().prefetch_related('stock')
    return {
        "balance": user.balance,
        "owned": dict([
            (holding.stock.uid.hex, {
                "avg_price": holding.avg_price,
                "quantity": holding.quantity
            }) for holding in holdings
        ])
    }


async def get_portfolio(user_id: str, user_model: models.User | None = None):
    user = await models.User.get(uid=user_id) if user_model is None else user_model

    holdings = await transaction_models.Holding.filter(user=user).all().prefetch_related('stock')

    res = user.balance
    for holding in holdings:
        entry = await stock_models.StockEntry.filter(stock=holding.stock).order_by('-timestamp')
        res += (holding.quantity * entry[0].close)
    return (res, user.balance)