import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database.session import Base, get_db
from app.models.role import Role
from app.models.user import User
from app.core.security import hash_password

SQLALCHEMY_TEST_URL = "sqlite:///:memory:"
test_engine = create_engine(
    SQLALCHEMY_TEST_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(scope="module")
def client():
    Base.metadata.create_all(bind=test_engine)
    db = TestingSessionLocal()
    for r_name in ["admin", "research_analyst", "fact_checker", "general_user", "guest"]:
        if not db.query(Role).filter(Role.role_name == r_name).first():
            db.add(Role(role_name=r_name, description=r_name))
    db.commit()
    admin_role = db.query(Role).filter(Role.role_name == "admin").first()
    if not db.query(User).filter(User.email == "admin@example.com").first():
        db.add(User(
            full_name="Test Admin",
            email="admin@example.com",
            password_hash=hash_password("AdminPassword123!"),
            role_id=admin_role.role_id,
            is_verified=True,
            is_active=True,
        ))
        db.commit()
    db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=test_engine)


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_register_missing_fields(client):
    r = client.post("/api/v1/auth/register", json={"email": "test@test.com"})
    assert r.status_code == 422


def test_register_short_password(client):
    r = client.post("/api/v1/auth/register", json={"full_name": "Test User", "email": "test@test.com", "password": "short"})
    assert r.status_code == 422


def test_register_and_login_flow(client):
    r = client.post("/api/v1/auth/register", json={
        "full_name": "Alice Researcher",
        "email": "alice@example.com",
        "password": "StrongPassword123!",
        "organization": "Test Lab",
    })
    assert r.status_code == 201
    assert r.json()["is_verified"] is True

    login_r = client.post("/api/v1/auth/login", json={
        "email": "alice@example.com",
        "password": "StrongPassword123!",
    })
    assert login_r.status_code == 200
    token = login_r.json()["access_token"]
    assert token

    me_r = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_r.status_code == 200
    assert me_r.json()["email"] == "alice@example.com"
    assert me_r.json()["role"] == "general_user"

    # General user must NOT access admin endpoint (RBAC check)
    admin_r = client.get("/api/v1/admin/users", headers={"Authorization": f"Bearer {token}"})
    assert admin_r.status_code == 403


def test_admin_rbac_and_claim_lifecycle(client):
    login_r = client.post("/api/v1/auth/login", json={
        "email": "admin@example.com",
        "password": "AdminPassword123!",
    })
    assert login_r.status_code == 200
    token = login_r.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Admin can view users
    users_r = client.get("/api/v1/admin/users", headers=headers)
    assert users_r.status_code == 200
    assert len(users_r.json()) >= 1

    # Submit a claim
    claim_r = client.post("/api/v1/claims", json={
        "claim_text": "This is a completely fake hoax about miracle water curing all diseases.",
    }, headers=headers)
    assert claim_r.status_code == 201
    claim_id = claim_r.json()["claim_id"]

    # SSRF protection blocks localhost URLs
    ssrf_r = client.post("/api/v1/claims", json={
        "source_url": "http://127.0.0.1:8000/admin",
    }, headers=headers)
    assert ssrf_r.status_code == 400

    # Analysis is available
    analysis_r = client.get(f"/api/v1/claims/{claim_id}/analysis", headers=headers)
    assert analysis_r.status_code == 200
    assert analysis_r.json()["classification"] in ("fact_checked_false", "disputed_by_evidence")

    # Propagation graph & metrics
    graph_r = client.get(f"/api/v1/propagation/{claim_id}/graph", headers=headers)
    assert graph_r.status_code == 200
    assert len(graph_r.json()["nodes"]) > 0

    # Investigation + Report
    inv_r = client.post("/api/v1/investigations", json={"claim_id": claim_id, "priority": "high"}, headers=headers)
    assert inv_r.status_code == 201

    rep_r = client.post(f"/api/v1/reports?claim_id={claim_id}&format=json", headers=headers)
    assert rep_r.status_code == 201
    rep_id = rep_r.json()["report_id"]

    dl_pdf = client.get(f"/api/v1/reports/{rep_id}/download?format=pdf", headers=headers)
    assert dl_pdf.status_code == 200
    assert dl_pdf.headers["content-type"] == "application/pdf"


def test_login_nonexistent_user(client):
    r = client.post("/api/v1/auth/login", json={"email": "nobody@test.com", "password": "SomeLongPassword123"})
    assert r.status_code == 401


def test_forgot_password_always_200(client):
    r = client.post("/api/v1/auth/forgot-password", json={"email": "nobody@nowhere.com"})
    assert r.status_code == 200
