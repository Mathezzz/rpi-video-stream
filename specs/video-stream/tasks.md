# Tasks: `rpi-video-stream`

- [ ] **T1 — Estrutura do repositório e configuração de qualidade:** Criar `pyproject.toml` (dependências, `ruff`, `pytest`), `.pre-commit-config.yaml`, `.gitignore` e `README.md` com instruções de uso no notebook e no Raspberry Pi.
- [ ] **T2 — Backend FastAPI (`server/`):** Implementar `server/stream_buffer.py` (buffer thread-safe/async para o último frame JPEG) e `server/app.py` com `GET /health`, `WS /ws/ingest`, `GET /stream.mjpg` e `GET /`.
- [ ] **T3 — Cliente Raspberry Pi (`rpi_client/`):** Implementar `rpi_client/capture_stream.py` com captura OpenCV, codificação JPEG, envio via WebSocket e reconexão automática.
- [ ] **T4 — Testes automatizados (`tests/`):** Criar testes `pytest` para o buffer, rotas HTTP (`/health`, `/`, `/stream.mjpg`) e WebSocket (`WS /ws/ingest`), incluindo edge cases.
- [ ] **T5 — Validação final:** Rodar `ruff check .` e `pytest` e validar aderência à spec.
