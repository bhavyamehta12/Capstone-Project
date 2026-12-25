"""Generate private, repeatable local demo identities."""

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

    credentials = {
        # Admins (2)
        "admin1": {"email": "admin1@assetdesk.example", "password": "AdminPass123!"},
        "admin2": {"email": "admin2@assetdesk.example", "password": "AdminPass456!"},
        # IT Support (8)
        "support1": {"email": "support1@assetdesk.example", "password": "SupportPass123!"},
        "support2": {"email": "support2@assetdesk.example", "password": "SupportPass456!"},
        "support3": {"email": "support3@assetdesk.example", "password": "SupportPass789!"},
        "support4": {"email": "support4@assetdesk.example", "password": "SupportPass012!"},
        "support5": {"email": "support5@assetdesk.example", "password": "SupportPass345!"},
        "support6": {"email": "support6@assetdesk.example", "password": "SupportPass678!"},
        "support7": {"email": "support7@assetdesk.example", "password": "SupportPass901!"},
        "support8": {"email": "support8@assetdesk.example", "password": "SupportPass234!"},
        # Employees (20)
        "emp1":  {"email": "emp1@assetdesk.example",  "password": "EmployeePass123!"},
        "emp2":  {"email": "emp2@assetdesk.example",  "password": "EmployeePass456!"},
        "emp3":  {"email": "emp3@assetdesk.example",  "password": "EmployeePass789!"},
        "emp4":  {"email": "emp4@assetdesk.example",  "password": "EmployeePass012!"},
        "emp5":  {"email": "emp5@assetdesk.example",  "password": "EmployeePass345!"},
        "emp6":  {"email": "emp6@assetdesk.example",  "password": "EmployeePass678!"},
        "emp7":  {"email": "emp7@assetdesk.example",  "password": "EmployeePass901!"},
        "emp8":  {"email": "emp8@assetdesk.example",  "password": "EmployeePass234!"},
        "emp9":  {"email": "emp9@assetdesk.example",  "password": "EmployeePass567!"},
        "emp10": {"email": "emp10@assetdesk.example", "password": "EmployeePass890!"},
        "emp11": {"email": "emp11@assetdesk.example", "password": "EmployeePass123!"},
        "emp12": {"email": "emp12@assetdesk.example", "password": "EmployeePass456!"},
        "emp13": {"email": "emp13@assetdesk.example", "password": "EmployeePass789!"},
        "emp14": {"email": "emp14@assetdesk.example", "password": "EmployeePass012!"},
        "emp15": {"email": "emp15@assetdesk.example", "password": "EmployeePass345!"},
        "emp16": {"email": "emp16@assetdesk.example", "password": "EmployeePass678!"},
        "emp17": {"email": "emp17@assetdesk.example", "password": "EmployeePass901!"},
        "emp18": {"email": "emp18@assetdesk.example", "password": "EmployeePass234!"},
        "emp19": {"email": "emp19@assetdesk.example", "password": "EmployeePass567!"},
        "emp20": {"email": "emp20@assetdesk.example", "password": "EmployeePass890!"},
    }

    roles = [
        ("ADMIN", "Administrator", "Administrative operations across users, assets, tickets, reports, logs, and settings."),
        ("IT_SUPPORT", "IT Support", "Technical investigation, troubleshooting, maintenance, and resolution of assigned tickets."),
        ("EMPLOYEE", "Employee", "End user who views assigned assets, requests returns, raises tickets, and confirms resolutions."),
    ]

    if profile == "dev":
        people = [
            ("admin1", "Bhavya Mehta", "ADMIN", "ADM-001", "IT Operations", "IT Administrator", "HQ Floor 3"),
            ("admin2", "Sarah Johnson", "ADMIN", "ADM-002", "IT Operations", "Senior IT Administrator", "HQ Floor 3"),
            ("support1", "Rohan Kulkarni", "IT_SUPPORT", "IT-101", "IT Support", "Support Engineer", "HQ Floor 2"),
            ("support2", "Mike Chen", "IT_SUPPORT", "IT-102", "IT Support", "Senior Support Engineer", "HQ Floor 2"),
            ("support3", "Lisa Wong", "IT_SUPPORT", "IT-103", "IT Support", "Hardware Technician", "HQ Floor 2"),
            ("support4", "David Smith", "IT_SUPPORT", "IT-104", "IT Support", "Network Specialist", "HQ Floor 2"),
            ("support5", "Emma Davis", "IT_SUPPORT", "IT-105", "IT Support", "Software Support", "HQ Floor 2"),
            ("support6", "Carlos Ruiz", "IT_SUPPORT", "IT-106", "IT Support", "System Administrator", "HQ Floor 2"),
            ("support7", "Aisha Patel", "IT_SUPPORT", "IT-107", "IT Support", "Endpoint Specialist", "HQ Floor 2"),
            ("support8", "James Wilson", "IT_SUPPORT", "IT-108", "IT Support", "Security Analyst", "HQ Floor 2"),
            ("emp1", "Neha Joshi", "EMPLOYEE", "EMP-102", "Product Design", "Senior Designer", "HQ Floor 4"),
            ("emp2", "Vikram Deshmukh", "EMPLOYEE", "EMP-103", "Finance", "Financial Analyst", "HQ Floor 5"),
            ("emp3", "Priya Sharma", "EMPLOYEE", "EMP-104", "Marketing", "Marketing Manager", "HQ Floor 1"),
            ("emp4", "Arjun Rao", "EMPLOYEE", "EMP-105", "Engineering", "Software Engineer", "HQ Floor 3"),
            ("emp5", "Maya Chen", "EMPLOYEE", "EMP-106", "Engineering", "Frontend Developer", "HQ Floor 3"),
            ("emp6", "Sam Wilson", "EMPLOYEE", "EMP-107", "Engineering", "Backend Developer", "HQ Floor 3"),
            ("emp7", "Olivia Brown", "EMPLOYEE", "EMP-108", "HR", "HR Coordinator", "HQ Floor 1"),
            ("emp8", "Ethan Clark", "EMPLOYEE", "EMP-109", "Sales", "Sales Representative", "HQ Floor 1"),
            ("emp9", "Sophia Lee", "EMPLOYEE", "EMP-110", "Product", "Product Manager", "HQ Floor 4"),
            ("emp10", "Lucas Martin", "EMPLOYEE", "EMP-111", "Operations", "Operations Manager", "HQ Floor 5"),
            ("emp11", "Isabella Taylor", "EMPLOYEE", "EMP-112", "Design", "UX Designer", "HQ Floor 4"),
            ("emp12", "Mason Anderson", "EMPLOYEE", "EMP-113", "Finance", "Accountant", "HQ Floor 5"),
            ("emp13", "Charlotte Thomas", "EMPLOYEE", "EMP-114", "Marketing", "Content Specialist", "HQ Floor 1"),
            ("emp14", "Benjamin Jackson", "EMPLOYEE", "EMP-115", "Engineering", "DevOps Engineer", "HQ Floor 3"),
            ("emp15", "Amelia White", "EMPLOYEE", "EMP-116", "HR", "Recruiter", "HQ Floor 1"),
            ("emp16", "Elijah Harris", "EMPLOYEE", "EMP-117", "Sales", "Account Executive", "HQ Floor 1"),
            ("emp17", "Harper Martin", "EMPLOYEE", "EMP-118", "Product", "Product Analyst", "HQ Floor 4"),
            ("emp18", "Alexander Thompson", "EMPLOYEE", "EMP-119", "Operations", "Logistics Coordinator", "HQ Floor 5"),
            ("emp19", "Evelyn Garcia", "EMPLOYEE", "EMP-120", "Design", "Visual Designer", "HQ Floor 4"),
            ("emp20", "William Martinez", "EMPLOYEE", "EMP-121", "Finance", "Budget Analyst", "HQ Floor 5"),
        ]
    else:
        people = [
            ("admin1", "Maya Chen", "ADMIN", "ADM-001", "IT Operations", "IT Administrator", "HQ Floor 3"),
            ("admin2", "James Wilson", "ADMIN", "ADM-002", "IT Operations", "Senior IT Administrator", "HQ Floor 3"),
            ("support1", "Arjun Rao", "IT_SUPPORT", "IT-101", "IT Support", "Support Engineer", "HQ Floor 2"),
            ("support2", "Lisa Wong", "IT_SUPPORT", "IT-102", "IT Support", "Senior Support Engineer", "HQ Floor 2"),
            ("support3", "David Smith", "IT_SUPPORT", "IT-103", "IT Support", "Hardware Technician", "HQ Floor 2"),
            ("support4", "Emma Davis", "IT_SUPPORT", "IT-104", "IT Support", "Network Specialist", "HQ Floor 2"),
            ("support5", "Aisha Patel", "IT_SUPPORT", "IT-105", "IT Support", "Software Support", "HQ Floor 2"),
            ("support6", "Carlos Ruiz", "IT_SUPPORT", "IT-106", "IT Support", "System Administrator", "HQ Floor 2"),
            ("support7", "Mike Chen", "IT_SUPPORT", "IT-107", "IT Support", "Endpoint Specialist", "HQ Floor 2"),
            ("support8", "Olivia Brown", "IT_SUPPORT", "IT-108", "IT Support", "Security Analyst", "HQ Floor 2"),
            ("emp1", "Priya Sharma", "EMPLOYEE", "EMP-102", "Product Design", "Senior Designer", "HQ Floor 4"),
            ("emp2", "Sam Wilson", "EMPLOYEE", "EMP-103", "Finance", "Financial Analyst", "HQ Floor 5"),
            ("emp3", "Neha Joshi", "EMPLOYEE", "EMP-104", "Marketing", "Marketing Manager", "HQ Floor 1"),
            ("emp4", "Vikram Deshmukh", "EMPLOYEE", "EMP-105", "Engineering", "Software Engineer", "HQ Floor 3"),
            ("emp5", "Bhavya Mehta", "EMPLOYEE", "EMP-106", "Engineering", "Frontend Developer", "HQ Floor 3"),
            ("emp6", "Rohan Kulkarni", "EMPLOYEE", "EMP-107", "Engineering", "Backend Developer", "HQ Floor 3"),
            ("emp7", "Sarah Johnson", "EMPLOYEE", "EMP-108", "HR", "HR Coordinator", "HQ Floor 1"),
            ("emp8", "Emma Davis", "EMPLOYEE", "EMP-109", "Sales", "Sales Representative", "HQ Floor 1"),
            ("emp9", "Lucas Martin", "EMPLOYEE", "EMP-110", "Product", "Product Manager", "HQ Floor 4"),
            ("emp10", "Mason Anderson", "EMPLOYEE", "EMP-111", "Operations", "Operations Manager", "HQ Floor 5"),
            ("emp11", "Isabella Taylor", "EMPLOYEE", "EMP-112", "Design", "UX Designer", "HQ Floor 4"),
            ("emp12", "Benjamin Jackson", "EMPLOYEE", "EMP-113", "Finance", "Accountant", "HQ Floor 5"),
            ("emp13", "Charlotte Thomas", "EMPLOYEE", "EMP-114", "Marketing", "Content Specialist", "HQ Floor 1"),
            ("emp14", "Ethan Clark", "EMPLOYEE", "EMP-115", "Engineering", "DevOps Engineer", "HQ Floor 3"),
            ("emp15", "Amelia White", "EMPLOYEE", "EMP-116", "HR", "Recruiter", "HQ Floor 1"),
            ("emp16", "Elijah Harris", "EMPLOYEE", "EMP-117", "Sales", "Account Executive", "HQ Floor 1"),
            ("emp17", "Harper Martin", "EMPLOYEE", "EMP-118", "Product", "Product Analyst", "HQ Floor 4"),
            ("emp18", "Alexander Thompson", "EMPLOYEE", "EMP-119", "Operations", "Logistics Coordinator", "HQ Floor 5"),
            ("emp19", "Evelyn Garcia", "EMPLOYEE", "EMP-120", "Design", "Visual Designer", "HQ Floor 4"),
            ("emp20", "William Martinez", "EMPLOYEE", "EMP-121", "Finance", "Budget Analyst", "HQ Floor 5"),
        ]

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
                    active=True,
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

        admin_user = person(db, credentials["admin1"]["email"])

        if profile == "dev":
            seed_assets = [
                # Laptops
                ("LAP-001", "Laptop", "Apple", "MacBook Pro 14 M3", "ASSIGNED", "emp1", Decimal("169000.00"), "Apple India", "HQ Floor 4", "Product Design", "GOOD"),
                ("LAP-002", "Laptop", "Apple", "MacBook Pro 16 M3 Max", "ASSIGNED", "emp2", Decimal("249000.00"), "Apple India", "HQ Floor 3", "Engineering", "GOOD"),
                ("LAP-003", "Laptop", "Dell", "Latitude 5440", "ASSIGNED", "emp3", Decimal("89000.00"), "Dell India", "HQ Floor 1", "Marketing", "GOOD"),
                ("LAP-004", "Laptop", "Lenovo", "ThinkPad X1 Carbon Gen 12", "ASSIGNED", "emp4", Decimal("145000.00"), "Lenovo Partner", "HQ Floor 3", "Engineering", "GOOD"),
                ("LAP-005", "Laptop", "HP", "EliteBook 840 G10", "ASSIGNED", "emp5", Decimal("92000.00"), "HP Direct", "HQ Floor 3", "Engineering", "GOOD"),
                ("LAP-006", "Laptop", "Apple", "MacBook Air 13 M2", "AVAILABLE", None, Decimal("119000.00"), "Apple India", "IT Store", "IT Operations", "NEW"),
                ("LAP-007", "Laptop", "Dell", "Latitude 7440", "AVAILABLE", None, Decimal("105000.00"), "Dell India", "IT Store", "IT Operations", "NEW"),
                ("LAP-008", "Laptop", "Lenovo", "ThinkPad T14 Gen 5", "AVAILABLE", None, Decimal("98000.00"), "Lenovo Partner", "IT Store", "IT Operations", "NEW"),
                # Desktops
                ("DSK-001", "Desktop", "Dell", "Precision 3680 Tower", "ASSIGNED", "emp6", Decimal("112000.00"), "Dell India", "HQ Floor 3", "Engineering", "GOOD"),
                ("DSK-002", "Desktop", "HP", "ProDesk 400 G6", "ASSIGNED", "emp7", Decimal("54000.00"), "HP Direct", "HQ Floor 1", "HR", "GOOD"),
                ("DSK-003", "Desktop", "Apple", "iMac 24 M3", "ASSIGNED", "emp8", Decimal("135000.00"), "Apple India", "HQ Floor 4", "Design", "GOOD"),
                ("DSK-004", "Desktop", "Lenovo", "ThinkCentre M70q", "AVAILABLE", None, Decimal("48000.00"), "Lenovo Partner", "IT Store", "IT Operations", "NEW"),
                # Monitors
                ("MON-001", "Monitor", "BenQ", "PD2705Q 27\" 4K", "ASSIGNED", "emp1", Decimal("38000.00"), "BenQ Enterprise", "HQ Floor 4", "Product Design", "GOOD"),
                ("MON-002", "Monitor", "LG", "UltraFine 27\" 5K", "ASSIGNED", "emp2", Decimal("129000.00"), "LG Enterprise", "HQ Floor 3", "Engineering", "GOOD"),
                ("MON-003", "Monitor", "Dell", "UltraSharp U2723QE 27\"", "ASSIGNED", "emp3", Decimal("42000.00"), "Dell India", "HQ Floor 1", "Marketing", "GOOD"),
                ("MON-004", "Monitor", "Samsung", "Odyssey G5 32\" Curved", "AVAILABLE", None, Decimal("35000.00"), "Samsung India", "IT Store", "IT Operations", "NEW"),
                ("MON-005", "Monitor", "ASUS", "ProArt PA278QV 27\"", "AVAILABLE", None, Decimal("31000.00"), "ASUS India", "IT Store", "IT Operations", "NEW"),
                # Keyboards
                ("KEY-001", "Keyboard", "Keychron", "K2 Pro Mechanical", "ASSIGNED", "emp1", Decimal("11500.00"), "Keychron India", "HQ Floor 4", "Product Design", "GOOD"),
                ("KEY-002", "Keyboard", "Logitech", "MX Keys", "ASSIGNED", "emp2", Decimal("9500.00"), "Logitech", "HQ Floor 3", "Engineering", "GOOD"),
                ("KEY-003", "Keyboard", "Apple", "Magic Keyboard with Touch ID", "ASSIGNED", "emp3", Decimal("14900.00"), "Apple India", "HQ Floor 1", "Marketing", "GOOD"),
                ("KEY-004", "Keyboard", "Razer", "BlackWidow V4 Mechanical", "AVAILABLE", None, Decimal("18900.00"), "Razer Store", "IT Store", "IT Operations", "NEW"),
                ("KEY-005", "Keyboard", "Corsair", "K70 RGB Mechanical", "AVAILABLE", None, Decimal("15500.00"), "Corsair", "IT Store", "IT Operations", "NEW"),
                # Mice
                ("MOU-001", "Mouse", "Logitech", "MX Master 3S", "ASSIGNED", "emp1", Decimal("9200.00"), "Logitech", "HQ Floor 4", "Product Design", "GOOD"),
                ("MOU-002", "Mouse", "Apple", "Magic Mouse", "ASSIGNED", "emp2", Decimal("7500.00"), "Apple India", "HQ Floor 3", "Engineering", "GOOD"),
                ("MOU-003", "Mouse", "Razer", "DeathAdder V3 Pro", "AVAILABLE", None, Decimal("8900.00"), "Razer Store", "IT Store", "IT Operations", "NEW"),
                ("MOU-004", "Mouse", "Microsoft", "Surface Precision Mouse", "AVAILABLE", None, Decimal("6800.00"), "Microsoft India", "IT Store", "IT Operations", "NEW"),
                # Headphones
                ("HDP-001", "Other", "Sony", "WH-1000XM5 Noise Cancelling", "ASSIGNED", "emp4", Decimal("29900.00"), "Sony India", "HQ Floor 3", "Engineering", "GOOD"),
                ("HDP-002", "Other", "Bose", "QuietComfort 45", "ASSIGNED", "emp5", Decimal("27900.00"), "Bose", "HQ Floor 3", "Engineering", "GOOD"),
                ("HDP-003", "Other", "Apple", "AirPods Max", "AVAILABLE", None, Decimal("54900.00"), "Apple India", "IT Store", "IT Operations", "NEW"),
                ("HDP-004", "Other", "Sennheiser", "HD 450BT Wireless", "AVAILABLE", None, Decimal("14900.00"), "Sennheiser", "IT Store", "IT Operations", "NEW"),
                # Printers
                ("PRI-001", "Printer", "Brother", "HL-L5210DN Laser", "UNDER_REPAIR", None, Decimal("29500.00"), "Brother Direct", "HQ Floor 2", "IT Operations", "FAIR"),
                ("PRI-002", "Printer", "HP", "LaserJet Pro MFP M428fdw", "AVAILABLE", None, Decimal("32000.00"), "HP Direct", "IT Store", "IT Operations", "NEW"),
                ("PRI-003", "Printer", "Canon", "imageCLASS MF445dw", "AVAILABLE", None, Decimal("28000.00"), "Canon India", "IT Store", "IT Operations", "NEW"),
                # Tablets
                ("TAB-001", "Other", "Apple", "iPad Pro 12.9 M2", "ASSIGNED", "emp9", Decimal("109900.00"), "Apple India", "HQ Floor 4", "Product", "GOOD"),
                ("TAB-002", "Other", "Samsung", "Galaxy Tab S9 Ultra", "AVAILABLE", None, Decimal("95000.00"), "Samsung India", "IT Store", "IT Operations", "NEW"),
                # Webcams
                ("WEB-001", "Other", "Logitech", "Brio 4K Ultra HD", "AVAILABLE", None, Decimal("18500.00"), "Logitech", "IT Store", "IT Operations", "NEW"),
                ("WEB-002", "Other", "Poly", "Studio P15", "AVAILABLE", None, Decimal("22000.00"), "Poly", "IT Store", "IT Operations", "NEW"),
                # Docking stations
                ("DOC-001", "Other", "Dell", "WD22TB4 Thunderbolt 4", "AVAILABLE", None, Decimal("24000.00"), "Dell India", "IT Store", "IT Operations", "NEW"),
                ("DOC-002", "Other", "Lenovo", "ThinkPad Universal USB-C", "AVAILABLE", None, Decimal("18000.00"), "Lenovo Partner", "IT Store", "IT Operations", "NEW"),
            ]
        else:
            seed_assets = [
                # Laptops
                ("LAP-001", "Laptop", "Apple", "MacBook Pro 14 M3", "ASSIGNED", "emp1", Decimal("169000.00"), "Apple India", "HQ Floor 4", "Product Design", "GOOD"),
                ("LAP-002", "Laptop", "Apple", "MacBook Pro 16 M3 Max", "ASSIGNED", "emp2", Decimal("249000.00"), "Apple India", "HQ Floor 3", "Engineering", "GOOD"),
                ("LAP-003", "Laptop", "Dell", "Latitude 5440", "ASSIGNED", "emp3", Decimal("89000.00"), "Dell India", "HQ Floor 1", "Marketing", "GOOD"),
                ("LAP-004", "Laptop", "Lenovo", "ThinkPad X1 Carbon Gen 12", "ASSIGNED", "emp4", Decimal("145000.00"), "Lenovo Partner", "HQ Floor 3", "Engineering", "GOOD"),
                ("LAP-005", "Laptop", "HP", "EliteBook 840 G10", "ASSIGNED", "emp5", Decimal("92000.00"), "HP Direct", "HQ Floor 3", "Engineering", "GOOD"),
                ("LAP-006", "Laptop", "Apple", "MacBook Air 13 M2", "AVAILABLE", None, Decimal("119000.00"), "Apple India", "IT Store", "IT Operations", "NEW"),
                ("LAP-007", "Laptop", "Dell", "Latitude 7440", "AVAILABLE", None, Decimal("105000.00"), "Dell India", "IT Store", "IT Operations", "NEW"),
                ("LAP-008", "Laptop", "Lenovo", "ThinkPad T14 Gen 5", "AVAILABLE", None, Decimal("98000.00"), "Lenovo Partner", "IT Store", "IT Operations", "NEW"),
                # Desktops
                ("DSK-001", "Desktop", "Dell", "Precision 3680 Tower", "ASSIGNED", "emp6", Decimal("112000.00"), "Dell India", "HQ Floor 3", "Engineering", "GOOD"),
                ("DSK-002", "Desktop", "HP", "ProDesk 400 G6", "ASSIGNED", "emp7", Decimal("54000.00"), "HP Direct", "HQ Floor 1", "HR", "GOOD"),
                ("DSK-003", "Desktop", "Apple", "iMac 24 M3", "ASSIGNED", "emp8", Decimal("135000.00"), "Apple India", "HQ Floor 4", "Design", "GOOD"),
                ("DSK-004", "Desktop", "Lenovo", "ThinkCentre M70q", "AVAILABLE", None, Decimal("48000.00"), "Lenovo Partner", "IT Store", "IT Operations", "NEW"),
                # Monitors
                ("MON-001", "Monitor", "BenQ", "PD2705Q 27\" 4K", "ASSIGNED", "emp1", Decimal("38000.00"), "BenQ Enterprise", "HQ Floor 4", "Product Design", "GOOD"),
                ("MON-002", "Monitor", "LG", "UltraFine 27\" 5K", "ASSIGNED", "emp2", Decimal("129000.00"), "LG Enterprise", "HQ Floor 3", "Engineering", "GOOD"),
                ("MON-003", "Monitor", "Dell", "UltraSharp U2723QE 27\"", "ASSIGNED", "emp3", Decimal("42000.00"), "Dell India", "HQ Floor 1", "Marketing", "GOOD"),
                ("MON-004", "Monitor", "Samsung", "Odyssey G5 32\" Curved", "AVAILABLE", None, Decimal("35000.00"), "Samsung India", "IT Store", "IT Operations", "NEW"),
                ("MON-005", "Monitor", "ASUS", "ProArt PA278QV 27\"", "AVAILABLE", None, Decimal("31000.00"), "ASUS India", "IT Store", "IT Operations", "NEW"),
                # Keyboards
                ("KEY-001", "Keyboard", "Keychron", "K2 Pro Mechanical", "ASSIGNED", "emp1", Decimal("11500.00"), "Keychron India", "HQ Floor 4", "Product Design", "GOOD"),
                ("KEY-002", "Keyboard", "Logitech", "MX Keys", "ASSIGNED", "emp2", Decimal("9500.00"), "Logitech", "HQ Floor 3", "Engineering", "GOOD"),
                ("KEY-003", "Keyboard", "Apple", "Magic Keyboard with Touch ID", "ASSIGNED", "emp3", Decimal("14900.00"), "Apple India", "HQ Floor 1", "Marketing", "GOOD"),
                ("KEY-004", "Keyboard", "Razer", "BlackWidow V4 Mechanical", "AVAILABLE", None, Decimal("18900.00"), "Razer Store", "IT Store", "IT Operations", "NEW"),
                ("KEY-005", "Keyboard", "Corsair", "K70 RGB Mechanical", "AVAILABLE", None, Decimal("15500.00"), "Corsair", "IT Store", "IT Operations", "NEW"),
                # Mice
                ("MOU-001", "Mouse", "Logitech", "MX Master 3S", "ASSIGNED", "emp1", Decimal("9200.00"), "Logitech", "HQ Floor 4", "Product Design", "GOOD"),
                ("MOU-002", "Mouse", "Apple", "Magic Mouse", "ASSIGNED", "emp2", Decimal("7500.00"), "Apple India", "HQ Floor 3", "Engineering", "GOOD"),
                ("MOU-003", "Mouse", "Razer", "DeathAdder V3 Pro", "AVAILABLE", None, Decimal("8900.00"), "Razer Store", "IT Store", "IT Operations", "NEW"),
                ("MOU-004", "Mouse", "Microsoft", "Surface Precision Mouse", "AVAILABLE", None, Decimal("6800.00"), "Microsoft India", "IT Store", "IT Operations", "NEW"),
                # Headphones
                ("HDP-001", "Other", "Sony", "WH-1000XM5 Noise Cancelling", "ASSIGNED", "emp4", Decimal("29900.00"), "Sony India", "HQ Floor 3", "Engineering", "GOOD"),
                ("HDP-002", "Other", "Bose", "QuietComfort 45", "ASSIGNED", "emp5", Decimal("27900.00"), "Bose", "HQ Floor 3", "Engineering", "GOOD"),
                ("HDP-003", "Other", "Apple", "AirPods Max", "AVAILABLE", None, Decimal("54900.00"), "Apple India", "IT Store", "IT Operations", "NEW"),
                ("HDP-004", "Other", "Sennheiser", "HD 450BT Wireless", "AVAILABLE", None, Decimal("14900.00"), "Sennheiser", "IT Store", "IT Operations", "NEW"),
                # Printers
                ("PRI-001", "Printer", "Brother", "HL-L5210DN Laser", "UNDER_REPAIR", None, Decimal("29500.00"), "Brother Direct", "HQ Floor 2", "IT Operations", "FAIR"),
                ("PRI-002", "Printer", "HP", "LaserJet Pro MFP M428fdw", "AVAILABLE", None, Decimal("32000.00"), "HP Direct", "IT Store", "IT Operations", "NEW"),
                ("PRI-003", "Printer", "Canon", "imageCLASS MF445dw", "AVAILABLE", None, Decimal("28000.00"), "Canon India", "IT Store", "IT Operations", "NEW"),
                # Tablets
                ("TAB-001", "Other", "Apple", "iPad Pro 12.9 M2", "ASSIGNED", "emp9", Decimal("109900.00"), "Apple India", "HQ Floor 4", "Product", "GOOD"),
                ("TAB-002", "Other", "Samsung", "Galaxy Tab S9 Ultra", "AVAILABLE", None, Decimal("95000.00"), "Samsung India", "IT Store", "IT Operations", "NEW"),
                # Webcams
                ("WEB-001", "Other", "Logitech", "Brio 4K Ultra HD", "AVAILABLE", None, Decimal("18500.00"), "Logitech", "IT Store", "IT Operations", "NEW"),
                ("WEB-002", "Other", "Poly", "Studio P15", "AVAILABLE", None, Decimal("22000.00"), "Poly", "IT Store", "IT Operations", "NEW"),
                # Docking stations
                ("DOC-001", "Other", "Dell", "WD22TB4 Thunderbolt 4", "AVAILABLE", None, Decimal("24000.00"), "Dell India", "IT Store", "IT Operations", "NEW"),
                ("DOC-002", "Other", "Lenovo", "ThinkPad Universal USB-C", "AVAILABLE", None, Decimal("18000.00"), "Lenovo Partner", "IT Store", "IT Operations", "NEW"),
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
