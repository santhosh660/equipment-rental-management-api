from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from ..database import get_db
from ..schemas import EquipmentCreate, EquipmentOut, EquipmentUpdate, MessageResponse
from ..security import require_api_key
from ..services import equipment as equipment_service

router = APIRouter(prefix="/equipment", tags=["Equipment Management"])


@router.post(
    "",
    response_model=EquipmentOut,
    status_code=201,
    dependencies=[Depends(require_api_key)],
    summary="Add new equipment",
    description="Create a new equipment item in the rental inventory. Requires X-API-Key header.",
)
def create_equipment(payload: EquipmentCreate, db: Session = Depends(get_db)):
    return equipment_service.create_equipment(db, payload)


@router.get(
    "",
    response_model=list[EquipmentOut],
    summary="List all equipment",
    description="Fetch all equipment items, with optional category or search filtering.",
)
def list_equipment(
    category: str | None = Query(default=None, description="Filter by exact category"),
    search: str | None = Query(default=None, description="Search by name, category, or description"),
    db: Session = Depends(get_db),
):
    return equipment_service.list_equipment(db, category=category, search=search)


@router.get(
    "/{equipment_id}",
    response_model=EquipmentOut,
    summary="Get equipment by ID",
    description="Retrieve detailed information for a single equipment item.",
)
def get_equipment(equipment_id: int, db: Session = Depends(get_db)):
    return equipment_service.get_equipment_by_id(db, equipment_id)


@router.put(
    "/{equipment_id}",
    response_model=EquipmentOut,
    dependencies=[Depends(require_api_key)],
    summary="Update equipment details",
    description="Update an equipment item's details, stock, price, or availability status. Requires X-API-Key header.",
)
def update_equipment(
    equipment_id: int, payload: EquipmentUpdate, db: Session = Depends(get_db)
):
    return equipment_service.update_equipment(db, equipment_id, payload)


@router.delete(
    "/{equipment_id}",
    response_model=MessageResponse,
    dependencies=[Depends(require_api_key)],
    summary="Delete equipment",
    description="Delete an equipment item if it has no confirmed bookings. Requires X-API-Key header.",
)
def delete_equipment(equipment_id: int, db: Session = Depends(get_db)):
    return equipment_service.delete_equipment(db, equipment_id)
