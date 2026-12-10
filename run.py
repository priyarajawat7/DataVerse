"""One-command launcher for DataVerse.

Open the VS Code terminal in this folder and type:  python run.py

It creates the virtual environment and installs the libraries the first time,
then starts the whole app (all pages) and opens it in your browser.
Press Ctrl+C in the terminal to stop it.
"""
import os
import socket
import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VENV = ROOT / "venv"
VENV_PY = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
LIBS = "import streamlit, pandas, numpy, plotly, sklearn, openpyxl, reportlab, pptx, speech_recognition, pyttsx3"


def step(msg):
    print(f"\n>>> {msg}", flush=True)


def ensure_venv():
    if not VENV_PY.exists():
        step("Creating virtual environment (first time only)...")
        subprocess.check_call([sys.executable, "-m", "venv", str(VENV)])


def ensure_libraries():
    ok = subprocess.run([str(VENV_PY), "-c", LIBS], capture_output=True).returncode == 0
    if not ok:
        step("Installing libraries (first time only, this can take a few minutes)...")
        subprocess.check_call([str(VENV_PY), "-m", "pip", "install", "-r", str(ROOT / "requirements.txt")])


def free_port(start=8501):
    for port in range(start, start + 50):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if s.connect_ex(("127.0.0.1", port)) != 0:
                return port
    raise RuntimeError("No free port found between 8501 and 8550.")


def open_browser_when_ready(url, port):
    for _ in range(60):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if s.connect_ex(("127.0.0.1", port)) == 0:
                webbrowser.open(url)
                return
        time.sleep(1)


def main():
    os.chdir(ROOT)
    ensure_venv()
    ensure_libraries()
    port = free_port()
    url = f"http://localhost:{port}"
    print("\n" + "=" * 52)
    print(f"  DataVerse is starting at:  {url}")
    print("  All pages are in the left sidebar.")
    print("  Press Ctrl+C here to stop the app.")
    print("=" * 52, flush=True)
    threading.Thread(target=open_browser_when_ready, args=(url, port), daemon=True).start()
    cmd = [str(VENV_PY), "-m", "streamlit", "run", "app.py",
           "--server.port", str(port), "--server.headless", "true",
           "--browser.gatherUsageStats", "false"]
    try:
        subprocess.call(cmd)
    except KeyboardInterrupt:
        pass
    print("\nDataVerse stopped.")


if __name__ == "__main__":
    main()
