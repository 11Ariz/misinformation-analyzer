"""
Idempotent database seeder for roles, default admin user, and sample claims.
Runs automatically on startup when the database is empty.
"""
import logging
from app.database.session import SessionLocal
from app.models.role import Role
from app.models.user import User
from app.models.claim import Claim
from app.core.security import hash_password

logger = logging.getLogger(__name__)


def seed_initial_data(analyze_samples: bool = False):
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
            logger.info("Seeded default admin user: %s", admin_email)

        if analyze_samples and db.query(Claim).count() == 0:
            from app.services.analysis_service import analyze_claim
            samples = [
                "Drinking bleach cures COVID-19 and viral infections.",
                "WHO study shows seasonal vaccination reduces severe hospitalization rates.",
                "Unconfirmed rumor claims central bank will ban digital wallets next Monday.",
            ]
            for text in samples:
                c = Claim(claim_text=text, submitted_by=admin_user.user_id)
                db.add(c)
                db.commit()
                db.refresh(c)
                analyze_claim(db, c, skip_live_search=True)
            logger.info("Seeded %d sample claims.", len(samples))
    finally:
        db.close()
