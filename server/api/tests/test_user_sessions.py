import os
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import httpx
import jwt
from fastapi import FastAPI
from tortoise import Tortoise

with patch.dict(os.environ, {"DB_URL": "sqlite://:memory:"}):
    from modules.user.views import router


class UserSessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        secret = patch.dict(os.environ, {"SECRET": "test-secret-for-user-session-validation"})
        secret.start()
        self.addCleanup(secret.stop)
        await Tortoise.init(
            db_url="sqlite://:memory:",
            modules={
                "user": ["modules.user.models"],
                "stock": ["modules.stock.models"],
                "transaction": ["modules.transaction.models"],
            },
            use_tz=True,
        )
        await Tortoise.generate_schemas()
        app = FastAPI()
        app.include_router(router, prefix="/user")
        self.client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")

    async def asyncTearDown(self):
        await self.client.aclose()
        await Tortoise.close_connections()

    async def test_logout_revokes_only_current_session(self):
        credentials = {"username": "alice", "password": "password"}
        first = (await self.client.post("/user/signup", json=credentials)).json()["token"]
        second = (await self.client.post("/user/login", json=credentials)).json()["token"]
        self.assertNotEqual(first, second)
        payload = jwt.decode(first, os.environ["SECRET"], algorithms=["HS256"])
        lifetime = payload["exp"] - datetime.now(timezone.utc).timestamp()
        self.assertTrue(8 * 3600 - 5 <= lifetime <= 8 * 3600)

        response = await self.client.get("/user/", headers={"Authorization": first})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual((await self.client.post("/user/logout", headers={"Authorization": first})).status_code, 200)
        self.assertEqual((await self.client.get("/user/", headers={"Authorization": first})).status_code, 401)
        self.assertEqual((await self.client.get("/user/", headers={"Authorization": second})).status_code, 200)

    async def test_expired_and_legacy_tokens_are_rejected(self):
        token = (await self.client.post("/user/signup", json={"username": "alice", "password": "password"})).json()["token"]
        payload = jwt.decode(token, os.environ["SECRET"], algorithms=["HS256"])
        legacy = jwt.encode({"uid": payload["uid"]}, os.environ["SECRET"], algorithm="HS256")
        payload["exp"] = datetime.now(timezone.utc) - timedelta(seconds=1)
        expired = jwt.encode(payload, os.environ["SECRET"], algorithm="HS256")
        for invalid in (legacy, expired):
            self.assertEqual((await self.client.get("/user/", headers={"Authorization": invalid})).status_code, 401)
            self.assertEqual((await self.client.post("/user/logout", headers={"Authorization": invalid})).status_code, 401)
