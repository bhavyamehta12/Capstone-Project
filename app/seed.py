"""Generate private, repeatable local demo identities."""

import json
import secrets
from datetime import date
from decimal import Decimal
from pathlib import Path

from sqlalchemy import select

from app.config import settings
from app.database import Session
from app.database.repositories import person
from app.models import Custody, Device, EmployeeProfile, Role, User
from app.services.accounts import hasher, now
from app.services.demo import examples


def seed():
    profile = settings().APP_ENV
    if profile == "prod":
        raise SystemExit("Demo data is disabled in production")
    path = Path(".local") / (profile + "-accounts.json")
    path.parent.mkdir(exist_ok=True)
    roles = [
        (
            "ADMIN",
            "Administrator",
            "Administrative operations across users, assets, tickets, reports, logs, and settings.",
        ),
        (
            "IT_SUPPORT",
            "IT Support",
            "Technical investigation, troubleshooting, maintenance, and resolution of assigned tickets.",
        ),
        (
            "EMPLOYEE",
            "Employee",
            "End user who views assigned assets, requests returns, raises tickets, and confirms resolutions.",
        ),
    ]
    if profile == "dev":
        people = [
            ("admin", "Bhavya Mehta", "ADMIN", "ADM-001", "IT Operations", "IT Administrator", "HQ Floor 3"),
            ("support", "Rohan Kulkarni", "IT_SUPPORT", "IT-101", "IT Support", "Support Engineer", "HQ Floor 2"),
            ("priya", "Neha Joshi", "EMPLOYEE", "EMP-102", "Product Design", "Senior Designer", "HQ Floor 4"),
            ("sam", "Vikram Deshmukh", "EMPLOYEE", "EMP-103", "Finance", "Financial Analyst", "HQ Floor 5"),
        ]
    else:
        people = [
            ("admin", "Maya Chen", "ADMIN", "ADM-001", "IT Operations", "IT Administrator", "HQ Floor 3"),
            ("support", "Arjun Rao", "IT_SUPPORT", "IT-101", "IT Support", "Support Engineer", "HQ Floor 2"),
            ("priya", "Priya Sharma", "EMPLOYEE", "EMP-102", "Product Design", "Senior Designer", "HQ Floor 4"),
            ("sam", "Sam Wilson", "EMPLOYEE", "EMP-103", "Finance", "Financial Analyst", "HQ Floor 5"),
        ]
    if not path.exists():
        with path.open("x") as file:
            json.dump(
                {
                    key: {
                        "email": key + "@assetdesk.example",
                        "password": secrets.token_urlsafe(16),
                    }
                    for key, *_ in people
                },
                file,
                indent=2,
            )
    credentials = json.loads(path.read_text())
    with Session() as db, db.begin():
        for code, rname, desc in roles:
            if not db.get(Role, code):
                db.add(Role(code=code, name=rname, description=desc))
        db.flush()
        for key, name, role, code, dept, title, loc in people:
            account = credentials[key]
            user = person(db, account["email"])
            if not user:
                user = User(
                    name=name,
                    role=role,
                    email=account["email"],
                    code=code,
                    password_hash=hasher.hash(account["password"]),
                )
                db.add(user)
                db.flush()
            if not db.scalar(select(EmployeeProfile).where(EmployeeProfile.user_id == user.id)):
                db.add(
                    EmployeeProfile(
                        user_id=user.id,
                        employee_code=user.code,
                        department=dept,
                        job_title=title,
                        location=loc,
                        joined_date=date(2024, 6, 1),
                    )
                )
        db.flush()
        admin_user = person(db, credentials["admin"]["email"])
        if profile == "dev":
            seed_assets = [
                ("LAP-1023", "Laptop", "Apple", "MacBook Pro 14 M3", "ASSIGNED", "priya", Decimal("169000.00"), "Apple India", "HQ Floor 4", "Product Design", "GOOD"),
                ("MON-310", "Monitor", "BenQ", "PD2705Q 27\"", "AVAILABLE", None, Decimal("38000.00"), "BenQ Enterprise", "IT Store", "IT Operations", "NEW"),
                ("KEY-211", "Keyboard", "Keychron", "K2 Pro Mechanical", "ASSIGNED", "priya", Decimal("11500.00"), "Keychron India", "HQ Floor 4", "Product Design", "GOOD"),
                ("MOU-201", "Mouse", "Logitech", "MX Master 3S", "AVAILABLE", None, Decimal("9200.00"), "Logitech", "IT Store", "IT Operations", "NEW"),
                ("PRI-501", "Printer", "Brother", "HL-L5210DN", "UNDER_REPAIR", None, Decimal("29500.00"), "Brother Direct", "HQ Floor 2", "IT Operations", "FAIR"),
                ("LAP-1028", "Laptop", "Lenovo", "ThinkPad X1 Carbon Gen 12", "ASSIGNED", "sam", Decimal("145000.00"), "Lenovo Partner", "HQ Floor 5", "Finance", "GOOD"),
                ("DSK-1040", "Desktop", "Dell", "Precision 3680 Tower", "AVAILABLE", None, Decimal("112000.00"), "Dell India", "IT Store", "IT Operations", "NEW"),
            ]
        else:
            seed_assets = [
                ("LAP-1023", "Laptop", "Dell", "Latitude 5440", "ASSIGNED", "priya", Decimal("89000.00"), "Dell India", "HQ Floor 4", "Product Design", "GOOD"),
                ("MON-310", "Monitor", "LG", "UltraFine 27", "AVAILABLE", None, Decimal("42000.00"), "LG Enterprise", "IT Store", "IT Operations", "NEW"),
                ("KEY-211", "Keyboard", "Logitech", "MX Keys", "ASSIGNED", "priya", Decimal("9500.00"), "Logitech", "HQ Floor 4", "Product Design", "GOOD"),
                ("MOU-201", "Mouse", "Logitech", "MX Master 3", "AVAILABLE", None, Decimal("8500.00"), "Logitech", "IT Store", "IT Operations", "NEW"),
                ("PRI-501", "Printer", "HP", "LaserJet Pro", "UNDER_REPAIR", None, Decimal("32000.00"), "HP Direct", "HQ Floor 2", "IT Operations", "FAIR"),
                ("LAP-1028", "Laptop", "Lenovo", "ThinkPad T14", "ASSIGNED", "sam", Decimal("96000.00"), "Lenovo Partner", "HQ Floor 5", "Finance", "GOOD"),
                ("DSK-1040", "Desktop", "HP", "ProDesk 400", "AVAILABLE", None, Decimal("54000.00"), "HP Direct", "IT Store", "IT Operations", "NEW"),
            ]
        for tag, kind, brand, model, status, holder, cost, vendor, loc, dept, cond in seed_assets:
            if db.scalar(select(Device).where(Device.tag == tag)):
                continue
            item = Device(
                tag=tag,
                kind=kind,
                brand=brand,
                model=model,
                serial="AD-" + tag,
                purchased=date(2025, 4, 12),
                purchase_cost=cost,
                vendor=vendor,
                warranty_start=date(2025, 4, 12),
                warranty_end=date(2028, 4, 11),
                location=loc,
                department=dept,
                condition=cond,
                status=status,
                created_by=admin_user.id,
            )
            db.add(item)
            db.flush()
            if holder:
                db.add(
                    Custody(
                        asset_id=item.id,
                        employee_id=person(db, credentials[holder]["email"]).id,
                        assigned_by=admin_user.id,
                        assigned_at=now(),
                        assignment_status="ACTIVE",
                        condition_at_issue=cond,
                    )
                )

        db.flush()
        examples(db)


if __name__ == "__main__":
    seed()
