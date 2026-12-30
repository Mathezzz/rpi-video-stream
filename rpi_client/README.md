# `rpi_client/` — Captura e Envio de Vídeo no Raspberry Pi

Este módulo roda diretamente no **Raspberry Pi** e é responsável por capturar os frames da câmera, processá-los e enviá-los continuamente para o servidor FastAPI via WebSocket.

## Como funciona passo a passo (`capture_stream.py`)

1. **Abertura da câmera (`open_camera`):**
   - Chama `cv2.VideoCapture(config.camera_index)` (por padrão índice `0`, `/dev/video0`).
   - Configura largura (`CAP_PROP_FRAME_WIDTH = 640`), altura (`CAP_PROP_FRAME_HEIGHT = 480`) e taxa de quadros alvo (`CAP_PROP_FPS = 15`).

2. **Captura do frame (`cap.read()`):**
   - A cada iteração do loop, `ok, frame = cap.read()` captura um quadro da câmera como um objeto `numpy.ndarray` no formato **BGR** (padrão do OpenCV).
   - Se `ok` for `False` por 5 vezes seguidas, o cliente fecha a câmera (`cap.release()`), aguarda `reconnect_delay` (2s) e a reabre automaticamente.

3. **Rotação de 180° (`cv2.rotate`):**
   - Como a câmera física está montada invertida, o frame passa por `cv2.rotate(frame, cv2.ROTATE_180)` antes da codificação.

4. **Conversão para JPEG em memória (`encode_frame_jpeg`):**
   - Usa `cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, quality])` para comprimir a matriz BGR diretamente em memória para o formato **JPEG** (sem salvar arquivo em disco).
   - Converte o buffer resultante para `bytes` (`encoded.tobytes()`).

5. **Envio via WebSocket (`websockets.connect`):**
   - Conecta em `ws://<IP_NOTEBOOK>:8000/ws/ingest`.
   - Envia os bytes JPEG diretamente com `await websocket.send(payload)` (mensagem WebSocket binária).
   - **Nota:** Apenas os bytes da imagem JPEG são enviados no payload; metadados como *timestamp*, *contador de frames* e *FPS* são calculados no servidor no momento em que cada frame chega.

6. **Controle de FPS e Reconexão:**
   - Calcula o tempo gasto no ciclo e faz `await asyncio.sleep(...)` para respeitar o `--fps` configurado.
   - Em caso de queda de rede, timeout de handshake (`TimeoutError` / `asyncio.TimeoutError`) ou queda do servidor (`WebSocketException`), fecha a câmera, aguarda `reconnect_delay` e reconecta automaticamente.

## Como executar no Raspberry Pi

```bash
pip3 install opencv-python websockets
python3 capture_stream.py --server-url ws://192.168.0.4:8000/ws/ingest
```
