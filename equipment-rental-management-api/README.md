# Equipment Rental Management System – REST API

A full-stack **Equipment Rental Management System** built with **Python 3.10, FastAPI, SQLAlchemy, SQLite, Pydantic, HTML5, CSS3, JavaScript, and Bootstrap 5**. It provides a clean REST API with Swagger/ReDoc documentation and a responsive admin dashboard for managing rental equipment inventory, checking date-range stock availability, creating rental bookings, and handling cancellations.

---

## 1. Project Introduction

Equipment rental shops (such as tool, camera, audio, and event gear providers) need an accurate, reliable system to track inventory levels, prevent double-booking, calculate rental charges, and manage customer reservations. This project implements a production-structured REST API backed by a persistent SQLite relational database and paired with an interactive Bootstrap 5 web dashboard.

---

## 2. Problem Statement

Manual spreadsheets or paper logs frequently lead to:
- **Overbooking:** Accepting overlapping reservations that exceed physical stock.
- **Inaccurate Availability:** Failing to restore stock immediately when a customer cancels.
- **Inconsistent Pricing & Records:** Manual calculation mistakes and lost history after restarts.
- **Unprotected Changes:** Lack of access control on inventory and booking modifications.

---

## 3. Project Objectives

1. Build a modular REST API using **FastAPI** following clean layered architecture (routers, services, models, schemas, security, error handling).
2. Store equipment and booking records persistently in **SQLite** using **SQLAlchemy 2.0 ORM**.
3. Enforce strict **date-range overlap and stock availability** rules so confirmed reservations never exceed total stock.
4. Automatically compute **total rental amount** (`days * daily_rate * quantity`) and restore availability upon cancellation.
5. Protect all write endpoints (`POST`, `PUT`, `DELETE`) using an environment-configured `X-API-Key`.
6. Provide a modern, responsive **Bootstrap 5 Admin Dashboard** connected directly to the live FastAPI backend.
7. Verify every requirement with an automated **Pytest** suite, **Swagger UI**, **ReDoc**, and a **Postman** collection.

---

## 4. Technologies Used

| Layer | Technologies |
|---|---|
| **Backend** | Python 3.10, FastAPI, Uvicorn, SQLAlchemy 2.0, Pydantic v2, python-dotenv |
| **Database** | SQLite (`equipment_rental.db`) with foreign keys & check constraints |
| **Frontend** | HTML5, CSS3, Vanilla JavaScript (ES6+), Bootstrap 5.3, Bootstrap Icons |
| **Testing** | Pytest, FastAPI `TestClient` (HTTPX), Swagger UI, Postman |
| **Environment** | Windows 10/11, Visual Studio Code, Git & GitHub |

---

## 5. System Architecture

```text
+---------------------------------------------------------------+
|             Frontend Dashboard (Bootstrap 5 + JS)             |
|        http://127.0.0.1:8000/  |  Swagger: /docs  |  /redoc   |
+------------------------------+--------------------------------+
                               | HTTP / JSON (+ X-API-Key)
                               v
+---------------------------------------------------------------+
|                 FastAPI Application (app/main.py)             |
|  - CORS & Static File Serving   - Global Error Handlers       |
|  - Routers: dashboard, equipment, availability, bookings      |
+------------------------------+--------------------------------+
                               |
          +--------------------+--------------------+
          v                                         v
+-------------------+                     +---------------------+
|  Security Layer   |                     |   Service Layer     |
|  app/security.py  |                     |  app/services/      |
|  (X-API-Key auth) |                     |  - equipment.py     |
+-------------------+                     |  - booking.py       |
                                          |  - availability.py  |
                                          +----------+----------+
                                                     |
                                                     v
                                          +---------------------+
                                          |   SQLAlchemy ORM    |
                                          |   app/models.py     |
                                          |   app/database.py   |
                                          +----------+----------+
                                                     |
                                                     v
                                          +---------------------+
                                          |  SQLite Database    |
                                          | equipment_rental.db |
                                          +---------------------+
```

---

## 6. Project Folder Structure

