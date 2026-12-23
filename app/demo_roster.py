"""Fill the local development roster to the requested role totals."""
import json
import secrets
from pathlib import Path
from sqlalchemy import func, select, text
from app.config import settings
from app.database import Session
from app.models import EmployeeProfile, User
from app.services.accounts import hasher

TARGETS = {"EMPLOYEE": 50, "IT_SUPPORT": 10, "ADMIN": 2}
FIRST = "Aditi Aman Anika Dev Diya Isha Kiran Neel Riya Tara".split()
LAST = "Shah Roy Menon Bose Mehta Iyer Malik Sethi".split()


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
        temp = path.with_suffix(".tmp")
        temp.write_text(json.dumps(accounts,indent=2))
        temp.replace(path)


if __name__ == "__main__":
    populate()
