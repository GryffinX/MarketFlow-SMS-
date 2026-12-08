# 📈 MarketFlow – Real-Time Stock Market Simulation

A real-time, multi-user stock market simulation platform designed for live event usage.
The system models dynamic stock behavior influenced by user transactions and synthetic market events, while ensuring consistent global state across concurrent users.

---

## 🚀 Overview

MarketFlow simulates a live trading environment where multiple users can:

* Buy and sell stocks in real time
* View dynamic price changes
* React to synthetic news events triggered by administrators
* Track portfolio holdings and transaction history

The system was tested during a live event with **100+ concurrent users**, requiring careful handling of real-time updates, state consistency, and transaction validation.

---

## 🏗️ Architecture

MarketFlow uses a two-service architecture:

* **API Service** – A stateless REST API built with FastAPI. Handles all client-facing requests (transactions, state retrieval, and real-time updates). Being stateless, it can be scaled horizontally without coordination overhead.
* **Engine Service** – A separate containerized service responsible for running the market simulation logic. It computes price changes, processes market events, and publishes updates to the API via Redis Pub-Sub.

Real-time updates flow as follows:

```
Engine → Redis Pub-Sub → API Service → FastChannels (WebSocket) → Client
```

This decoupling keeps the API layer clean and scalable while centralizing simulation logic in the Engine.

---

## ⚡ Real-Time Communication

* **REST APIs** → Initial state retrieval & transaction submission
* **FastChannels** → Live stock price updates & news event broadcasts
* Updates broadcast every ~2 seconds
* Server-side validation ensures consistent state across clients
* The stateless API service allows seamless horizontal scaling under load

---

## 🛠️ Tech Stack

* **Frontend:** React.js
* **Backend:** FastAPI
* **Real-Time:** FastChannels (WebSocket library)
* **Database:** PostgreSQL
* **Caching:** Redis
* **Pub-Sub / Inter-Service Events:** Redis Pub-Sub
* **Containerization:** Docker

---

## 📊 Design Tradeoffs

* **Stateless API for horizontal scalability** – The API service holds no local state, allowing multiple instances to run in parallel without consistency issues. All shared state lives in PostgreSQL and Redis.
* **Centralized Engine for simulation correctness** – Market logic runs in a single Engine service, avoiding the complexity of distributed simulation state. This prioritizes correctness over Engine-level scalability.
* **Redis Pub-Sub for loose coupling** – The Engine and API communicate exclusively through Redis, meaning neither service needs direct knowledge of the other. This also makes it straightforward to swap or scale either service independently.
* **FastChannels over native WebSockets** – Using FastChannels instead of FastAPI's native WebSocket support gives better broadcast performance to multiple clients simultaneously.
* **Accepted tradeoff:** The Engine remains a single instance. Scaling it horizontally would require partitioning simulation state, which was out of scope for the current event-driven use case.

---

## 💻 Local Setup

### Prerequisites

* Docker and the Docker Compose CLI

### 1. Clone and start the containers

```sh
git clone https://github.com/GryffinX/MarketFlow-SMS-.git
cd MarketFlow-SMS-
docker compose up -d
```

This starts the services `client`, `api`, `engine`, `cache` (Redis) and `db` (PostgreSQL). The first start takes a minute while dependencies install. Follow the logs with `docker compose logs -f api`.

### 2. Create the database tables

Run the migrations inside the `api` container:

```sh
docker compose exec api tortoise -c lib.db.TORTOISE_ORM migrate
```

### 3. Seed the test stocks

Open a Python shell in the `api` container:

```sh
docker compose exec api python3
```

Then run the following. Tortoise must be initialised before any model is used:

```python
import asyncio
from tortoise import Tortoise
from lib.db import TORTOISE_ORM
from lib.test import create_test_stocks

async def main():
    await Tortoise.init(config=TORTOISE_ORM)
    await create_test_stocks()
    await Tortoise.close_connections()

asyncio.run(main())
```

This creates *Apple Inc.*, *Amazon* and *Google*. Run it only once; running it again creates duplicates.

### 4. Create user accounts

Users can sign up at `http://localhost:3000`. To create test accounts in bulk, run this in the same Python shell as step 3:

```python
from modules.user.models import User

USERS = {"alice": "alice123", "bob": "bob123", "carol": "carol123"}

async def create_users():
    await Tortoise.init(config=TORTOISE_ORM)
    for name, pw in USERS.items():
        user = User(username=name, password=pw)  # password is hashed with bcrypt
        user.verified = True                     # unverified users cannot trade
        await user.save()
    await Tortoise.close_connections()

asyncio.run(create_users())
```

New users start with a balance of 100000. Accounts created through sign-up must be verified by an admin before they can trade.

User logins expire after 8 hours. Logging out invalidates that login on the server without ending other logins. After upgrading, run the migrations and sign in again; older user tokens are no longer accepted.

### 5. Run the market

Open `http://localhost:3000/admin` and log in with the admin credentials from `compose.yaml` (default `admin` / `admin`). From the admin panel you can:

