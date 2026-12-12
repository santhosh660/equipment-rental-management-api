from sqlalchemy import select
from sqlalchemy.orm import Session
from ..errors import APIError
from ..models import Booking, Equipment
from ..schemas import EquipmentCreate, EquipmentOut, EquipmentUpdate, MessageResponse
from .availability import get_current_available_stock, max_simultaneous_booked


def to_equipment_out(db: Session, item: Equipment) -> EquipmentOut:
    """Convert an Equipment ORM instance into EquipmentOut with live available stock."""
    return EquipmentOut(
        id=item.id,
        name=item.name,
        category=item.category,
        description=item.description,
        total_stock=item.total_stock,
        daily_rate=item.daily_rate,
        availability_status=item.availability_status,
        available_stock=get_current_available_stock(db, item),
        created_at=item.created_at,
    )


def create_equipment(db: Session, payload: EquipmentCreate) -> EquipmentOut:
    item = Equipment(**payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return to_equipment_out(db, item)


def list_equipment(
    db: Session,
    category: str | None = None,
    search: str | None = None,
) -> list[EquipmentOut]:
    query = select(Equipment).order_by(Equipment.id)
    if category and category.strip():
        query = query.where(Equipment.category.ilike(category.strip()))
    items = db.scalars(query).all()
    if search and search.strip():
        needle = search.strip().lower()
        items = [
            item
            for item in items
            if needle in item.name.lower()
            or needle in item.category.lower()
            or needle in item.description.lower()
        ]
    return [to_equipment_out(db, item) for item in items]


def get_equipment_by_id(db: Session, equipment_id: int) -> EquipmentOut:
    item = db.get(Equipment, equipment_id)
    if not item:
        raise APIError(404, "EQUIPMENT_NOT_FOUND", "Equipment was not found.")
    return to_equipment_out(db, item)


def update_equipment(
    db: Session, equipment_id: int, payload: EquipmentUpdate
) -> EquipmentOut:
    item = db.get(Equipment, equipment_id)
    if not item:
        raise APIError(404, "EQUIPMENT_NOT_FOUND", "Equipment was not found.")

    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise APIError(400, "EMPTY_UPDATE", "At least one field must be provided for update.")

    if "total_stock" in changes:
        confirmed_bookings = db.scalars(
            select(Booking).where(
                Booking.equipment_id == equipment_id,
                Booking.status == "confirmed",
            )
        ).all()
        if changes["total_stock"] < max_simultaneous_booked(confirmed_bookings):
            raise APIError(
                409,
                "STOCK_BELOW_BOOKINGS",
                "Stock cannot be lower than already-confirmed overlapping bookings.",
            )

    for key, value in changes.items():
        setattr(item, key, value)

    db.commit()
    db.refresh(item)
    return to_equipment_out(db, item)


def delete_equipment(db: Session, equipment_id: int) -> MessageResponse:
    item = db.get(Equipment, equipment_id)
    if not item:
        raise APIError(404, "EQUIPMENT_NOT_FOUND", "Equipment was not found.")

    active_booking = db.scalar(
        select(Booking.id).where(
            Booking.equipment_id == equipment_id,
            Booking.status == "confirmed",
        ).limit(1)
    )
    if active_booking is not None:
        raise APIError(
            409,
            "EQUIPMENT_HAS_ACTIVE_BOOKINGS",
            "Cannot delete equipment with active confirmed bookings. Cancel them first.",
        )

    db.delete(item)
    db.commit()
    return MessageResponse(
        message=f"Equipment '{item.name}' (ID {equipment_id}) was deleted.",
        id=equipment_id,
    )
