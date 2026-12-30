from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from api import main


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(main, "HOSTED", True)
    monkeypatch.setattr(main, "stores", {})
    return TestClient(main.app)


def test_demo(client):
    assert client.get("/stats?demo=true").json()["documents"] == 6
    assert client.post("/sync-demo").json()["documents"] == 6
    answer = client.post(
        "/ask", json=dict(query="What is the refund policy?", demo=True)
    ).json()
    assert "14 days" in answer["answer"] and answer["sources"] == ["refunds.txt"]
    assert not client.post(
        "/ask", json=dict(query="What is the dental premium?", demo=True)
    ).json()["sources"]


def test_selection(client, monkeypatch):
    drive = Mock()
    drive.files.return_value = iter(
        [dict(id="abc", name="Policy", mimeType="text/plain")]
    )
    drive.read.return_value = b"Demo text for this session"
    monkeypatch.setattr(main, "SelectedDrive", lambda token, ids: drive)
    res = client.post(
        "/sync-drive", headers={"Authorization": "Bearer fake"}, json={"ids": ["abc"]}
    )
    assert res.json()["passages"][0]["chunk_text"] == "Demo text for this session"
    assert "no-store" in res.headers["Cache-Control"]
    assert client.get("/documents").json() == []
    assert client.get("/stats").json()["documents"] == 0
    assert client.post("/sync-drive").status_code == 400
