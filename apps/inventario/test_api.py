from backend import main
from fastapi.testclient import TestClient


def test_inventory(monkeypatch, tmp_path):
    monkeypatch.setattr(main, "DB", str(tmp_path / "test.sqlite"))
    client = TestClient(main.app)
    assert client.get("/health").json()["status"] == "ok"
    url = "/api/products"
    item = {"name": "  Monitor ", "group": "Oficina", "stock": 4, "minimum": 2}
    assert client.post(url, json=dict(item, stock=-1)).status_code == 422
    assert client.post(url, json=dict(item, name=" ")).status_code == 422
    assert client.post(url, json=item).status_code == 201
    assert client.post(url, json=item).status_code == 409
    assert client.get(url).json()[0]["name"] == "Monitor"
    url += "/1/movements"
    for qty, status in [
        (0, 422),
        (1.2, 422),
        (-5, 409),
        (2, 200),
        (-6, 200),
        (-1, 409),
    ]:
        assert client.post(url, json={"delta": qty}).status_code == status
    assert (
        client.post("/api/products/2/movements", json={"delta": 1}).status_code == 404
    )
    assert TestClient(main.app).get("/api/products").json()[0]["stock"] == 0
