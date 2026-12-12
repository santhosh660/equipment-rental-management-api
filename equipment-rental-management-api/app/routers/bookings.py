from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from ..database import get_db
from ..schemas import BookingCreate, BookingOut
from ..security import require_api_key
from ..services import booking as booking_service

router = APIRouter(prefix="/bookings", tags=["Booking Management"])


@router.post(
    "",
    response_model=BookingOut,
    status_code=201,
    dependencies=[Depends(require_api_key)],
    summary="Create a rental booking",
    description="Reserve equipment for a date range after verifying stock availability. Requires X-API-Key header.",
)
def create_booking(payload: BookingCreate, db: Session = Depends(get_db)):
    return booking_service.create_booking(db, payload)


@router.get(
    "",
    response_model=list[BookingOut],
    summary="List all bookings",
    description="Fetch all rental bookings, optionally filtered by status or equipment ID.",
)
def list_bookings(
    status: str | None = Query(default=None, description="Filter by status: confirmed or cancelled"),
    equipment_id: int | None = Query(default=None, gt=0, description="Filter by equipment ID"),
    db: Session = Depends(get_db),
):
    return booking_service.list_bookings(db, status=status, equipment_id=equipment_id)


@router.get(
    "/{booking_id}",
    response_model=BookingOut,
    summary="Get booking by ID",
    description="Retrieve a single booking record by its unique ID.",
)
def get_booking(booking_id: int, db: Session = Depends(get_db)):
    return booking_service.get_booking_by_id(db, booking_id)


@router.post(
    "/{booking_id}/cancel",
    response_model=BookingOut,
    dependencies=[Depends(require_api_key)],
    summary="Cancel a booking",
    description="Mark a confirmed booking as cancelled and restore reserved stock. Requires X-API-Key header.",
)
def cancel_booking(booking_id: int, db: Session = Depends(get_db)):
    return booking_service.cancel_booking(db, booking_id)
