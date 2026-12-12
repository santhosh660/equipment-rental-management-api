from datetime import date, datetime
from pydantic import BaseModel, Field, ConfigDict, model_validator

class EquipmentCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    category: str = Field(min_length=2, max_length=80)
    description: str = Field(default="", max_length=500)
    total_stock: int = Field(gt=0)
    daily_rate: float = Field(default=0, ge=0)

class EquipmentUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    category: str | None = Field(default=None, min_length=2, max_length=80)
    description: str | None = Field(default=None, max_length=500)
    total_stock: int | None = Field(default=None, gt=0)
    daily_rate: float | None = Field(default=None, ge=0)

class EquipmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    category: str
    description: str
    total_stock: int
    daily_rate: float
    created_at: datetime

class BookingCreate(BaseModel):
    equipment_id: int = Field(gt=0)
    customer_name: str = Field(min_length=2, max_length=120)
    start_date: date
    end_date: date
    quantity: int = Field(gt=0)

    @model_validator(mode="after")
    def valid_date_range(self):
        if self.end_date <= self.start_date:
            raise ValueError("end_date must be later than start_date")
        return self

class BookingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    equipment_id: int
    customer_name: str
    start_date: date
    end_date: date
    quantity: int
    status: str
    created_at: datetime

class AvailabilityOut(BaseModel):
    equipment_id: int
    start_date: date
    end_date: date
    total_stock: int
    booked_quantity: int
    available_quantity: int
