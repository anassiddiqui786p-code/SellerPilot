import pytest

def test_root_endpoint(client):
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["app"] == "SellerPilot AI"
    assert data["status"] == "online"
    assert "health" in data

def test_health_endpoint(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] in ["healthy", "degraded"]
    assert data["database"]["status"] == "connected"
    assert data["database"]["wal_active"] is True
    assert data["database"]["foreign_keys"] == "ON"
    assert data["database"]["table_count"] >= 15
    assert data["system_resources"]["process_ram_mb"] > 0
    assert "configured_provider" in data["ai_status"]
