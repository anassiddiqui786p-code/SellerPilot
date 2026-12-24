import pytest
from fastapi.testclient import TestClient
from backend.main import app, seed_default_tax_rules
from backend.database import init_db, SessionLocal

@pytest.fixture(scope="session", autouse=True)
def setup_test_database():
    """Ensure database schema is created and seeded for tests."""
    init_db()
    db = SessionLocal()
    try:
        seed_default_tax_rules(db)
        from backend.models.seed_categories import seed_categories_and_attributes
        seed_categories_and_attributes(db)
    finally:
        db.close()

@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c
