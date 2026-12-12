import os
os.environ["DATABASE_URL"] = "sqlite:///./test_equipment_rental.db"
os.environ["API_KEY"] = "test-secret"

from fastapi.testclient import TestClient
from app.main import app
from app.database import Base, engine

client = TestClient(app)
HEADERS = {"X-API-Key": "test-secret"}

def setup_function():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

def test_equipment_create_and_list():
    response = client.post("/equipment", headers=HEADERS, json={
        "name": "Power Drill", "category": "Tools", "total_stock": 3, "daily_rate": 100
    })
    assert response.status_code == 201
    assert client.get("/equipment").json()[0]["name"] == "Power Drill"

def test_write_requires_api_key():
    response = client.post("/equipment", json={
        "name": "Camera", "category": "Electronics", "total_stock": 2
    })
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"

def test_overlapping_booking_rejected_and_cancel_restores_stock():
    item = client.post("/equipment", headers=HEADERS, json={
        "name": "Camera", "category": "Electronics", "total_stock": 2
    }).json()
    booking = client.post("/bookings", headers=HEADERS, json={
        "equipment_id": item["id"], "customer_name": "Asha",
        "start_date": "2026-12-20", "end_date": "2026-12-23", "quantity": 2
    })
    assert booking.status_code == 201
    conflict = client.post("/bookings", headers=HEADERS, json={
        "equipment_id": item["id"], "customer_name": "Ravi",
        "start_date": "2026-12-21", "end_date": "2026-12-22", "quantity": 1
    })
    assert conflict.status_code == 409
    assert conflict.json()["error"]["code"] == "INSUFFICIENT_STOCK"
    cancelled = client.post(f"/bookings/{booking.json()['id']}/cancel", headers=HEADERS)
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"
    available = client.get("/availability", params={
        "equipment_id": item["id"], "start_date": "2026-12-21",
        "end_date": "2026-12-22"
    })
    assert available.json()["available_quantity"] == 2

def test_invalid_date_range():
    response = client.post("/bookings", headers=HEADERS, json={
        "equipment_id": 1, "customer_name": "Asha",
        "start_date": "2026-12-23", "end_date": "2026-12-20", "quantity": 1
    })
    assert response.status_code == 422
