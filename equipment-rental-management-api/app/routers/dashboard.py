from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ..database import get_db
from ..schemas import DashboardStatsOut
from ..services.booking import get_dashboard_stats

router = APIRouter(tags=["Dashboard"])


@router.get(
    "/dashboard",
    response_model=DashboardStatsOut,
    summary="Get rental dashboard summary",
    description="Retrieve aggregated inventory, booking counts, revenue, and recent bookings for the admin dashboard.",
)
def dashboard_stats(db: Session = Depends(get_db)):
    return get_dashboard_stats(db)
