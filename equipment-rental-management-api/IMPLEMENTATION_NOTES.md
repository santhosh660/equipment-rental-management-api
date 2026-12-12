# Implementation Notes — Equipment Rental Management System

## 1. Backend Implementation
The backend is structured as a modular FastAPI application inside `app/`:
- **`app/main.py`**: Initializes the FastAPI instance, configures CORS middleware, registers standardized exception handlers (`APIError`, `RequestValidationError`, `HTTPException`, `Exception`), mounts static frontend assets (`/static`) and serves `frontend/index.html` at `/`, runs database initialization and initial sample seeding via FastAPI `lifespan`, and mounts all routers.
- **`app/routers/`**: Separates HTTP route definitions into `equipment.py`, `bookings.py`, `availability.py`, and `dashboard.py`.
- **`app/services/`**: Encapsulates business logic (`equipment.py`, `booking.py`, `availability.py`) away from HTTP transport concerns.
- **`app/models.py` & `app/schemas.py`**: Defines SQLAlchemy 2.0 ORM tables and Pydantic v2 validation schemas.

## 2. Database Connectivity
`app/database.py` loads environment variables using `python-dotenv`, resolves `DATABASE_URL` (defaulting to `sqlite:///./equipment_rental.db`), enables SQLite foreign-key enforcement (`PRAGMA foreign_keys=ON`), and exposes `get_db()` as a FastAPI dependency that yields a scoped `Session` and closes it automatically after each request. On startup, `init_db()` runs `Base.metadata.create_all(bind=engine)` and safely inspects/adds new columns if an older SQLite database file already exists.

## 3. CRUD Operations
- **Create (`POST /equipment`)**: Validates payload via `EquipmentCreate`, inserts into `equipment`, commits, and returns `EquipmentOut` (`201 Created`) including live `available_stock`.
- **Read (`GET /equipment`, `GET /equipment/{id}`)**: Supports optional `category` and `search` filters; missing IDs raise `APIError(404, "EQUIPMENT_NOT_FOUND", ...)`.
- **Update (`PUT /equipment/{id}`)**: Applies partial updates via `EquipmentUpdate` (`exclude_unset=True`). If `total_stock` is lowered, it checks all confirmed bookings and rejects with `409 STOCK_BELOW_BOOKINGS` if the new stock would undercut existing reservations.
- **Delete (`DELETE /equipment/{id}`)**: Rejects deletion with `409 EQUIPMENT_HAS_ACTIVE_BOOKINGS` when confirmed bookings exist; otherwise removes the item cleanly.

## 4. Booking Validation
`BookingCreate` validates:
- `quantity > 0` and valid string lengths.
- `customer_email` matches a valid email structure when provided.
- `end_date > start_date` via a Pydantic `@model_validator(mode="after")`, returning `422 VALIDATION_ERROR` on invalid date ranges.
- Equipment existence (`404`) and `availability_status == "available"` (`409 EQUIPMENT_UNAVAILABLE`).
- Automatic rental cost calculation: `total_amount = (end_date - start_date).days * daily_rate * quantity`.

## 5. Availability Calculation
Date intervals are treated as **half-open** (`[start_date, end_date)`), where `start_date` is inclusive and `end_date` is exclusive:
1. Query all `confirmed` bookings for the target `equipment_id` where `booking.start_date < requested_end` and `booking.end_date > requested_start`.
2. Build sweep-line events clamped to the requested window: `(+quantity)` on the start date and `(-quantity)` on the end date.
3. Sort events by `(date, delta)` so returns (`-quantity`) are processed before pickups (`+quantity`) on the same day.
4. Track the running sum to obtain `booked_quantity` (peak simultaneous units reserved during any day of the period).
5. Remaining stock is `max(0, total_stock - booked_quantity)`. When a booking is cancelled (`status = "cancelled"`), it is excluded from step 1, immediately restoring stock without deleting historical records.

## 6. API Key Authentication
`app/security.py` uses FastAPI's `APIKeyHeader(name="X-API-Key", auto_error=False)` so Swagger UI provides an interactive **Authorize** button. All write operations (`POST /equipment`, `PUT /equipment/{id}`, `DELETE /equipment/{id}`, `POST /bookings`, `POST /bookings/{id}/cancel`) depend on `require_api_key`, which dynamically compares the header against `os.getenv("API_KEY", "dev-secret-change-me")`:
- Missing header -> `401 UNAUTHORIZED`
- Incorrect key -> `403 FORBIDDEN`
- Public `GET` endpoints remain accessible without a key.

## 7. Testing Results
Automated tests in `tests/test_api.py` use Pytest and FastAPI `TestClient` against an isolated temporary SQLite database (`SEED_SAMPLE_DATA=false`), plus a dedicated multi-engine restart persistence test (`test_database_persistence_after_restart`):
- **13 / 13 tests passed** (`python -m pytest -v`) covering equipment CRUD, booking creation & retrieval, date-overlap stock rejection, invalid date rejection, cancellation & stock restoration, API key enforcement (`401`/`403`), SQLite persistence across restarts, `/dashboard`, `/health`, `/docs`, `/redoc`, and `/`.
- End-to-end live Uvicorn server + browser UI verification confirmed all dashboard cards, inventory actions, booking confirmations, HTTP 409 conflict alerts, availability checks, and booking cancellations work against the live backend.
