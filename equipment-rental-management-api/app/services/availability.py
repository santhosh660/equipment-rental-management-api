from datetime import date, timedelta
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..errors import APIError
from ..models import Booking, Equipment
from ..schemas import AvailabilityOut


def overlapping_bookings(
    db: Session, equipment_id: int, start: date, end: date
) -> list[Booking]:
    """Fetch confirmed bookings overlapping the half-open interval [start, end)."""
    return db.scalars(
        select(Booking).where(
            Booking.equipment_id == equipment_id,
            Booking.status == "confirmed",
            Booking.start_date < end,
            Booking.end_date > start,
        )
    ).all()


def max_simultaneous_booked(
    bookings: list[Booking],
    window_start: date | None = None,
    window_end: date | None = None,
) -> int:
    """Calculate peak concurrent booked units across a list of bookings."""
    events: list[tuple[date, int]] = []
    for booking in bookings:
        start = max(window_start, booking.start_date) if window_start else booking.start_date
        end = min(window_end, booking.end_date) if window_end else booking.end_date
        if end <= start:
            continue
        events.append((start, booking.quantity))
        events.append((end, -booking.quantity))

    current = 0
    maximum = 0
    for _, change in sorted(events, key=lambda item: (item[0], item[1])):
        current += change
        maximum = max(maximum, current)
    return maximum


def get_current_available_stock(db: Session, item: Equipment, ref_date: date | None = None) -> int:
    """Compute available stock for an equipment item on the reference date (default today)."""
    if item.availability_status != "available":
        return 0
    target_date = ref_date or date.today()
    next_day = target_date + timedelta(days=1)
    bookings = overlapping_bookings(db, item.id, target_date, next_day)
    booked = max_simultaneous_booked(bookings, target_date, next_day)
    return max(0, item.total_stock - booked)


def calculate_availability(
    db: Session,
    equipment_id: int,
    start_date: date,
    end_date: date,
    quantity: int = 1,
) -> AvailabilityOut:
    """Check equipment stock availability and estimated rental cost for a date range."""
    if end_date <= start_date:
        raise APIError(422, "INVALID_DATE_RANGE", "end_date must be later than start_date.")

    item = db.get(Equipment, equipment_id)
    if not item:
        raise APIError(404, "EQUIPMENT_NOT_FOUND", "Equipment was not found.")

    bookings = overlapping_bookings(db, equipment_id, start_date, end_date)
    booked_qty = max_simultaneous_booked(bookings, start_date, end_date)

    if item.availability_status != "available":
        available_qty = 0
    else:
        available_qty = max(0, item.total_stock - booked_qty)

    days = (end_date - start_date).days
    estimated_total = round(days * item.daily_rate * quantity, 2)

    return AvailabilityOut(
        equipment_id=item.id,
        equipment_name=item.name,
        availability_status=item.availability_status,
        start_date=start_date,
        end_date=end_date,
        days=days,
        total_stock=item.total_stock,
        booked_quantity=booked_qty,
        available_quantity=available_qty,
        requested_quantity=quantity,
        is_available=(item.availability_status == "available" and available_qty >= quantity),
        daily_rate=item.daily_rate,
        estimated_total_amount=estimated_total,
    )
