"""Buffer assíncrono em memória para o último frame JPEG recebido."""

from __future__ import annotations

import asyncio
import time
from collections import deque
from dataclasses import dataclass


@dataclass(frozen=True)
class StreamStats:
    """Metadados atuais do buffer de stream."""

    has_frame: bool
    frame_count: int
    last_frame_timestamp: float | None
    fps: float


class StreamBuffer:
    """Armazena o último frame JPEG e notifica consumidores via asyncio.Condition."""

    def __init__(self, fps_window_seconds: float = 2.0) -> None:
        self._condition = asyncio.Condition()
        self._frame: bytes | None = None
        self._frame_count: int = 0
        self._last_timestamp: float | None = None
        self._fps_window = fps_window_seconds
        self._timestamps: deque[float] = deque()
        self._logs: deque[str] = deque(maxlen=60)

    def add_log(self, message: str) -> None:
        """Registra uma mensagem com horário no buffer de logs."""
        ts = time.strftime("%H:%M:%S")
        self._logs.append(f"[{ts}] {message}")

    def recent_logs(self) -> list[str]:
        """Retorna as mensagens mais recentes recebidas pelo servidor."""
        return list(self._logs)

    async def update_frame(self, frame_bytes: bytes) -> None:
        """Atualiza o frame atual e notifica todos os leitores aguardando."""
        if not frame_bytes:
            return
        now = time.time()
        async with self._condition:
            self._frame = frame_bytes
            self._frame_count += 1
            self._last_timestamp = now
            self._timestamps.append(now)
            cutoff = now - self._fps_window
            while self._timestamps and self._timestamps[0] < cutoff:
                self._timestamps.popleft()
            if self._frame_count == 1 or self._frame_count % 15 == 0:
                self.add_log(
                    f"Frame #{self._frame_count} recebido ({len(frame_bytes)} bytes)"
                )
            self._condition.notify_all()

    async def wait_for_frame(
        self, last_seen_count: int, timeout: float = 1.0
    ) -> tuple[bytes | None, int]:
        """Aguarda um frame mais novo que `last_seen_count` até `timeout` segundos."""
        async with self._condition:
            if self._frame_count <= last_seen_count:
                try:
                    await asyncio.wait_for(
                        self._condition.wait_for(
                            lambda: self._frame_count > last_seen_count
                        ),
                        timeout=timeout,
                    )
                except asyncio.TimeoutError:
                    return None, self._frame_count
            return self._frame, self._frame_count

    def _compute_fps(self) -> float:
        """Calcula o FPS médio na janela recente de timestamps."""
        if len(self._timestamps) < 2:
            return 0.0
        elapsed = self._timestamps[-1] - self._timestamps[0]
        if elapsed <= 0:
            return 0.0
        return round((len(self._timestamps) - 1) / elapsed, 1)

    def get_latest_frame(self) -> bytes | None:
        """Retorna o último frame JPEG armazenado sem bloquear."""
        return self._frame

    def stats(self) -> StreamStats:
        """Retorna estatísticas atuais do stream sem bloquear."""
        return StreamStats(
            has_frame=self._frame is not None,
            frame_count=self._frame_count,
            last_frame_timestamp=self._last_timestamp,
            fps=self._compute_fps(),
        )
