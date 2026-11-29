"""
Seed the database with default roles, admin/analyst users, and sample claims.
Run with: python seed.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

from app.database.session import SessionLocal, engine, Base
from app.models import role, user, token, claim, source, article, propagation, investigation, audit, report  # noqa: F401
from app.models.role import Role
from app.models.user import User
from app.models.claim import Claim
from app.services.analysis_service import analyze_claim
from app.core.security import hash_password


def seed():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        roles = [
            {"role_name": "admin", "description": "Platform administrator"},
            {"role_name": "research_analyst", "description": "Research analyst with full analysis access"},
            {"role_name": "fact_checker", "description": "Fact checker with verification access"},
            {"role_name": "general_user", "description": "General platform user"},
            {"role_name": "guest", "description": "Guest with read-only public access"},
        ]
        created_roles = {}
        for r in roles:
            existing = db.query(Role).filter(Role.role_name == r["role_name"]).first()
            if not existing:
                obj = Role(**r)
                db.add(obj)
                db.commit()
                db.refresh(obj)
                created_roles[r["role_name"]] = obj
            else:
                created_roles[r["role_name"]] = existing

        admin_email = "admin@misinfo.example.com"
        admin_user = db.query(User).filter(User.email == admin_email).first()
        if not admin_user:
            admin_user = User(
                full_name="System Administrator",
                email=admin_email,
                password_hash=hash_password("Admin@MisInfo2024!"),
                role_id=created_roles["admin"].role_id,
                is_verified=True,
                is_active=True,
                organization="MisInfo Lab",
            )
            db.add(admin_user)
            db.commit()
            db.refresh(admin_user)
            print(f"Created admin: {admin_email} / Admin@MisInfo2024!")

        if db.query(Claim).count() == 0:
            samples = [
                "Breaking hoax: drinking bleach cures viral infections, fake doctors claim online.",
                "WHO study shows seasonal vaccination reduces severe hospitalization rates by over 70 percent.",
                "Unconfirmed rumor claims central bank will ban digital wallets next Monday.",
            ]
            for text in samples:
                c = Claim(claim_text=text, submitted_by=admin_user.user_id)
                db.add(c)
                db.commit()
                db.refresh(c)
                analyze_claim(db, c)
            print(f"Seeded {len(samples)} sample claims.")

        print("Seeding complete!")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
