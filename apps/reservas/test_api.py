from backend import main
from fastapi.testclient import TestClient


def test_bookings(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DB", str(tmp_path / "test.sqlite"))
    client = TestClient(main.app)
    assert client.get("/health").status_code == 200
    data = {"day": "2099-04-02", "hour": 9, "alias": "Gaviota", "room": "Pino"}
    url = "/api/bookings"
    for invalid in [
        {"hour": 7},
        {"hour": 19},
        {"day": "2000-01-01"},
        {"alias": " "},
        {"room": "Sala X"},
    ]:
        assert client.post(url, json=data | invalid).status_code == 422
    assert client.post(url, json=data).status_code == 201
    assert client.post(url, json=data).status_code == 409
    assert client.post(url, json=data | {"room": "Olivo"}).status_code == 201
    assert len(client.get(url + "?day=2099-04-02").json()) == 2
    assert not client.get(url + "?day=2099-04-03").json()
    assert client.delete(url + "/1").status_code == 200
    assert client.delete(url + "/1").status_code == 404
    assert client.post(url, json=data).status_code == 201
