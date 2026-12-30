# `server/` — Recebimento, Buffer e Exibição (FastAPI)

Este módulo roda no **notebook** e atua como o hub central: recebe os frames do Raspberry Pi, mantém o último frame em memória, calcula estatísticas em tempo real e serve o vídeo para o navegador ou para o Streamlit.

## Como funciona passo a passo (`app.py` + `stream_buffer.py`)

1. **Recebimento via WebSocket (`WS /ws/ingest`):**
   - O endpoint aceita a conexão do Raspberry Pi (`await websocket.accept()`) e registra o evento no log do servidor.
   - Em loop, `data = await websocket.receive_bytes()` recebe cada payload binário (os bytes JPEG enviados pelo Pi).

2. **Armazenamento e Métricas (`StreamBuffer.update_frame`):**
   - Armazena o último frame JPEG em memória (`self._frame = frame_bytes`).
   - Incrementa `self._frame_count` e registra `self._last_timestamp = time.time()`.
   - Mantém uma janela deslizante (`deque`) com os timestamps dos últimos 2 segundos para calcular o **FPS real de recebimento** (`_compute_fps`).
   - Registra mensagens periódicas no buffer de logs (`self._logs`, máx. 60 entradas) e notifica todos os consumidores aguardando via `asyncio.Condition.notify_all()`.

3. **Transmissão MJPEG (`GET /stream.mjpg`):**
   - O gerador assíncrono `_mjpeg_generator()` aguarda novos frames com `stream_buffer.wait_for_frame(last_seen_count, timeout=1.0)`.
   - Para cada frame novo, monta um bloco `multipart/x-mixed-replace; boundary=frame` com cabeçalho `Content-Type: image/jpeg`, `Content-Length` e os bytes JPEG crus.
   - O navegador exibe esse stream diretamente na tag `<img src="/stream.mjpg" />`, atualizando a imagem continuamente sem JavaScript pesado.

4. **Endpoints auxiliares:**
   - `GET /frame.jpg`: retorna apenas o último frame JPEG (`image/jpeg`) ou `204 No Content` se nenhum frame chegou ainda (usado pelo `streamlit_viewer`).
   - `GET /health`: retorna JSON com `status`, `has_frame`, `frame_count`, `last_frame_timestamp`, `fps` e `logs`.
   - `GET /`: página HTML com o vídeo ao vivo, badges de **FPS** e **Último frame**, e um **Terminal do Servidor** atualizado a cada 1 segundo via `fetch('/health')`.

## Como executar

```powershell
uvicorn server.app:app --host 0.0.0.0 --port 8000
```
