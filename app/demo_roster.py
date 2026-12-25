"""Fill the local development roster to the requested role totals."""
import json
import secrets
from pathlib import Path
from datetime import date
from sqlalchemy import func, select, text
from app.config import settings
from app.database import Session
from app.models import Device, EmployeeProfile, User
from app.services import assets
from app.services.accounts import hasher

TARGETS = {"EMPLOYEE": 50, "IT_SUPPORT": 10, "ADMIN": 2}
FIRST = [
    "Aarav", "Kavya", "Rohan", "Sneha", "Vikram", "Neha", "Siddharth", "Pooja",
    "Karthik", "Meera", "Pranav", "Divya", "Nikhil", "Ananya", "Harsh", "Tanvi",
    "Aditya", "Ritika", "Suresh", "Nandini",
]
LAST = [
    "Patel", "Kulkarni", "Nair", "Joshi", "Deshmukh", "Verma", "Reddy", "Gupta",
    "Chopra", "Iyer", "Bhat", "Saxena", "Trivedi", "Kapoor", "Menon", "Rao",
]


WORKSTATIONS = [
    ("Laptop", "Apple", "MacBook Pro 14 M3"),
    ("Laptop", "Lenovo", "ThinkPad X1 Carbon Gen 12"),
    ("Laptop", "HP", "ZBook Firefly 14 G11"),
    ("Desktop", "Dell", "Precision 3680 Tower"),
]
SPARES = WORKSTATIONS + [
    ("Monitor", "Samsung", "ViewFinity S8 27"),
    ("Keyboard", "Keychron", "K2 Pro Mechanical"),
    ("Mouse", "Logitech", "MX Master 3S"),
]


def stock_equipment(db):
    admin = db.scalar(select(User).where(User.role == "ADMIN", User.active).order_by(User.id))
    if not admin:
        raise RuntimeError("An active administrator is required to issue equipment")

    def stock(tag, specification, holder=None):
        if db.scalar(select(Device.id).where(Device.tag == tag)):
            return
        kind, brand, model = specification
        item = assets.create_asset(db, admin, assets.Create(
            tag=tag, kind=kind, brand=brand, model=model, serial="AD-" + tag,
            purchased=date(2025, 10, 1), location="HQ" if holder else "IT Store",
        ))
        if holder:
            assets.assign_asset(db, admin, item["id"], assets.Assign(
                employee_id=holder.id, version=item["version"], condition_at_issue="NEW",
            ))

    for user in db.scalars(select(User).where(User.active).order_by(User.id)).all():
        stock(f"WS-{user.id:04}", WORKSTATIONS[(user.id - 1) % len(WORKSTATIONS)], user)
    for number, spec in enumerate(SPARES, 1):
        stock(f"SPARE-{number:03}", spec)


def populate():
    cfg = settings()
    if (cfg.APP_ENV, cfg.DB_NAME, cfg.DB_HOST) != ("dev", "assetdesk_dev", "127.0.0.1"):
        raise RuntimeError("Development database required")
    path = Path(".local/dev-roster.json")
    accounts = json.loads(path.read_text()) if path.exists() else {}
    with Session.begin() as db:
        db.execute(text("LOCK TABLE users IN SHARE ROW EXCLUSIVE MODE"))
        for role, target in TARGETS.items():
            count = db.scalar(select(func.count(User.id)).where(User.role == role))
            for i in range(count + 1, target + 1):
                prefix = {"EMPLOYEE": "emp", "IT_SUPPORT": "it", "ADMIN": "adm"}[role]
                code = f"DEMO-{prefix.upper()}-{i:03}"
                email = f"{prefix}.{i:03}@assetdesk.example"
                password = accounts.setdefault(email, secrets.token_urlsafe(24))
                role_offset = list(TARGETS).index(role) * 5
                name = (
                    FIRST[(i - 1 + role_offset) % len(FIRST)]
                    + " "
                    + LAST[(i * 3 + role_offset) % len(LAST)]
                )
                user = User(
                    code=code, email=email, name=name, role=role,
                    password_hash=hasher.hash(password),
                )
                db.add(user)
                db.flush()
                db.add(EmployeeProfile(
                    user_id=user.id,
                    employee_code=code,
                    department="IT" if role != "EMPLOYEE" else "Operations",
                    job_title=role.replace("_", " ").title(),
                ))
        db.flush()
        stock_equipment(db)
        temp = path.with_suffix(".tmp")
        temp.write_text(json.dumps(accounts, indent=2))
        temp.replace(path)


if __name__ == "__main__":
    populate()
