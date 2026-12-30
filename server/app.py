"""Aplicação FastAPI para ingestão WebSocket e streaming MJPEG."""

from __future__ import annotations

from collections.abc import AsyncGenerator

from fastapi import FastAPI, Response, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse, StreamingResponse

from server.stream_buffer import StreamBuffer

app = FastAPI(title="RPi Video Stream", version="0.1.0")
stream_buffer = StreamBuffer()

_INDEX_HTML = """<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>RPi Video Stream</title>
  <style>
    body {
      font-family: system-ui, -apple-system, sans-serif;
      background: #111827;
      color: #f9fafb;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      min-height: 100vh;
      margin: 0;
      padding: 1rem;
    }
    h1 { margin-bottom: 0.5rem; font-size: 1.5rem; }
    .layout {
      display: grid;
      grid-template-columns: minmax(0, 2fr) minmax(300px, 1fr);
      gap: 1rem;
      width: 100%;
      max-width: 1200px;
      align-items: start;
    }
    @media (max-width: 860px) {
      .layout { grid-template-columns: 1fr; }
    }
    .meta { color: #9ca3af; margin-bottom: 1rem; font-size: 0.9rem; display: flex; flex-wrap: wrap; gap: 0.75rem; align-items: center; }
    .fps-badge {
      background: #065f46;
      color: #a7f3d0;
      padding: 0.2rem 0.6rem;
      border-radius: 9999px;
      font-weight: 600;
      font-variant-numeric: tabular-nums;
    }
    .ts-badge {
      background: #1f2937;
      color: #e5e7eb;
      padding: 0.2rem 0.6rem;
      border-radius: 9999px;
      font-variant-numeric: tabular-nums;
    }
    img {
      width: 100%;
      border: 2px solid #374151;
      border-radius: 8px;
      background: #000;
      display: block;
    }
    .terminal-box {
      background: #030712;
      border: 1px solid #374151;
      border-radius: 8px;
      padding: 0.75rem;
      height: 480px;
      display: flex;
      flex-direction: column;
    }
    .terminal-title {
      font-size: 0.85rem;
      color: #9ca3af;
      margin-bottom: 0.5rem;
      font-weight: 600;
      border-bottom: 1px solid #1f2937;
      padding-bottom: 0.4rem;
    }
    #terminal {
      margin: 0;
      flex: 1;
      overflow-y: auto;
      font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      font-size: 0.8rem;
      line-height: 1.4;
      color: #34d399;
      white-space: pre-wrap;
    }
  </style>
</head>
<body>
  <h1>Raspberry Pi — Stream ao Vivo</h1>
  <div class="meta">
    <span id="fps-badge" class="fps-badge">FPS: --</span>
    <span id="ts-badge" class="ts-badge">Último frame: --</span>
    <span>Endpoint MJPEG: <code>/stream.mjpg</code></span>
    <span>Health: <a href="/health" style="color:#60a5fa">/health</a></span>
  </div>
  <div class="layout">
    <div>
      <img id="stream-img" src="/stream.mjpg" alt="Stream de vídeo ao vivo" />
    </div>
    <div class="terminal-box">
      <div class="terminal-title">Terminal do Servidor (Mensagens Recebidas)</div>
      <pre id="terminal">Aguardando mensagens...</pre>
    </div>
  </div>
  <script>
    async function refreshStats() {
      try {
        const res = await fetch('/health');
        const data = await res.json();
        document.getElementById('fps-badge').textContent = `FPS: ${data.fps ?? 0}`;
        if (data.last_frame_timestamp) {
          const dt = new Date(data.last_frame_timestamp * 1000);
          document.getElementById('ts-badge').textContent = `Último frame: ${dt.toLocaleTimeString()}`;
        }
        if (Array.isArray(data.logs) && data.logs.length > 0) {
          const term = document.getElementById('terminal');
          term.textContent = data.logs.join('\n');
          term.scrollTop = term.scrollHeight;
        }
      } catch (_) {}
    }
    refreshStats();
    setInterval(refreshStats, 1000);
  </script>
</body>
</html>
"""


@app.get("/health")
async def health() -> dict[str, object]:
    """Retorna status do serviço e metadados do último frame."""
    stats = stream_buffer.stats()
    return {
        "status": "ok",
        "has_frame": stats.has_frame,
        "frame_count": stats.frame_count,
        "last_frame_timestamp": stats.last_frame_timestamp,
        "fps": stats.fps,
        "logs": stream_buffer.recent_logs(),
    }


@app.get("/", response_class=HTMLResponse)
async def index() -> HTMLResponse:
    """Página HTML simples exibindo o stream ao vivo."""
    return HTMLResponse(content=_INDEX_HTML)


@app.websocket("/ws/ingest")
async def ws_ingest(websocket: WebSocket) -> None:
    """Recebe frames JPEG binários via WebSocket e atualiza o buffer."""
    await websocket.accept()
    stream_buffer.add_log("Raspberry Pi conectado via WebSocket (/ws/ingest)")
    try:
        while True:
            data = await websocket.receive_bytes()
            if data:
                await stream_buffer.update_frame(data)
    except WebSocketDisconnect:
        stream_buffer.add_log("Raspberry Pi desconectado (/ws/ingest)")
        return


async def _mjpeg_generator() -> AsyncGenerator[bytes, None]:
    """Gera chunks multipart/x-mixed-replace a partir do StreamBuffer."""
    last_count = 0
    while True:
        frame, new_count = await stream_buffer.wait_for_frame(
            last_seen_count=last_count, timeout=1.0
        )
        if frame is None:
            continue
        last_count = new_count
        header = (
            b"--frame\r\n"
            b"Content-Type: image/jpeg\r\n"
            + f"Content-Length: {len(frame)}\r\n\r\n".encode("ascii")
        )
        yield header + frame + b"\r\n"


@app.get("/frame.jpg")
async def frame_jpg() -> Response:
    """Retorna o último frame JPEG disponível (útil para clientes como Streamlit)."""
    frame = stream_buffer.get_latest_frame()
    if frame is None:
        return Response(status_code=204)
    return Response(content=frame, media_type="image/jpeg")


@app.get("/stream.mjpg")
async def stream_mjpg() -> StreamingResponse:
    """Transmite o stream MJPEG em tempo real."""
    return StreamingResponse(
        _mjpeg_generator(),
        media_type="multipart/x-mixed-replace; boundary=frame",
    )
