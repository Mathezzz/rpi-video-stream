# Spec: `rpi-video-stream` — Streaming de Vídeo Raspberry Pi -> FastAPI

## 1. Objetivo
Criar um sistema simples, confiável e testável para capturar frames da câmera no Raspberry Pi e enviá-los em tempo real para um backend **FastAPI** rodando no notebook, que recebe o stream e disponibiliza uma página web simples para visualização ao vivo.

## 2. Escopo
- **Backend (`server/` — Notebook):**
  - Aplicação **FastAPI** com:
    - `GET /health`: healthcheck retornando status e estatísticas básicas (se há frame ativo, timestamp do último frame, contador de frames).
    - `WS /ws/ingest`: endpoint WebSocket que recebe frames JPEG binários enviados pelo Raspberry Pi e atualiza o buffer em memória (último frame + evento de notificação).
    - `GET /stream.mjpg`: endpoint HTTP (`multipart/x-mixed-replace; boundary=frame`) que transmite o stream MJPEG em tempo real para qualquer navegador ou cliente.
    - `GET /`: página HTML simples exibindo o stream (`/stream.mjpg`) e status básico.
- **Cliente Raspberry Pi (`rpi_client/` — para envio posterior ao Pi):**
  - Script Python simples (`capture_stream.py`) usando `opencv-python` (`cv2.VideoCapture(0)`) e `websockets` para capturar frames, codificar em JPEG e enviar continuamente para `ws://<NOTEBOOK_IP>:8000/ws/ingest`, com reconexão automática em caso de queda.
  - Configuração via variáveis de ambiente ou argumentos CLI (`--server-url`, `--width`, `--height`, `--fps`, `--quality`).
- **Qualidade & Testes (`tests/`):**
  - Testes automatizados com `pytest` cobrindo `/health`, `/`, ingestão via `WS /ws/ingest` (envio de bytes JPEG válidos e inválidos) e leitura de frame via `/stream.mjpg` (ou buffer de estado).
  - `.pre-commit-config.yaml` com `ruff` e `pytest`.

## 3. Não-Escopo
- Autenticação complexa, TLS/HTTPS ou banco de dados.
- Gravação em disco de vídeos longos ou inferência de ML neste primeiro momento (o foco é o pipeline de streaming limpo).
- Deploy em nuvem (execução em rede local `192.168.0.x`).

## 4. Critérios de Aceite
1. `uvicorn server.app:app --host 0.0.0.0 --port 8000` sobe sem erros.
2. `GET /health` retorna HTTP `200` com JSON contendo `status: "ok"` e metadados do stream.
3. `WS /ws/ingest` aceita conexão, recebe bytes JPEG, atualiza o buffer compartilhado e ignora/trata payloads vazios sem derrubar o servidor.
4. `GET /stream.mjpg` entrega frames no formato `multipart/x-mixed-replace` quando há frames disponíveis.
5. `rpi_client/capture_stream.py` possui lógica desacoplada de captura/envio, reconexão automática e `--help` funcional.
6. Todos os testes em `pytest` passam após a última edição e `ruff check .` passa sem erros.

## 5. Edge Cases e Erros
- **Payload vazio ou desconexão abrupta no WebSocket:** servidor remove/encerra a conexão limpa e mantém o último estado válido sem crash.
- **Nenhum frame recebido ainda ao acessar `/stream.mjpg`:** aguarda brevemente ou retorna stream sem travar o event loop.
- **Queda de rede no Raspberry Pi:** `capture_stream.py` aguarda um intervalo (ex.: 2s) e tenta reconectar ao WebSocket.
- **Falha ao abrir câmera no Raspberry Pi:** erro claro no log e encerramento/retry controlado.
