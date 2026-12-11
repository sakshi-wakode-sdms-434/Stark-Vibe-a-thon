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