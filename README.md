# `rpi-video-stream` — Streaming de Vídeo Raspberry Pi → FastAPI

Sistema modular para capturar vídeo em tempo real na câmera do **Raspberry Pi**, enviar os frames via **WebSocket** para um backend **FastAPI** no notebook e visualizar ao vivo tanto pelo navegador (**HTML + MJPEG**) quanto por um painel alternativo em **Streamlit**.

## Arquitetura

```text
[Raspberry Pi: rpi_client/capture_stream.py]
       │  (WebSocket binário: JPEG bytes)
       ▼
[Notebook: server/app.py (FastAPI)]
       ├──► GET /stream.mjpg + GET /       (Visualizador HTML nativo + Terminal + FPS)
       ├──► GET /frame.jpg + GET /health   (Consumido pelo Streamlit)
       ▼
[Notebook: streamlit_viewer/app.py]        (Visualizador alternativo em Streamlit)
```

## Estrutura do Projeto

- [`rpi_client/`](rpi_client/README.md) — Cliente de captura OpenCV + envio WebSocket para rodar no Raspberry Pi.
- [`server/`](server/README.md) — Backend FastAPI (`WS /ws/ingest`, `GET /stream.mjpg`, `GET /frame.jpg`, `GET /health`, `GET /`).
- [`streamlit_viewer/`](streamlit_viewer/README.md) — Interface alternativa em Streamlit consumindo o FastAPI.
- `tests/` — Testes automatizados com `pytest`.
- `specs/` — Especificação e plano de tarefas (`spec-driven-dev`).

## Instalação Rápida (Notebook)

```powershell
pip install -e ".[dev]"
```

## Execução

1. **Subir o servidor FastAPI no notebook:**
   ```powershell
   uvicorn server.app:app --host 0.0.0.0 --port 8000
   ```
   Acesse `http://localhost:8000` para o visualizador HTML nativo.

2. **Executar o cliente no Raspberry Pi:**
   ```bash
   python3 capture_stream.py --server-url ws://192.168.0.4:8000/ws/ingest
   ```

3. **(Opcional) Subir o visualizador Streamlit no notebook:**
   ```powershell
   streamlit run streamlit_viewer/app.py
   ```

## Testes

```powershell
python -m pytest
```
