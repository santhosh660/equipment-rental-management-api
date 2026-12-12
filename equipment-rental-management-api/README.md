# Equipment Rental Management API

A REST API built with **Python, FastAPI and SQLite** for a fictional equipment rental shop. It manages equipment inventory, checks availability, creates bookings and cancels bookings.

## Features

- Create, list, view and update equipment.
- Create and list rental bookings.
- Check equipment availability for a date range.
- Reject overlapping bookings that exceed available stock.
- Cancel a booking; cancelled bookings no longer reserve stock.
- Persist data in SQLite, including across application restarts.
- Protect every write endpoint with an API key.
- Return consistent JSON error responses.
- Interactive API documentation at `/docs`.

## Requirements

- Python 3.10+
- pip

## Run locally

```bash
# 1. Create and activate a virtual environment
python -m venv .venv

# Windows PowerShell
.venv\Scripts\Activate.ps1

# macOS/Linux
source .venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Set the API key (PowerShell)
$env:API_KEY="my-test-key"

# macOS/Linux
export API_KEY="my-test-key"

# 4. Start the API
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/docs` to test the endpoints. The SQLite database file `equipment_rental.db` is created automatically in the project folder.

> The default development key is `dev-secret-change-me`. Set your own `API_KEY` before using the API outside a local demo.

## API endpoints

All dates use `YYYY-MM-DD`. Date ranges are **start-inclusive and end-exclusive**: a booking from 2026-12-20 to 2026-12-23 reserves the equipment for the 20th, 21st and 22nd.

| Method | Endpoint | Purpose | API key |
|---|---|---|---|
| GET | `/health` | Health check | No |
| POST | `/equipment` | Create equipment | Yes |
| GET | `/equipment` | List equipment | No |
| GET | `/equipment/{equipment_id}` | Get one item | No |
| PUT | `/equipment/{equipment_id}` | Update equipment | Yes |
| GET | `/availability?equipment_id=1&start_date=2026-12-20&end_date=2026-12-23&quantity=1` | Check availability | No |
| POST | `/bookings` | Create booking | Yes |
| GET | `/bookings` | List bookings | No |
| POST | `/bookings/{booking_id}/cancel` | Cancel booking | Yes |

For every protected request, add this HTTP header:

```text
X-API-Key: my-test-key
```

### Example request bodies

Create equipment:

```json
{
  "name": "Power Drill",
  "category": "Tools",
  "description": "Cordless drill for construction work",
  "total_stock": 5,
  "daily_rate": 250
}
```

Create booking:

```json
{
  "equipment_id": 1,
  "customer_name": "Asha Patel",
  "start_date": "2026-12-20",
  "end_date": "2026-12-23",
  "quantity": 2
}
```

Update equipment:

```json
{
  "total_stock": 6,
  "daily_rate": 275
}
```

## Booking and stock rules

1. Equipment stock must be greater than zero; booking quantity must be greater than zero.
2. The end date must be later than the start date.
3. Two bookings overlap when the first booking starts before the second ends and ends after the second starts.
4. The API rejects a booking if the maximum already-booked quantity during any part of the requested period, plus the requested quantity, is greater than total stock.
5. Cancelling a booking changes its status to `cancelled`; cancelled bookings do not count against availability.
6. Equipment stock cannot be updated below the maximum quantity already reserved by confirmed bookings.

## Error response format

Errors use this consistent structure:

```json
{
  "error": {
    "code": "INSUFFICIENT_STOCK",
    "message": "Booking rejected because it would exceed available stock.",
    "details": {
      "total_stock": 2,
      "maximum_already_booked": 2,
      "requested_quantity": 1
    }
  }
}
```

Common status codes: `401` unauthorized, `404` not found, `409` booking/stock conflict, and `422` invalid input.

## Run tests

```bash
pytest -v
```

The tests cover equipment creation/listing, write protection, booking conflict rejection, cancellation restoring availability and invalid date ranges.

## Suggested GitHub upload

1. Create a new repository on GitHub, for example `equipment-rental-management-api`.
2. Extract this project ZIP.
3. Open a terminal in the extracted project folder.
4. Run:

```bash
git init
git add .
git commit -m "Build equipment rental management API"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/equipment-rental-management-api.git
git push -u origin main
```

Replace `YOUR-USERNAME` with your GitHub username.

## Technology stack

- Python 3
- FastAPI (REST API framework)
- SQLAlchemy (database ORM)
- SQLite (persistent relational database)
- Pydantic (request validation)
- Pytest and HTTPX (automated API tests)
