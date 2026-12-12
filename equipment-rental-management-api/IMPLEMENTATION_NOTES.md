# Implementation Notes — Equipment Rental Management API

## 1. Approach
This project implements the equipment rental assignment using Python FastAPI, SQLAlchemy and SQLite. FastAPI provides REST endpoints and automatic Swagger documentation. SQLAlchemy maps Python classes to relational database tables. SQLite stores records persistently in `equipment_rental.db`.

## 2. Database design

### Equipment
- `id`: primary key
- `name`: equipment name
- `category`: equipment category
- `description`: optional description
- `total_stock`: number of units owned
- `daily_rate`: rental price per day
- `created_at`: record creation timestamp

### Booking
- `id`: primary key
- `equipment_id`: foreign key to Equipment
- `customer_name`: customer name
- `start_date`, `end_date`: rental period
- `quantity`: units requested
- `status`: `confirmed` or `cancelled`
- `created_at`: record creation timestamp

One equipment item can have many bookings. A cancelled booking is retained in the database for history, but is excluded from availability calculations.

## 3. API design
- `POST /equipment`: inserts equipment.
- `GET /equipment`: fetches all equipment.
- `GET /equipment/{id}`: fetches one equipment record.
- `PUT /equipment/{id}`: updates equipment.
- `GET /availability`: calculates the maximum quantity reserved during a requested date range and returns remaining stock.
- `POST /bookings`: validates and inserts a booking.
- `GET /bookings`: fetches bookings.
- `POST /bookings/{id}/cancel`: changes booking status to cancelled.

## 4. Booking conflict logic
Date intervals are start-inclusive and end-exclusive. For each existing confirmed booking that overlaps the requested period, the API creates a positive stock event on its start date and a negative event on its end date. It sorts these events and calculates the maximum simultaneous reserved quantity. A new booking is rejected with HTTP 409 if that maximum plus the requested quantity is greater than equipment stock. This prevents overbooking while allowing non-overlapping bookings.

## 5. Security
All write operations (equipment create/update, booking create/cancel) require the `X-API-Key` header. The key is read from the `API_KEY` environment variable. A missing or incorrect key returns HTTP 401. The included default key is only for local demonstration.

## 6. Validation and errors
Pydantic validates required fields, string lengths, positive stock/quantity and non-negative rental rates. The booking schema checks that the end date is after the start date. API errors share a JSON structure with `code`, `message` and `details`.

## 7. Testing
Run `pytest -v`. Tests verify equipment creation and listing, unauthorized writes, rejection of overlapping bookings beyond stock, cancellation restoring availability, and invalid date rejection.

## 8. Scope and limitations
This is an academic demonstration using SQLite and a single API-key credential. For a production system, use user authentication, hashed secrets, database migrations, stronger concurrency controls/transactions, logging, deployment configuration and a production database such as PostgreSQL.
