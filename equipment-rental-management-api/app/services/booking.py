from datetime import date, timedelta
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload
from ..errors import APIError
from ..models import Booking, Equipment
from ..schemas import BookingCreate, BookingOut, DashboardStatsOut
from .availability import max_simultaneous_booked, overlapping_bookings


def create_booking(db: Session, payload: BookingCreate) -> Booking:
    item = db.get(Equipment, payload.equipment_id)
    if not item:
        raise APIError(404, "EQUIPMENT_NOT_FOUND", "Equipment was not found.")

    if item.availability_status != "available":
        raise APIError(
            409,
            "EQUIPMENT_UNAVAILABLE",
            f"Equipment is currently marked as '{item.availability_status}' and cannot be booked.",
        )

    bookings = overlapping_bookings(db, item.id, payload.start_date, payload.end_date)
    max_booked = max_simultaneous_booked(bookings, payload.start_date, payload.end_date)
    if max_booked + payload.quantity > item.total_stock:
        raise APIError(
            409,
            "INSUFFICIENT_STOCK",
            "Booking rejected because it would exceed available stock.",
            {
                "total_stock": item.total_stock,
                "maximum_already_booked": max_booked,
                "available_stock": max(0, item.total_stock - max_booked),
                "requested_quantity": payload.quantity,
            },
        )

    days = (payload.end_date - payload.start_date).days
    total_amount = round(days * item.daily_rate * payload.quantity, 2)

    booking = Booking(
        **payload.model_dump(),
        total_amount=total_amount,
        status="confirmed",
    )
    db.add(booking)
    db.commit()
    db.refresh(booking)
    # Ensure relationship is loaded for serialization
    _ = booking.equipment
    return booking


def list_bookings(
    db: Session,
    status: str | None = None,
    equipment_id: int | None = None,
) -> list[Booking]:
    query = (
        select(Booking)
        .options(joinedload(Booking.equipment))
        .order_by(Booking.id)
    )
    if status and status.strip():
        query = query.where(Booking.status == status.strip().lower())
    if equipment_id is not None:
        query = query.where(Booking.equipment_id == equipment_id)
    return db.scalars(query).all()


def get_booking_by_id(db: Session, booking_id: int) -> Booking:
    booking = db.scalar(
        select(Booking)
        .options(joinedload(Booking.equipment))
        .where(Booking.id == booking_id)
    )
    if not booking:
        raise APIError(404, "BOOKING_NOT_FOUND", "Booking was not found.")
    return booking


def cancel_booking(db: Session, booking_id: int) -> Booking:
    booking = db.scalar(
        select(Booking)
        .options(joinedload(Booking.equipment))
        .where(Booking.id == booking_id)
    )
    if not booking:
        raise APIError(404, "BOOKING_NOT_FOUND", "Booking was not found.")
    if booking.status == "cancelled":
        raise APIError(
            409,
            "ALREADY_CANCELLED",
            "This booking has already been cancelled.",
        )

    booking.status = "cancelled"
    db.commit()
    db.refresh(booking)
    _ = booking.equipment
    return booking


def get_dashboard_stats(db: Session) -> DashboardStatsOut:
    equipment_items = db.scalars(select(Equipment).order_by(Equipment.id)).all()
    all_bookings = db.scalars(
        select(Booking)
        .options(joinedload(Booking.equipment))
        .order_by(Booking.id.desc())
    ).all()

    today = date.today()
    tomorrow = today + timedelta(days=1)

    total_equipment = len(equipment_items)
    total_stock_units = sum(item.total_stock for item in equipment_items)

    currently_booked_units = 0
    available_equipment_count = 0

    for item in equipment_items:
        active_today = [
            b
            for b in all_bookings
            if b.equipment_id == item.id
            and b.status == "confirmed"
            and b.start_date < tomorrow
            and b.end_date > today
        ]
        booked_today = max_simultaneous_booked(active_today, today, tomorrow)
        currently_booked_units += booked_today
        if item.availability_status == "available" and (item.total_stock - booked_today) > 0:
            available_equipment_count += 1

    confirmed = [b for b in all_bookings if b.status == "confirmed"]
    cancelled = [b for b in all_bookings if b.status == "cancelled"]
    total_revenue = round(sum(b.total_amount for b in confirmed), 2)

    return DashboardStatsOut(
        total_equipment=total_equipment,
        total_stock_units=total_stock_units,
        available_equipment_count=available_equipment_count,
        currently_booked_units=currently_booked_units,
        total_bookings=len(all_bookings),
        confirmed_bookings=len(confirmed),
        cancelled_bookings=len(cancelled),
        total_confirmed_revenue=total_revenue,
        recent_bookings=[BookingOut.model_validate(b) for b in all_bookings[:5]],
    )
