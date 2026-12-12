from datetime import date
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from ..database import get_db
from ..schemas import AvailabilityOut
from ..services.availability import calculate_availability

router = APIRouter(tags=["Availability Management"])


@router.get(
    "/availability",
    response_model=AvailabilityOut,
    summary="Check equipment availability",
    description="Check remaining stock and estimated rental cost for a given equipment item and date range.",
)
def check_availability(
    equipment_id: int = Query(gt=0, description="ID of the equipment to check"),
    start_date: date = Query(description="Rental start date (YYYY-MM-DD, inclusive)"),
    end_date: date = Query(description="Rental end date (YYYY-MM-DD, exclusive)"),
    quantity: int = Query(default=1, gt=0, description="Requested quantity"),
    db: Session = Depends(get_db),
):
    return calculate_availability(db, equipment_id, start_date, end_date, quantity)
