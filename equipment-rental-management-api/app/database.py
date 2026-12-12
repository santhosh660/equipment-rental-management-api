import os
from datetime import date, timedelta
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine, event, inspect, select, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

# Load environment variables from .env if present (safe no-op if missing)
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{(BASE_DIR / 'equipment_rental.db').as_posix()}")
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(DATABASE_URL, connect_args=connect_args)

if DATABASE_URL.startswith("sqlite"):
    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    """Yield a SQLAlchemy database session and close it after the request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _ensure_sqlite_columns():
    """Add any newly introduced columns to an existing SQLite database safely."""
    if not str(engine.url).startswith("sqlite"):
        return
    inspector = inspect(engine)
    with engine.begin() as conn:
        if "equipment" in inspector.get_table_names():
            eq_cols = {col["name"] for col in inspector.get_columns("equipment")}
            if "availability_status" not in eq_cols:
                conn.execute(text(
                    "ALTER TABLE equipment ADD COLUMN availability_status VARCHAR(20) NOT NULL DEFAULT 'available'"
                ))
        if "bookings" in inspector.get_table_names():
            bk_cols = {col["name"] for col in inspector.get_columns("bookings")}
            if "customer_email" not in bk_cols:
                conn.execute(text(
                    "ALTER TABLE bookings ADD COLUMN customer_email VARCHAR(160) NOT NULL DEFAULT ''"
                ))
            if "total_amount" not in bk_cols:
                conn.execute(text(
                    "ALTER TABLE bookings ADD COLUMN total_amount FLOAT NOT NULL DEFAULT 0.0"
                ))


def init_db():
    """Create database tables if missing and apply lightweight schema upgrades."""
    from . import models  # noqa: F401
    Base.metadata.create_all(bind=engine)
    _ensure_sqlite_columns()


def seed_sample_data(db: Session):
    """Populate realistic sample equipment and bookings if the inventory is empty."""
    from .models import Booking, Equipment

    if os.getenv("SEED_SAMPLE_DATA", "true").lower() == "false":
        return

    existing_count = db.scalar(select(Equipment.id).limit(1))
    if existing_count is not None:
        return

    sample_equipment = [
        Equipment(
            name="DeWalt 20V Cordless Hammer Drill",
            category="Power Tools",
            description="Brushless cordless hammer drill kit with two lithium batteries and charger.",
            total_stock=6,
            daily_rate=18.0,
            availability_status="available",
        ),
        Equipment(
            name="Canon EOS R6 Mirrorless Camera Kit",
            category="Photography & Video",
            description="Full-frame mirrorless camera with 24-105mm f/4 lens, tripod, and dual SD cards.",
            total_stock=3,
            daily_rate=75.0,
            availability_status="available",
        ),
        Equipment(
            name="JBL EON715 PA Speaker Pair",
            category="Audio & Events",
            description="15-inch powered PA speakers with stands, XLR cables, and compact 6-channel mixer.",
            total_stock=4,
            daily_rate=65.0,
            availability_status="available",
        ),
        Equipment(
            name="Epson Pro EX9240 4K-Ready Projector",
            category="Audio & Events",
            description="4000-lumen wireless conference and cinema projector with 100-inch portable screen.",
            total_stock=5,
            daily_rate=55.0,
            availability_status="available",
        ),
        Equipment(
            name="Werner 24ft Fiberglass Extension Ladder",
            category="Construction & Access",
            description="Type IA heavy-duty 300 lb rated non-conductive extension ladder.",
            total_stock=4,
            daily_rate=25.0,
            availability_status="available",
        ),
        Equipment(
            name="Honda EU2200i Portable Inverter Generator",
            category="Power & Generators",
            description="Ultra-quiet 2200W portable inverter generator ideal for outdoor events and field work.",
            total_stock=2,
            daily_rate=85.0,
            availability_status="available",
        ),
    ]
    db.add_all(sample_equipment)
    db.flush()

    today = date.today()
    sample_bookings = [
        Booking(
            equipment_id=sample_equipment[0].id,
            customer_name="Asha Patel",
            customer_email="asha.patel@example.com",
            start_date=today,
            end_date=today + timedelta(days=3),
            quantity=2,
            total_amount=2 * 3 * 18.0,
            status="confirmed",
        ),
        Booking(
            equipment_id=sample_equipment[1].id,
            customer_name="Rahul Sharma",
            customer_email="rahul.sharma@example.com",
            start_date=today + timedelta(days=1),
            end_date=today + timedelta(days=4),
            quantity=1,
            total_amount=1 * 3 * 75.0,
            status="confirmed",
        ),
        Booking(
            equipment_id=sample_equipment[2].id,
            customer_name="Meera Nair",
            customer_email="meera.nair@example.com",
            start_date=today + timedelta(days=5),
            end_date=today + timedelta(days=7),
            quantity=1,
            total_amount=1 * 2 * 65.0,
            status="cancelled",
        ),
    ]
    db.add_all(sample_bookings)
    db.commit()
