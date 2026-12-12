import re
from datetime import date, datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

AvailabilityStatusType = Literal["available", "unavailable", "maintenance"]
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class EquipmentCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120, examples=["Power Drill"])
    category: str = Field(min_length=2, max_length=80, examples=["Power Tools"])
    description: str = Field(
        default="", max_length=500, examples=["Cordless hammer drill kit"]
    )
    total_stock: int = Field(gt=0, examples=[5])
    daily_rate: float = Field(default=0.0, ge=0, examples=[25.0])
    availability_status: AvailabilityStatusType = Field(
        default="available", examples=["available"]
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "name": "Bosch Rotary Hammer Drill",
                "category": "Power Tools",
                "description": "Heavy-duty SDS-plus cordless drill with carry case",
                "total_stock": 5,
                "daily_rate": 25.0,
                "availability_status": "available",
            }
        }
    )


class EquipmentUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    category: str | None = Field(default=None, min_length=2, max_length=80)
    description: str | None = Field(default=None, max_length=500)
    total_stock: int | None = Field(default=None, gt=0)
    daily_rate: float | None = Field(default=None, ge=0)
    availability_status: AvailabilityStatusType | None = Field(default=None)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "total_stock": 6,
                "daily_rate": 28.0,
                "availability_status": "available",
            }
        }
    )


class EquipmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    category: str
    description: str
    total_stock: int
    daily_rate: float
    availability_status: str
    available_stock: int = 0
    created_at: datetime


class BookingCreate(BaseModel):
    equipment_id: int = Field(gt=0, examples=[1])
    customer_name: str = Field(min_length=2, max_length=120, examples=["Asha Patel"])
    customer_email: str = Field(
        default="", max_length=160, examples=["asha.patel@example.com"]
    )
    start_date: date = Field(examples=["2026-12-20"])
    end_date: date = Field(examples=["2026-12-23"])
    quantity: int = Field(gt=0, examples=[2])

    @field_validator("customer_email")
    @classmethod
    def validate_email_if_present(cls, value: str) -> str:
        cleaned = value.strip()
        if cleaned and not EMAIL_PATTERN.match(cleaned):
            raise ValueError("customer_email must be a valid email address")
        return cleaned

    @model_validator(mode="after")
    def valid_date_range(self):
        if self.end_date <= self.start_date:
            raise ValueError("end_date must be later than start_date")
        return self

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "equipment_id": 1,
                "customer_name": "Asha Patel",
                "customer_email": "asha.patel@example.com",
                "start_date": "2026-12-20",
                "end_date": "2026-12-23",
                "quantity": 2,
            }
        }
    )


class BookingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    equipment_id: int
    equipment_name: str = ""
    customer_name: str
    customer_email: str = ""
    start_date: date
    end_date: date
    days: int = 0
    quantity: int
    total_amount: float = 0.0
    status: str
    created_at: datetime


class AvailabilityOut(BaseModel):
    equipment_id: int
    equipment_name: str
    availability_status: str
    start_date: date
    end_date: date
    days: int
    total_stock: int
    booked_quantity: int
    available_quantity: int
    requested_quantity: int
    is_available: bool
    daily_rate: float
    estimated_total_amount: float


class DashboardStatsOut(BaseModel):
    total_equipment: int
    total_stock_units: int
    available_equipment_count: int
    currently_booked_units: int
    total_bookings: int
    confirmed_bookings: int
    cancelled_bookings: int
    total_confirmed_revenue: float
    recent_bookings: list[BookingOut]


class MessageResponse(BaseModel):
    message: str
    id: int | None = None
