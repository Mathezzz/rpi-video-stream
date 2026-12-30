# `streamlit_viewer/` — Visualizador Alternativo em Streamlit

Este módulo oferece uma interface alternativa em **Streamlit** para acompanhar o stream do Raspberry Pi, consumindo os endpoints do servidor **FastAPI**.

## Como funciona

1. **Polling de status (`GET /health`):**
   - Busca `fps`, `last_frame_timestamp`, `frame_count` e `logs` do servidor FastAPI.
   - Exibe as métricas no topo e o terminal de logs na coluna da direita.

2. **Polling de imagem (`GET /frame.jpg`):**
   - Busca o último frame JPEG disponível no `StreamBuffer` do FastAPI e renderiza via `st.image(...)`.
   - O intervalo de atualização (em milissegundos) pode ser ajustado em tempo real pelo slider na barra lateral.

> **Nota:** Para menor latência, prefira o visualizador HTML nativo do FastAPI (`http://localhost:8000`). O Streamlit é ideal quando você quiser adicionar controles interativos, filtros ou gráficos ao redor do vídeo.

## Como executar

Com o servidor FastAPI já rodando na porta `8000`:

```powershell
pip install streamlit httpx
streamlit run streamlit_viewer/app.py
```
