"""Session 4 wrapper for the one-server Streamlit app."""

from pathlib import Path

exec(Path(__file__).resolve().parents[1].joinpath("session4_app.py").read_text(encoding="utf-8"))
