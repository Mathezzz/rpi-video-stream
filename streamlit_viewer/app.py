"""Visualizador alternativo em Streamlit consumindo o servidor FastAPI."""

from __future__ import annotations

import os
import time
from datetime import datetime

import httpx
import streamlit as st

SERVER_URL = os.getenv("RPI_STREAM_SERVER_URL", "http://localhost:8000").rstrip("/")

st.set_page_config(page_title="RPi Video Stream (Streamlit)", layout="wide")
st.title("Raspberry Pi — Visualizador Streamlit")

refresh_ms = st.sidebar.slider("Intervalo de atualização (ms)", 50, 1000, 100, step=50)
run_stream = st.sidebar.checkbox("Ativar atualização ao vivo", value=True)

col_video, col_logs = st.columns([2, 1])

with col_video:
    metrics_placeholder = st.empty()
    image_placeholder = st.empty()

with col_logs:
    st.subheader("Terminal do Servidor")
    logs_placeholder = st.empty()

with httpx.Client(timeout=2.0) as client:
    while run_stream:
        try:
            health = client.get(f"{SERVER_URL}/health").json()
            fps = health.get("fps", 0.0)
            ts = health.get("last_frame_timestamp")
            ts_str = (
                datetime.fromtimestamp(ts).strftime("%H:%M:%S")
                if ts
                else "--"
            )
            metrics_placeholder.markdown(
                f"**FPS:** `{fps}` | **Último frame:** `{ts_str}` | **Total:** `{health.get('frame_count', 0)}`"
            )

            logs = health.get("logs", [])
            logs_placeholder.code("\n".join(logs) if logs else "Aguardando mensagens...")

            frame_resp = client.get(f"{SERVER_URL}/frame.jpg")
            if frame_resp.status_code == 200:
                image_placeholder.image(
                    frame_resp.content,
                    caption="Stream ao vivo (FastAPI -> Streamlit)",
                    use_container_width=True,
                )
            else:
                image_placeholder.info("Aguardando primeiro frame do Raspberry Pi...")
        except Exception as exc:
            metrics_placeholder.error(f"Erro ao conectar em {SERVER_URL}: {exc}")

        time.sleep(refresh_ms / 1000.0)