* **Start or stop the market.** Prices update every ~2 seconds while it is running.
* **Trigger chart patterns or price shocks** on a stock. The market must be running.
* **Manage accounts:** create users, change passwords and balances, verify, suspend or delete them.
* **Add new stocks** with a starting price.
* **Broadcast news.**

Then open `http://localhost:3000` to trade.

### Admin API

Every admin action is also available over REST. Log in to get a token and send it as-is in the `Authorization` header (no `Bearer` prefix):

| Action | Request |
| --- | --- |
| Admin login | `POST /admin/login` `{"username": "...", "password": "..."}` |
| Market status / start / stop | `GET` / `POST` / `DELETE /admin/stock` |
| List stocks (to get IDs) | `GET /stocks/` |
| Add a stock | `POST /admin/stocks` `{"name": "Tesla", "price": 5000}` |
| Trigger pattern | `POST /admin/patterns` `{"events": [{"id": "<stock_id>", "pattern": "double_top"}]}` |
| Price shock | `POST /admin/events` `{"events": [{"id": "<stock_id>", "to": 6500, "duration": 20}]}` |
| List users | `GET /admin/user` |
| Create account | `POST /admin/account` `{"username": "...", "password": "...", "balance": 100000, "verified": true}` |
| Change password / balance | `PATCH /admin/account/{username}` `{"password": "...", "balance": 50000}` (either field) |
| Delete account | `DELETE /admin/account/{username}` |
| Verify / suspend a user | `PUT` / `DELETE /admin/user/{username}` |
| Verify / suspend several users | `PUT` / `DELETE /admin/user` `{"users": ["alice", "bob"]}` |
| Broadcast news | `POST /admin/news` `{"message": "..."}` |

Available patterns: `bullish_flag`, `bearish_flag`, `bullish_pennant`, `bearish_pennant`, `double_top`, `double_bottom`, `head_and_shoulders`, `inverse_head_and_shoulders`, `rising_wedge`, `falling_wedge`, `rectangle`, `cup_and_handle`, `inverted_cup_and_handle`.

The API runs at `http://localhost:8000`. The full spec is in `Marketflow.openapi.json`.

---

## 🌐 Deployment (free: Render + Vercel)

The backend runs on [Render](https://render.com)'s free tier from the `render.yaml` Blueprint, and the React client runs on [Vercel](https://vercel.com)'s free Hobby plan. Neither needs a payment method.

### 1. Backend on Render

1. In the Render dashboard, choose **New → Blueprint**, connect GitHub, and select this repository (branch `master`).
2. Fill in the values Render asks for:
   * `ADMIN_USERNAME` / `ADMIN_PASSWORD`: credentials for the admin panel
   * `ENGINE_HOST`: `https://marketflow-engine.onrender.com`
3. Click **Deploy Blueprint**. It creates `marketflow-db` (Postgres), `marketflow-cache` (Key Value), `marketflow-engine` and `marketflow-api`.
4. Open **marketflow-engine** and check its URL at the top of the page. If Render added a suffix (for example `marketflow-engine-ab12.onrender.com`), set `ENGINE_HOST` to that URL under **marketflow-api → Environment** and save.
5. Check `https://<api-url>/health`. It should show `{"status":"ok"}`.

`SECRET` and `ENGINE_KEY` are generated automatically. `ENGINE_KEY` stops anyone except the API from controlling the engine's public URL.

### 2. Client on Vercel

1. Import this repository at **vercel.com/new** and set **Root Directory** to `client`. Vercel detects Vite automatically.
2. Under **Environment Variables**, add:
   ```
   VITE_HOST=marketflow-api.onrender.com   # API host only: no https://, no trailing slash
   VITE_PROD=true                          # use https:// and wss://
   ```
3. Deploy. These variables are baked in at build time, so redeploy whenever they change.

### 3. Keep the backend awake during the event

Free Render services sleep after **15 minutes without incoming requests**. If the engine sleeps, the market stops.

1. Create a free account on an uptime monitor such as [UptimeRobot](https://uptimerobot.com).
2. Add two HTTP monitors with a **5-minute** interval:
   * `https://<engine-url>/health`
   * `https://<api-url>/health`
3. Turn them on a few hours before the event and pause them afterwards. Render gives 750 free hours a month, and two services awake around the clock would use about 1488.

### 4. Prepare the event

Open `https://<your-app>.vercel.app/admin` and log in:

1. **Stocks:** add the stocks to trade.
2. **Users:** create participant accounts, or let people sign up and verify them.
3. **Market Control:** start the market when the event begins.

### Free-tier limits

* **Postgres expires 30 days after creation** and is deleted 14 days after that. Create the Blueprint within a month of the event.
* **Sleeping services take about a minute to wake.** After a wake-up or a Render restart (which can happen at any time on the free tier), check **Market Control** and start the market again if it is halted.
* **Deploys stop the market.** Auto-deploy is turned off; deploy manually, and never during the event.
* **The cache is not persisted.** That's fine: it only holds live prices, which the engine rebuilds from Postgres.