```text
equipment-rental-management-api/
├── app/
│   ├── __init__.py
│   ├── main.py                 # FastAPI app, lifespan init, static frontend, health route
│   ├── database.py             # SQLAlchemy engine, SessionLocal, SQLite pragmas, sample seeding
│   ├── models.py               # Equipment and Booking ORM models & constraints
│   ├── schemas.py              # Pydantic v2 request/response validation schemas
│   ├── security.py             # API key authentication dependency (X-API-Key)
│   ├── errors.py               # Standardized JSON exception handlers (400..500)
│   ├── routers/
│   │   ├── __init__.py
│   │   ├── equipment.py        # /equipment CRUD routes
│   │   ├── bookings.py         # /bookings create, list, get, cancel routes
│   │   ├── availability.py     # /availability route
│   │   └── dashboard.py        # /dashboard summary route
│   └── services/
│       ├── __init__.py
│       ├── equipment.py        # Equipment business rules & validation
│       ├── booking.py          # Booking creation, cancellation & dashboard stats
│       └── availability.py     # Sweep-line overlap & stock calculation engine
├── frontend/
│   ├── index.html              # Responsive Admin Dashboard UI
│   ├── css/
│   │   └── styles.css          # Blue & white dashboard styling
│   └── js/
│       └── app.js              # Live REST API integration
├── tests/
│   └── test_api.py             # 13 automated Pytest test cases
├── docs/
│   └── screenshots/            # Application & Swagger UI screenshots
├── .env.example                # Sample environment variables
├── .gitignore                  # Excludes venv, __pycache__, .env, *.db
├── IMPLEMENTATION_NOTES.md     # Detailed technical architecture notes
├── postman_collection.json     # Postman v2.1 API collection
├── requirements.txt            # Python dependencies
├── start_server.ps1            # One-step Windows PowerShell launcher
└── README.md
```

---

## 7. Database Design

SQLite automatically creates `equipment_rental.db` on startup with two related tables (`Equipment` **1 : N** `Bookings`):

### `equipment` Table
| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | Integer | Primary Key, Unique | Unique equipment identifier |
| `name` | String(120) | Not Null | Equipment title |
| `category` | String(80) | Not Null | Equipment category |
| `description` | String(500) | Default `""` | Equipment details |
| `total_stock` | Integer | Not Null, `>= 0` | Total physical units owned |
| `daily_rate` | Float | Not Null, `>= 0` | Daily rental price |
| `availability_status` | String(20) | Not Null, Default `'available'` | `available`, `maintenance`, or `unavailable` |
| `created_at` | DateTime | Default UTC now | Record creation timestamp |

### `bookings` Table
| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | Integer | Primary Key, Unique | Unique booking identifier |
| `equipment_id` | Integer | Foreign Key -> `equipment.id` (`RESTRICT`) | Reserved equipment |
| `customer_name` | String(120) | Not Null | Customer full name |
| `customer_email` | String(160) | Not Null, Default `""` | Customer email address |
| `start_date` | Date | Not Null | Rental start date (inclusive) |
| `end_date` | Date | Not Null | Rental return date (exclusive) |
| `quantity` | Integer | Not Null, `> 0` | Number of units booked |
| `total_amount` | Float | Not Null, `>= 0` | Calculated rental total |
| `status` | String(20) | Not Null, Default `'confirmed'` | `confirmed` or `cancelled` |
| `created_at` | DateTime | Default UTC now | Booking timestamp |

---

## 8. API Endpoint Documentation

> **Date Interval Rule:** All date ranges use `YYYY-MM-DD` and are **start-inclusive, end-exclusive** (`[start_date, end_date)`). A booking from `2026-12-20` to `2026-12-23` reserves the item for the 20th, 21st, and 22nd (3 days), making it free again on the 23rd.
>
> **Authentication:** All write endpoints require the HTTP header `X-API-Key: <your-api-key>`. Missing header returns `401`; invalid key returns `403`.

