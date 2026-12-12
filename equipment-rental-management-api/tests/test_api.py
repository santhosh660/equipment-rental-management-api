import os
import tempfile
from pathlib import Path

TEST_DB_PATH = Path(tempfile.gettempdir()) / "pytest_equipment_rental.db"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH.as_posix()}"
os.environ["API_KEY"] = "test-secret"
os.environ["SEED_SAMPLE_DATA"] = "false"

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine, select  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402

from app.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Booking, Equipment  # noqa: E402

client = TestClient(app)
HEADERS = {"X-API-Key": "test-secret"}


def setup_function():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


def _create_sample_equipment(
    name: str = "Power Drill",
    category: str = "Power Tools",
    total_stock: int = 3,
    daily_rate: float = 25.0,
) -> dict:
    response = client.post(
        "/equipment",
        headers=HEADERS,
        json={
            "name": name,
            "category": category,
            "description": "Cordless hammer drill",
            "total_stock": total_stock,
            "daily_rate": daily_rate,
        },
    )
    assert response.status_code == 201
    return response.json()


# 1. Add new equipment successfully
def test_add_equipment_success():
    response = client.post(
        "/equipment",
        headers=HEADERS,
        json={
            "name": "Canon DSLR Camera",
            "category": "Photography",
            "description": "Mirrorless 4K camera kit",
            "total_stock": 4,
            "daily_rate": 60.0,
            "availability_status": "available",
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["id"] >= 1
    assert data["name"] == "Canon DSLR Camera"
    assert data["total_stock"] == 4
    assert data["available_stock"] == 4
    assert data["availability_status"] == "available"


# 2. Fetch all equipment
def test_fetch_all_equipment():
    _create_sample_equipment(name="Power Drill", category="Tools", total_stock=3)
    _create_sample_equipment(name="PA Speaker", category="Audio", total_stock=2)

    response = client.get("/equipment")
    assert response.status_code == 200
    items = response.json()
    assert len(items) == 2
    assert items[0]["name"] == "Power Drill"
    assert items[1]["name"] == "PA Speaker"

    # Category filter
    filtered = client.get("/equipment", params={"category": "Audio"})
    assert filtered.status_code == 200
    assert len(filtered.json()) == 1
    assert filtered.json()[0]["name"] == "PA Speaker"


# 3. Fetch equipment by ID
def test_fetch_equipment_by_id():
    created = _create_sample_equipment(name="Extension Ladder", total_stock=5)
    res = client.get(f"/equipment/{created['id']}")
    assert res.status_code == 200
    assert res.json()["name"] == "Extension Ladder"

    missing = client.get("/equipment/99999")
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "EQUIPMENT_NOT_FOUND"


# 4. Update equipment (and delete equipment when appropriate)
def test_update_and_delete_equipment():
    created = _create_sample_equipment(name="Generator", total_stock=4, daily_rate=50.0)
    updated = client.put(
        f"/equipment/{created['id']}",
        headers=HEADERS,
        json={"total_stock": 6, "daily_rate": 65.0, "description": "Updated 2200W inverter"},
    )
    assert updated.status_code == 200
    assert updated.json()["total_stock"] == 6
    assert updated.json()["daily_rate"] == 65.0

    # Book 3 units, then ensure stock cannot drop below 3
    booking = client.post(
        "/bookings",
        headers=HEADERS,
        json={
            "equipment_id": created["id"],
            "customer_name": "Asha Patel",
            "customer_email": "asha@example.com",
            "start_date": "2026-12-20",
            "end_date": "2026-12-22",
            "quantity": 3,
        },
    )
    assert booking.status_code == 201

    invalid_stock_update = client.put(
        f"/equipment/{created['id']}",
        headers=HEADERS,
        json={"total_stock": 2},
    )
    assert invalid_stock_update.status_code == 409
    assert invalid_stock_update.json()["error"]["code"] == "STOCK_BELOW_BOOKINGS"

    # Cannot delete while confirmed booking exists
    delete_blocked = client.delete(f"/equipment/{created['id']}", headers=HEADERS)
    assert delete_blocked.status_code == 409

    # Cancel booking, then delete equipment cleanly
    client.post(f"/bookings/{booking.json()['id']}/cancel", headers=HEADERS)
    deleted = client.delete(f"/equipment/{created['id']}", headers=HEADERS)
    assert deleted.status_code == 200
    assert client.get(f"/equipment/{created['id']}").status_code == 404


# 5. Create a booking successfully & fetch booking by ID
def test_create_booking_success_and_fetch_by_id():
    item = _create_sample_equipment(name="Projector", total_stock=4, daily_rate=40.0)
    response = client.post(
        "/bookings",
        headers=HEADERS,
        json={
            "equipment_id": item["id"],
            "customer_name": "Rahul Verma",
            "customer_email": "rahul@example.com",
            "start_date": "2026-12-20",
            "end_date": "2026-12-23",
            "quantity": 2,
        },
    )
    assert response.status_code == 201
    booking = response.json()
    assert booking["status"] == "confirmed"
    assert booking["days"] == 3
    assert booking["total_amount"] == 240.0  # 3 days * 40.0 * 2 units
    assert booking["customer_email"] == "rahul@example.com"

    by_id = client.get(f"/bookings/{booking['id']}")
    assert by_id.status_code == 200
    assert by_id.json()["id"] == booking["id"]

    all_bookings = client.get("/bookings")
    assert all_bookings.status_code == 200
    assert len(all_bookings.json()) == 1


# 6. Check equipment availability
def test_check_availability():
    item = _create_sample_equipment(name="Tripod", total_stock=5, daily_rate=15.0)
    client.post(
        "/bookings",
        headers=HEADERS,
        json={
            "equipment_id": item["id"],
            "customer_name": "Neha",
            "customer_email": "neha@example.com",
            "start_date": "2026-12-20",
            "end_date": "2026-12-24",
            "quantity": 2,
        },
    )

    avail = client.get(
        "/availability",
        params={
            "equipment_id": item["id"],
            "start_date": "2026-12-21",
            "end_date": "2026-12-23",
            "quantity": 3,
        },
    )
    assert avail.status_code == 200
    data = avail.json()
    assert data["total_stock"] == 5
    assert data["booked_quantity"] == 2
    assert data["available_quantity"] == 3
    assert data["is_available"] is True
    assert data["estimated_total_amount"] == 90.0  # 2 days * 15 * 3


# 7. Reject bookings exceeding available stock
def test_reject_booking_exceeding_stock():
    item = _create_sample_equipment(name="Laser Level", total_stock=2)
    response = client.post(
        "/bookings",
        headers=HEADERS,
        json={
            "equipment_id": item["id"],
            "customer_name": "Kiran",
            "customer_email": "kiran@example.com",
            "start_date": "2026-12-20",
            "end_date": "2026-12-22",
            "quantity": 3,
        },
    )
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "INSUFFICIENT_STOCK"


# 8. Reject overlapping bookings exceeding stock (while allowing non-overlapping)
def test_reject_overlapping_bookings_exceeding_stock():
    item = _create_sample_equipment(name="Camera", total_stock=2)
    first = client.post(
        "/bookings",
        headers=HEADERS,
        json={
            "equipment_id": item["id"],
            "customer_name": "Asha",
            "customer_email": "asha@example.com",
            "start_date": "2026-12-20",
            "end_date": "2026-12-23",
            "quantity": 2,
        },
    )
    assert first.status_code == 201

    overlap = client.post(
        "/bookings",
        headers=HEADERS,
        json={
            "equipment_id": item["id"],
            "customer_name": "Ravi",
            "customer_email": "ravi@example.com",
            "start_date": "2026-12-21",
            "end_date": "2026-12-24",
            "quantity": 1,
        },
    )
    assert overlap.status_code == 409
    assert overlap.json()["error"]["code"] == "INSUFFICIENT_STOCK"

    # Adjacent non-overlapping booking starting on end_date (2026-12-23) is allowed
    adjacent = client.post(
        "/bookings",
        headers=HEADERS,
        json={
            "equipment_id": item["id"],
            "customer_name": "Ravi",
            "customer_email": "ravi@example.com",
            "start_date": "2026-12-23",
            "end_date": "2026-12-25",
            "quantity": 2,
        },
    )
    assert adjacent.status_code == 201


# 9. Reject invalid booking dates
def test_reject_invalid_booking_dates():
    item = _create_sample_equipment()
    same_day = client.post(
        "/bookings",
        headers=HEADERS,
        json={
            "equipment_id": item["id"],
            "customer_name": "Asha",
            "start_date": "2026-12-20",
            "end_date": "2026-12-20",
            "quantity": 1,
        },
    )
    assert same_day.status_code == 422

    reversed_dates = client.post(
        "/bookings",
        headers=HEADERS,
        json={
            "equipment_id": item["id"],
            "customer_name": "Asha",
            "start_date": "2026-12-23",
            "end_date": "2026-12-20",
            "quantity": 1,
        },
    )
    assert reversed_dates.status_code == 422


# 10 & 11. Cancel a booking and restore stock after cancellation
def test_cancel_booking_and_restore_stock():
    item = _create_sample_equipment(name="Mixer", total_stock=2)
    booking = client.post(
        "/bookings",
        headers=HEADERS,
        json={
            "equipment_id": item["id"],
            "customer_name": "Meera",
            "customer_email": "meera@example.com",
            "start_date": "2026-12-20",
            "end_date": "2026-12-23",
            "quantity": 2,
        },
    ).json()

    cancelled = client.post(f"/bookings/{booking['id']}/cancel", headers=HEADERS)
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"

    # Double cancellation returns 409
    double_cancel = client.post(f"/bookings/{booking['id']}/cancel", headers=HEADERS)
    assert double_cancel.status_code == 409
    assert double_cancel.json()["error"]["code"] == "ALREADY_CANCELLED"

    # Availability restored
    avail = client.get(
        "/availability",
        params={
            "equipment_id": item["id"],
            "start_date": "2026-12-21",
            "end_date": "2026-12-22",
            "quantity": 2,
        },
    )
    assert avail.status_code == 200
    assert avail.json()["available_quantity"] == 2
    assert avail.json()["is_available"] is True

    # New booking succeeds for the same dates
    rebooked = client.post(
        "/bookings",
        headers=HEADERS,
        json={
            "equipment_id": item["id"],
            "customer_name": "Vikram",
            "customer_email": "vikram@example.com",
            "start_date": "2026-12-21",
            "end_date": "2026-12-22",
            "quantity": 2,
        },
    )
    assert rebooked.status_code == 201


# 12. Reject unauthorized write requests
def test_reject_unauthorized_write_requests():
    # Missing API key -> 401
    res_no_key = client.post(
        "/equipment",
        json={"name": "Camera", "category": "Electronics", "total_stock": 2},
    )
    assert res_no_key.status_code == 401
    assert res_no_key.json()["error"]["code"] == "UNAUTHORIZED"

    # Wrong API key -> 403
    res_bad_key = client.post(
        "/equipment",
        headers={"X-API-Key": "wrong-key"},
        json={"name": "Camera", "category": "Electronics", "total_stock": 2},
    )
    assert res_bad_key.status_code == 403
    assert res_bad_key.json()["error"]["code"] == "FORBIDDEN"

    # Protected booking & cancel routes also reject unauthorized requests
    assert client.post("/bookings", json={}).status_code == 401
    assert client.post("/bookings/1/cancel").status_code == 401
    assert client.put("/equipment/1", json={"total_stock": 3}).status_code == 401
    assert client.delete("/equipment/1").status_code == 401


# 13. Verify database persistence after restart
def test_database_persistence_after_restart(tmp_path):
    db_file = tmp_path / "persistent_restart_test.db"
    db_url = f"sqlite:///{db_file.as_posix()}"

    # Simulate initial application run
    engine_1 = create_engine(db_url, connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine_1)
    Session1 = sessionmaker(bind=engine_1, autoflush=False, autocommit=False)
    with Session1() as session_1:
        eq = Equipment(
            name="Persistent Generator",
            category="Power",
            description="Survives restart",
            total_stock=3,
            daily_rate=90.0,
        )
        session_1.add(eq)
        session_1.flush()
        bk = Booking(
            equipment_id=eq.id,
            customer_name="Sonia",
            customer_email="sonia@example.com",
            start_date=date_from_iso("2026-12-25"),
            end_date=date_from_iso("2026-12-28"),
            quantity=1,
            total_amount=270.0,
            status="confirmed",
        )
        session_1.add(bk)
        session_1.commit()
    engine_1.dispose()

    # Simulate fresh application startup reconnecting to the same SQLite file
    engine_2 = create_engine(db_url, connect_args={"check_same_thread": False})
    Session2 = sessionmaker(bind=engine_2, autoflush=False, autocommit=False)
    with Session2() as session_2:
        persisted_eq = session_2.scalar(
            select(Equipment).where(Equipment.name == "Persistent Generator")
        )
        persisted_bk = session_2.scalar(
            select(Booking).where(Booking.customer_name == "Sonia")
        )
        assert persisted_eq is not None
        assert persisted_eq.total_stock == 3
        assert persisted_bk is not None
        assert persisted_bk.total_amount == 270.0
        assert persisted_bk.status == "confirmed"
    engine_2.dispose()


def test_dashboard_docs_and_frontend_served():
    item = _create_sample_equipment(name="Speaker", total_stock=3, daily_rate=30.0)
    client.post(
        "/bookings",
        headers=HEADERS,
        json={
            "equipment_id": item["id"],
            "customer_name": "Dev",
            "customer_email": "dev@example.com",
            "start_date": "2026-12-20",
            "end_date": "2026-12-22",
            "quantity": 1,
        },
    )

    dash = client.get("/dashboard")
    assert dash.status_code == 200
    assert dash.json()["total_equipment"] == 1
    assert dash.json()["total_bookings"] == 1

    assert client.get("/health").status_code == 200
    assert client.get("/docs").status_code == 200
    assert client.get("/redoc").status_code == 200
    assert client.get("/").status_code == 200


def date_from_iso(value: str):
    from datetime import date
    return date.fromisoformat(value)
