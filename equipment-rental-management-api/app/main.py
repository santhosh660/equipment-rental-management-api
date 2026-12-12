from datetime import date
from fastapi import FastAPI, Depends, Query
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from sqlalchemy import select, and_
from .database import Base, engine, get_db
from .models import Equipment, Booking
from .schemas import (
    EquipmentCreate, EquipmentUpdate, EquipmentOut,
    BookingCreate, BookingOut, AvailabilityOut
)
from .security import require_api_key
from .errors import APIError, api_error_handler

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Equipment Rental Management API",
    description="REST API for equipment inventory, availability and rental bookings.",
    version="1.0.0",
)
app.add_exception_handler(APIError, api_error_handler)

@app.exception_handler(RequestValidationError)
async def validation_error_handler(request, exc):
    return JSONResponse(
        status_code=422,
        content={"error": {
            "code": "VALIDATION_ERROR",
            "message": "The request contains invalid or missing fields.",
            "details": [
                {"type": error.get("type"), "location": error.get("loc"),
                 "message": error.get("msg")}
                for error in exc.errors()
            ],
        }},
    )

def overlapping_bookings(db: Session, equipment_id: int, start: date, end: date):
    return db.scalars(select(Booking).where(
        Booking.equipment_id == equipment_id,
        Booking.status == "confirmed",
        Booking.start_date < end,
        Booking.end_date > start,
    )).all()

def max_simultaneous_booked(bookings):
    # Half-open date ranges: start date included, end date excluded.
    events = []
    for booking in bookings:
        events.append((booking.start_date, booking.quantity))
        events.append((booking.end_date, -booking.quantity))
    current = maximum = 0
    for _, change in sorted(events, key=lambda item: (item[0], item[1])):
        current += change
        maximum = max(maximum, current)
    return maximum

@app.get("/health")
def health():
    return {"status": "ok", "service": "equipment-rental-management-api"}

@app.post("/equipment", response_model=EquipmentOut, status_code=201,
          dependencies=[Depends(require_api_key)])
def create_equipment(payload: EquipmentCreate, db: Session = Depends(get_db)):
    item = Equipment(**payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item

@app.get("/equipment", response_model=list[EquipmentOut])
def list_equipment(db: Session = Depends(get_db)):
    return db.scalars(select(Equipment).order_by(Equipment.id)).all()

@app.get("/equipment/{equipment_id}", response_model=EquipmentOut)
def get_equipment(equipment_id: int, db: Session = Depends(get_db)):
    item = db.get(Equipment, equipment_id)
    if not item:
        raise APIError(404, "EQUIPMENT_NOT_FOUND", "Equipment was not found.")
    return item

@app.put("/equipment/{equipment_id}", response_model=EquipmentOut,
         dependencies=[Depends(require_api_key)])
def update_equipment(equipment_id: int, payload: EquipmentUpdate, db: Session = Depends(get_db)):
    item = db.get(Equipment, equipment_id)
    if not item:
        raise APIError(404, "EQUIPMENT_NOT_FOUND", "Equipment was not found.")
    changes = payload.model_dump(exclude_unset=True)
    if "total_stock" in changes:
        bookings = db.scalars(select(Booking).where(
            Booking.equipment_id == equipment_id, Booking.status == "confirmed"
        )).all()
        if changes["total_stock"] < max_simultaneous_booked(bookings):
            raise APIError(409, "STOCK_BELOW_BOOKINGS",
                           "Stock cannot be lower than already-confirmed overlapping bookings.")
    for key, value in changes.items():
        setattr(item, key, value)
    db.commit()
    db.refresh(item)
    return item

@app.get("/availability", response_model=AvailabilityOut)
def check_availability(
    equipment_id: int = Query(gt=0),
    start_date: date = Query(),
    end_date: date = Query(),
    quantity: int = Query(default=1, gt=0),
    db: Session = Depends(get_db),
):
    if end_date <= start_date:
        raise APIError(422, "INVALID_DATE_RANGE", "end_date must be later than start_date.")
    item = db.get(Equipment, equipment_id)
    if not item:
        raise APIError(404, "EQUIPMENT_NOT_FOUND", "Equipment was not found.")
    bookings = overlapping_bookings(db, equipment_id, start_date, end_date)
    # Report the minimum availability across every day in the requested period.
    events = []
    for booking in bookings:
        events.extend([(max(start_date, booking.start_date), booking.quantity),
                       (min(end_date, booking.end_date), -booking.quantity)])
    current = maximum = 0
    for _, change in sorted(events, key=lambda event: (event[0], event[1])):
        current += change
        maximum = max(maximum, current)
    available = item.total_stock - maximum
    return AvailabilityOut(
        equipment_id=equipment_id, start_date=start_date, end_date=end_date,
        total_stock=item.total_stock, booked_quantity=maximum,
        available_quantity=max(0, available),
    )

@app.post("/bookings", response_model=BookingOut, status_code=201,
          dependencies=[Depends(require_api_key)])
def create_booking(payload: BookingCreate, db: Session = Depends(get_db)):
    item = db.get(Equipment, payload.equipment_id)
    if not item:
        raise APIError(404, "EQUIPMENT_NOT_FOUND", "Equipment was not found.")
    bookings = overlapping_bookings(db, item.id, payload.start_date, payload.end_date)
    max_booked = max_simultaneous_booked(bookings)
    if max_booked + payload.quantity > item.total_stock:
        raise APIError(409, "INSUFFICIENT_STOCK",
                       "Booking rejected because it would exceed available stock.",
                       {"total_stock": item.total_stock, "maximum_already_booked": max_booked,
                        "requested_quantity": payload.quantity})
    booking = Booking(**payload.model_dump())
    db.add(booking)
    db.commit()
    db.refresh(booking)
    return booking

@app.get("/bookings", response_model=list[BookingOut])
def list_bookings(db: Session = Depends(get_db)):
    return db.scalars(select(Booking).order_by(Booking.id)).all()

@app.post("/bookings/{booking_id}/cancel", response_model=BookingOut,
          dependencies=[Depends(require_api_key)])
def cancel_booking(booking_id: int, db: Session = Depends(get_db)):
    booking = db.get(Booking, booking_id)
    if not booking:
        raise APIError(404, "BOOKING_NOT_FOUND", "Booking was not found.")
    if booking.status == "cancelled":
        raise APIError(409, "ALREADY_CANCELLED", "This booking has already been cancelled.")
    booking.status = "cancelled"
    db.commit()
    db.refresh(booking)
    return booking
