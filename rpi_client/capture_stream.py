"""Cliente de captura de vídeo (OpenCV) e envio via WebSocket para o servidor FastAPI."""

from __future__ import annotations

import argparse
import asyncio
import logging
import os
from dataclasses import dataclass
from typing import Any

import cv2
import numpy as np
import websockets

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class StreamConfig:
    """Configuração de captura e envio do stream."""

    server_url: str
    width: int
    height: int
    fps: int
    quality: int
    camera_index: int = 0
    reconnect_delay: float = 2.0


def parse_args(argv: list[str] | None = None) -> StreamConfig:
    """Faz o parse dos argumentos CLI com fallback para variáveis de ambiente."""
    parser = argparse.ArgumentParser(
        description="Captura frames da câmera e envia em JPEG via WebSocket."
    )
    parser.add_argument(
        "--server-url",
        default=os.getenv("RPI_SERVER_URL", "ws://localhost:8000/ws/ingest"),
        help="URL WebSocket do servidor (ex: ws://192.168.0.10:8000/ws/ingest).",
    )
    parser.add_argument(
        "--width",
        type=int,
        default=int(os.getenv("RPI_WIDTH", "640")),
        help="Largura do frame em pixels.",
    )
    parser.add_argument(
        "--height",
        type=int,
        default=int(os.getenv("RPI_HEIGHT", "480")),
        help="Altura do frame em pixels.",
    )
    parser.add_argument(
        "--fps",
        type=int,
        default=int(os.getenv("RPI_FPS", "15")),
        help="Taxa alvo de frames por segundo.",
    )
    parser.add_argument(
        "--quality",
        type=int,
        default=int(os.getenv("RPI_QUALITY", "80")),
        help="Qualidade JPEG (1 a 100).",
    )
    parser.add_argument(
        "--camera-index",
        type=int,
        default=int(os.getenv("RPI_CAMERA_INDEX", "0")),
        help="Índice da câmera no OpenCV.",
    )
    parser.add_argument(
        "--reconnect-delay",
        type=float,
        default=float(os.getenv("RPI_RECONNECT_DELAY", "2.0")),
        help="Intervalo em segundos antes de tentar reconectar.",
    )

    args = parser.parse_args(argv)
    quality = max(1, min(100, args.quality))
    fps = max(1, args.fps)

    return StreamConfig(
        server_url=args.server_url,
        width=args.width,
        height=args.height,
        fps=fps,
        quality=quality,
        camera_index=args.camera_index,
        reconnect_delay=max(0.1, args.reconnect_delay),
    )


def encode_frame_jpeg(frame: np.ndarray, quality: int = 80) -> bytes | None:
    """Codifica um frame OpenCV (ndarray) em bytes JPEG."""
    if frame is None or frame.size == 0:
        return None

    clamped_quality = max(1, min(100, int(quality)))
    encode_params = [int(cv2.IMWRITE_JPEG_QUALITY), clamped_quality]
    success, encoded = cv2.imencode(".jpg", frame, encode_params)
    if not success:
        return None
    return encoded.tobytes()


def open_camera(config: StreamConfig) -> Any:
    """Abre e configura a câmera via OpenCV."""
    cap = cv2.VideoCapture(config.camera_index)
    if not cap.isOpened():
        cap.release()
        raise RuntimeError(
            f"Não foi possível abrir a câmera no índice {config.camera_index}."
        )

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.width)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.height)
    cap.set(cv2.CAP_PROP_FPS, config.fps)
    return cap


async def stream_frames(config: StreamConfig) -> None:
    """Captura frames continuamente e envia via WebSocket com reconexão automática."""
    frame_interval = 1.0 / config.fps
    cap: Any | None = None

    try:
        while True:
            try:
                if cap is None or not cap.isOpened():
                    cap = open_camera(config)
                    logger.info("Câmera aberta no índice %d.", config.camera_index)

                logger.info("Conectando ao servidor WebSocket: %s", config.server_url)
                async with websockets.connect(config.server_url) as websocket:
                    logger.info("Conectado ao servidor: %s", config.server_url)
                    consecutive_failures = 0
                    while True:
                        loop_start = asyncio.get_running_loop().time()
                        ok, frame = cap.read()
                        if not ok:
                            consecutive_failures += 1
                            logger.warning(
                                "Falha ao ler frame da câmera (%d/5).",
                                consecutive_failures,
                            )
                            if consecutive_failures >= 5:
                                logger.warning(
                                    "Reiniciando câmera após falhas consecutivas..."
                                )
                                cap.release()
                                cap = None
                                await asyncio.sleep(config.reconnect_delay)
                                break
                            await asyncio.sleep(0.1)
                            continue

                        consecutive_failures = 0
                        frame = cv2.rotate(frame, cv2.ROTATE_180)
                        payload = encode_frame_jpeg(frame, quality=config.quality)
                        if payload:
                            await websocket.send(payload)

                        elapsed = asyncio.get_running_loop().time() - loop_start
                        sleep_time = frame_interval - elapsed
                        if sleep_time > 0:
                            await asyncio.sleep(sleep_time)
            except (
                OSError,
                TimeoutError,
                asyncio.TimeoutError,
                websockets.WebSocketException,
                RuntimeError,
            ) as exc:
                logger.warning(
                    "Erro no stream/câmera (%s). Tentando novamente em %.1fs...",
                    exc,
                    config.reconnect_delay,
                )
                if cap is not None:
                    cap.release()
                    cap = None
                await asyncio.sleep(config.reconnect_delay)
    finally:
        if cap is not None:
            cap.release()
            logger.info("Câmera liberada.")


def main(argv: list[str] | None = None) -> None:
    """Ponto de entrada CLI do cliente Raspberry Pi."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    config = parse_args(argv)
    try:
        asyncio.run(stream_frames(config))
    except KeyboardInterrupt:
        logger.info("Streaming encerrado pelo usuário.")
    except RuntimeError as exc:
        logger.error("Erro fatal: %s", exc)
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