| Method | Endpoint | Auth | Description | Success Code |
|---|---|---|---|---|
| `GET` | `/health` | Public | Service health check | `200` |
| `GET` | `/dashboard` | Public | Summary metrics and recent bookings | `200` |
| `POST` | `/equipment` | `X-API-Key` | Add new equipment | `201` |
| `GET` | `/equipment` | Public | List equipment (supports `?category=` & `?search=`) | `200` |
| `GET` | `/equipment/{equipment_id}` | Public | Get single equipment item | `200` |
| `PUT` | `/equipment/{equipment_id}` | `X-API-Key` | Update equipment details/stock/status | `200` |
| `DELETE` | `/equipment/{equipment_id}` | `X-API-Key` | Delete equipment (if no confirmed bookings) | `200` |
| `GET` | `/availability` | Public | Check stock & cost for dates (`equipment_id`, `start_date`, `end_date`, `quantity`) | `200` |
| `POST` | `/bookings` | `X-API-Key` | Create a new rental booking | `201` |
| `GET` | `/bookings` | Public | List bookings (supports `?status=` & `?equipment_id=`) | `200` |
| `GET` | `/bookings/{booking_id}` | Public | Get single booking by ID | `200` |
| `POST` | `/bookings/{booking_id}/cancel` | `X-API-Key` | Cancel booking and restore stock | `200` |

### Endpoint Details & Error Responses

- **`POST /equipment`**
  - **Request Body:** `name`, `category`, `description` (optional), `total_stock` (`> 0`), `daily_rate` (`>= 0`), `availability_status` (optional, default `"available"`)
  - **Expected Response (`201 Created`):** Full equipment object with `id`, `available_stock`, `created_at`
  - **Errors:** `401`/`403` Unauthorized, `422` Validation Error

- **`PUT /equipment/{equipment_id}`**
  - **Request Body:** Any subset of `name`, `category`, `description`, `total_stock`, `daily_rate`, `availability_status`
  - **Expected Response (`200 OK`):** Updated equipment object
  - **Errors:** `400` Empty update, `401`/`403` Unauthorized, `404` Not found, `409` Stock below confirmed bookings, `422` Validation Error

- **`DELETE /equipment/{equipment_id}`**
  - **Expected Response (`200 OK`):** `{"message": "...", "id": 1}`
  - **Errors:** `401`/`403` Unauthorized, `404` Not found, `409` Active confirmed bookings exist

- **`GET /availability?equipment_id=1&start_date=2026-12-20&end_date=2026-12-23&quantity=2`**
  - **Query Parameters:** `equipment_id` (`>0`), `start_date`, `end_date`, `quantity` (default `1`)
  - **Expected Response (`200 OK`):** `total_stock`, `booked_quantity`, `available_quantity`, `is_available`, `days`, `estimated_total_amount`
  - **Errors:** `404` Equipment not found, `422` Invalid date range (`end_date <= start_date`)

- **`POST /bookings`**
  - **Request Body:** `equipment_id`, `customer_name`, `customer_email`, `start_date`, `end_date`, `quantity`
  - **Expected Response (`201 Created`):** Booking record with computed `days`, `total_amount`, and `status: "confirmed"`
  - **Errors:** `401`/`403` Unauthorized, `404` Equipment not found, `409` `INSUFFICIENT_STOCK` or `EQUIPMENT_UNAVAILABLE`, `422` Invalid dates/fields

- **`POST /bookings/{booking_id}/cancel`**
  - **Expected Response (`200 OK`):** Updated booking with `status: "cancelled"`
  - **Errors:** `401`/`403` Unauthorized, `404` Booking not found, `409` Already cancelled

### Consistent Error Format
```json
{
  "error": {
    "code": "INSUFFICIENT_STOCK",
    "message": "Booking rejected because it would exceed available stock.",
    "details": {
      "total_stock": 2,
      "maximum_already_booked": 2,
      "available_stock": 0,
      "requested_quantity": 1
    }
  }
}
```

---

## 9. Installation & VS Code Execution (Windows PowerShell)

### Option A: Step-by-Step in VS Code Terminal

1. **Open the project folder in VS Code:**
   Open `d:\equipment rental\equipment-rental-management-api` in Visual Studio Code (`File -> Open Folder...`).
2. **Open a PowerShell terminal** (`Ctrl + ~`) and run:

```powershell
# 1. Create Python 3.10 virtual environment
python -m venv .venv

# 2. Activate virtual environment
.venv\Scripts\Activate.ps1

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment variables (or copy .env.example to .env)
$env:API_KEY = "dev-secret-change-me"
$env:DATABASE_URL = "sqlite:///./equipment_rental.db"

# 5. Start the FastAPI server (auto-initializes SQLite DB & seeds sample data)
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

### Option B: One-Command Launcher Script
```powershell
.\start_server.ps1
```

### Option C: VS Code Built-in Run / Tasks
1. Open `d:\equipment rental\equipment-rental-management-api` in VS Code.
2. Press **`F5`** (uses `.vscode/launch.json`) to launch and debug the FastAPI server, **or** open `Terminal -> Run Task...` and choose **`Start FastAPI Server`** or **`Run Pytest Suite`** (`.vscode/tasks.json`).

### Application URLs
- **Frontend Web Dashboard:** `http://127.0.0.1:8000`
- **Swagger UI Documentation:** `http://127.0.0.1:8000/docs`
- **ReDoc Documentation:** `http://127.0.0.1:8000/redoc`

