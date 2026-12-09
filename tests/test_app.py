import pytest

from app import MemoryStore, create_app


@pytest.fixture
def client():
    app = create_app(store=MemoryStore())
    app.config["TESTING"] = True
    return app.test_client()


def test_index(client):
    res = client.get("/")
    assert res.status_code == 200
    assert res.get_json()["service"] == "flask-cicd-pipeline"


def test_health(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.get_json() == {"status": "ok"}


def test_add_and_list_items(client):
    assert client.post("/items", json={"name": "docker"}).status_code == 201
    assert client.get("/items").get_json() == {"items": ["docker"]}


@pytest.mark.parametrize("payload", [{}, {"name": ""}, {"name": "x" * 101}])
def test_add_item_validation(client, payload):
    assert client.post("/items", json=payload).status_code == 400


def test_metrics_exposed(client):
    client.get("/")
    res = client.get("/metrics")
    assert res.status_code == 200
    assert b"http_requests_total" in res.data
