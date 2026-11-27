import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.main import app
from app.database import Base, get_db


@pytest.fixture()
def client():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)

    @event.listens_for(engine, "connect")
    def _fk_on(dbapi_conn, _):
        dbapi_conn.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, autoflush=False)

    def override():
        db = Session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override
    c = TestClient(app)
    c.post("/auth/register", json={"username": "evgeniy", "password": "secret123"})
    tok = c.post("/auth/login", data={"username": "evgeniy", "password": "secret123"}).json()["access_token"]
    c.headers["Authorization"] = f"Bearer {tok}"
    yield c
    app.dependency_overrides.clear()


def test_unauthorized():
    assert TestClient(app).get("/tasks").status_code == 401


def test_crud_and_status(client):
    r = client.post("/tasks", json={"title": "Write ERD"})
    assert r.status_code == 201
    tid = r.json()["id"]
    assert client.put(f"/tasks/{tid}", json={"title": "ERD v2"}).json()["title"] == "ERD v2"
    assert client.patch(f"/tasks/{tid}/status", json={"status": "done"}).json()["status"] == "done"
    assert client.delete(f"/tasks/{tid}").status_code == 204
    assert client.get(f"/tasks/{tid}").status_code == 404


def test_filter_and_sql_injection(client):
    client.post("/tasks", json={"title": "A", "status": "done"})
    client.post("/tasks", json={"title": "B"})
    assert len(client.get("/tasks", params={"status": "done"}).json()) == 1
    r = client.get("/tasks", params={"search": "'; DROP TABLE tasks; --"})
    assert r.status_code == 200 and r.json() == []
    assert len(client.get("/tasks").json()) == 2


def test_analytics(client):
    client.post("/tasks", json={"title": "A", "status": "done"})
    client.post("/tasks", json={"title": "B"})
    s = client.get("/analytics/summary").json()
    assert s["total"] == 2 and s["by_status"]["done"] == 1 and s["done_percent"] == 50.0
    assert client.get("/analytics/chart").content[:4] == b"\x89PNG"


def test_bad_login():
    r = TestClient(app).post("/auth/login", data={"username": "nobody", "password": "x"})
    assert r.status_code == 401


def test_register_duplicate(client):
    r = client.post("/auth/register", json={"username": "evgeniy", "password": "secret123"})
    assert r.status_code == 409


def test_topics_and_invalid_fk(client):
    assert client.post("/topics", json={"name": "Backend"}).status_code == 201
    assert client.post("/topics", json={"name": "Backend"}).status_code == 409
    assert client.post("/tasks", json={"title": "X", "topic_id": 999}).status_code == 400


def test_validation_and_404(client):
    assert client.post("/tasks", json={}).status_code == 422
    assert client.post("/tasks", json={"title": "A", "status": "wrong"}).status_code == 422
    assert client.get("/tasks/999").status_code == 404
    assert client.delete("/tasks/999").status_code == 404
    assert client.patch("/tasks/999/status", json={"status": "done"}).status_code == 404


def test_pagination_and_search(client):
    for n in ["Alpha", "Beta", "Gamma"]:
        client.post("/tasks", json={"title": n})
    assert len(client.get("/tasks", params={"limit": 2}).json()) == 2
    assert len(client.get("/tasks", params={"limit": 2, "offset": 2}).json()) == 1
    found = client.get("/tasks", params={"search": "alph"}).json()
    assert [t["title"] for t in found] == ["Alpha"]


def test_sql_injection_in_login_and_search(client):
    r = TestClient(app).post("/auth/login", data={"username": "' OR '1'='1", "password": "' OR '1'='1"})
    assert r.status_code == 401
    client.get("/tasks", params={"search": "%'; DROP TABLE tasks; --"})
    assert client.get("/tasks").status_code == 200


def test_chart_validation(client):
    assert client.get("/analytics/chart", params={"by": "bad"}).status_code == 422
    for by in ("status", "topic", "assignee"):
        assert client.get("/analytics/chart", params={"by": by}).content[:4] == b"\x89PNG"