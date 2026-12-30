"""Testes automatizados para o servidor FastAPI de streaming."""

from fastapi.testclient import TestClient

from server.app import app


def test_health_endpoint() -> None:
    """Verifica se /health retorna 200 e estrutura esperada."""
    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "has_frame" in data
    assert "frame_count" in data
    assert "last_frame_timestamp" in data


def test_index_page() -> None:
    """Verifica se a página inicial retorna HTML com referência ao stream."""
    client = TestClient(app)
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "/stream.mjpg" in response.text


def test_ws_ingest_valid_and_empty_payloads() -> None:
    """Testa ingestão de bytes JPEG válidos e tratamento de payload vazio."""
    client = TestClient(app)
    before = client.get("/health").json()
    initial_count = before["frame_count"]

    fake_jpeg = b"\xff\xd8\xff\xe0test-jpeg-payload\xff\xd9"
    with client.websocket_connect("/ws/ingest") as websocket:
        websocket.send_bytes(b"")
        websocket.send_bytes(fake_jpeg)

    after = client.get("/health").json()
    assert after["has_frame"] is True
    assert after["frame_count"] == initial_count + 1
    assert after["last_frame_timestamp"] is not None
