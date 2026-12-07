from fastapi.testclient import TestClient
from app import app

client = TestClient(app)

def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

def test_customer_audit():
    payload = {
        "occupation": "教师",
        "company": "示例餐饮有限公司",
        "address": "示例市"
    }
    r = client.post("/audit/customer", json=payload)
    assert r.status_code == 200
    assert r.json()["result"] == "manual_review"
