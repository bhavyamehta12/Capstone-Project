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
FIRST = "Aditi Aman Anika Dev Diya Isha Kiran Neel Riya Tara".split()
LAST = "Shah Roy Menon Bose Mehta Iyer Malik Sethi".split()


WORKSTATIONS = [
    ("Laptop", "Dell", "Latitude 5450"),
    ("Laptop", "Lenovo", "ThinkPad T14 Gen 5"),
    ("Laptop", "HP", "EliteBook 840 G11"),
    ("Desktop", "Dell", "OptiPlex 7020"),
]
SPARES = WORKSTATIONS + [
    ("Monitor", "Dell", "UltraSharp U2724D"),
    ("Keyboard", "Logitech", "MX Keys S"),
    ("Mouse", "Logitech", "MX Anywhere 3S"),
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
                prefix = {"EMPLOYEE":"emp","IT_SUPPORT":"it","ADMIN":"adm"}[role]
                code = f"DEMO-{prefix.upper()}-{i:03}"
                email = f"{prefix}.{i:03}@assetdesk.example"
                password = accounts.setdefault(email,secrets.token_urlsafe(24))
                name = FIRST[(i-1)%len(FIRST)]+" "+LAST[((i-1)//len(FIRST)+list(TARGETS).index(role)*3)%len(LAST)]
                user = User(code=code,email=email,name=name,role=role,password_hash=hasher.hash(password))
                db.add(user)
                db.flush()
                db.add(EmployeeProfile(user_id=user.id,employee_code=code,department="IT" if role!="EMPLOYEE" else "Operations",job_title=role.replace("_"," ").title()))
        db.flush()
        stock_equipment(db)
        temp = path.with_suffix(".tmp")
        temp.write_text(json.dumps(accounts,indent=2))
        temp.replace(path)


if __name__ == "__main__":
    populate()
