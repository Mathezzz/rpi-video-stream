"""Testes unitários para o cliente Raspberry Pi (sem câmera física)."""

import numpy as np

from rpi_client.capture_stream import encode_frame_jpeg, parse_args


def test_encode_frame_jpeg_valid() -> None:
    """Codifica uma imagem sintética em JPEG válido."""
    frame = np.zeros((48, 64, 3), dtype=np.uint8)
    encoded = encode_frame_jpeg(frame, quality=85)
    assert encoded is not None
    assert encoded.startswith(b"\xff\xd8")
    assert encoded.endswith(b"\xff\xd9")


def test_encode_frame_jpeg_empty_returns_none() -> None:
    """Retorna None para frame vazio."""
    empty_frame = np.array([], dtype=np.uint8)
    assert encode_frame_jpeg(empty_frame) is None


def test_parse_args_cli_overrides() -> None:
    """Verifica override de argumentos via CLI e clamp de qualidade."""
    config = parse_args(
        [
            "--server-url",
            "ws://192.168.0.50:8000/ws/ingest",
            "--width",
            "1280",
            "--height",
            "720",
            "--fps",
            "30",
            "--quality",
            "150",
        ]
    )
    assert config.server_url == "ws://192.168.0.50:8000/ws/ingest"
    assert config.width == 1280
    assert config.height == 720
    assert config.fps == 30
    assert config.quality == 100
