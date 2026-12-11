# AquaReserve — Restaurant Reservations (Vibeathon MVP)

Teal-themed Flask app for table reservations, availability, and waiting list management.

## Stack

- Python 3 + Flask
- SQLite (`restaurant.db`, created on first run)
- HTML / CSS / JavaScript

## Setup (Windows CMD)

```cmd
cd C:\Users\stark\Desktop\vibeathon
python -m pip install -r requirements.txt
python app.py
```

Open **http://127.0.0.1:5000**

## Demo login

| Username | Password |
|----------|----------|
| `admin`  | `admin123` |

## Features

- Login / logout
- Dashboard with today’s stats
- Create, edit, and cancel reservations (SQLite)
- Table availability by date & time
- Waiting list — add guests, seat at a table, remove
- Customers and reports (bonus)
- Client + server validation with flash messages

## Sample data

Seeded automatically: 10 tables, 4 active reservations, 2 waiting-list guests.

## Deploy on Render (free)

1. Push code to GitHub branch **`main`** (already configured for Render).
2. Go to [render.com](https://render.com) → sign up / log in → **New +** → **Web Service**.
3. Connect **GitHub** → select repo **Stark-Vibe-a-thon** → branch **`main`**.
4. Settings:
   - **Runtime:** Python 3
   - **Build command:** `pip install -r requirements.txt`
   - **Start command:** `gunicorn app:app --bind 0.0.0.0:$PORT`
5. **Environment** → add variable `SECRET_KEY` (any long random string) — or use **Generate**.
6. Click **Create Web Service**. Wait for deploy (~2–5 min).
7. Open the URL Render gives you (e.g. `https://aquareserve.onrender.com`) → login `admin` / `admin123`.

**Optional:** **New +** → **Blueprint** → connect repo; Render reads `render.yaml` automatically.

> **Note:** On free tier, SQLite data may reset when the service redeploys or sleeps. Fine for demo; use Render persistent disk or PostgreSQL for production.