> **Local Demo Key:** When testing write actions in the Frontend UI, click **Demo Key** (`dev-secret-change-me`) or enter the value you configured in `API_KEY` / `.env`. Never commit `.env` or production keys to GitHub.

---

## 10. Running Automated Tests

Run all 13 Pytest tests from `equipment-rental-management-api`:

```powershell
python -m pytest -v
```

Test coverage includes:
1. Adding new equipment (`POST /equipment`)
2. Fetching all equipment and filtering (`GET /equipment`)
3. Fetching equipment by ID and 404 handling (`GET /equipment/{id}`)
4. Updating and deleting equipment (`PUT` / `DELETE /equipment/{id}`)
5. Creating a booking and fetching by ID (`POST /bookings`, `GET /bookings/{id}`)
6. Checking equipment availability (`GET /availability`)
7. Rejecting bookings exceeding total stock (`409 INSUFFICIENT_STOCK`)
8. Rejecting overlapping bookings exceeding stock while allowing adjacent dates
9. Rejecting invalid booking date ranges (`422 VALIDATION_ERROR`)
10. Cancelling bookings and rejecting duplicate cancellations (`409 ALREADY_CANCELLED`)
11. Restoring available stock after cancellation
12. Rejecting unauthorized write requests (`401 UNAUTHORIZED` / `403 FORBIDDEN`)
13. Verifying SQLite persistence across application restart + serving `/dashboard`, `/docs`, `/redoc`, and `/`

---

## 11. Sample API Requests (PowerShell)

```powershell
$headers = @{ "X-API-Key" = "dev-secret-change-me" }

# Create Equipment
Invoke-RestMethod -Uri "http://127.0.0.1:8000/equipment" -Method Post -Headers $headers -ContentType "application/json" -Body '{
  "name": "Bosch Laser Level",
  "category": "Power Tools",
  "description": "Self-leveling cross-line laser",
  "total_stock": 3,
  "daily_rate": 22.50,
  "availability_status": "available"
}'

# Check Availability
Invoke-RestMethod -Uri "http://127.0.0.1:8000/availability?equipment_id=1&start_date=2026-12-20&end_date=2026-12-23&quantity=2" -Method Get

# Create Booking
Invoke-RestMethod -Uri "http://127.0.0.1:8000/bookings" -Method Post -Headers $headers -ContentType "application/json" -Body '{
  "equipment_id": 1,
  "customer_name": "Asha Patel",
  "customer_email": "asha.patel@example.com",
  "start_date": "2026-12-20",
  "end_date": "2026-12-23",
  "quantity": 2
}'

# Cancel Booking
Invoke-RestMethod -Uri "http://127.0.0.1:8000/bookings/1/cancel" -Method Post -Headers $headers
```

You can also import `postman_collection.json` directly into **Postman** to test every endpoint.

---

## 12. Application Screenshots

### Admin Dashboard
![Admin Dashboard](docs/screenshots/01_dashboard.png)

### Equipment Inventory
![Equipment Inventory](docs/screenshots/02_equipment_inventory.png)

### Check Availability
![Check Availability](docs/screenshots/04_check_availability.png)

### Book Equipment
![Book Equipment](docs/screenshots/05_book_equipment.png)

### Manage Bookings & Cancellation
![Manage Bookings](docs/screenshots/03_manage_bookings.png)

### Interactive Swagger Documentation (`/docs`)
![Swagger UI](docs/screenshots/06_swagger_docs.png)

---

## 13. Future Enhancements

- User accounts with JWT authentication and role-based access (Admin vs. Customer).
- Automated PDF rental invoices and email booking confirmations.
- Late-return fee calculation and equipment maintenance scheduling.
- Migration to PostgreSQL with Alembic database migrations for multi-user production deployment.
