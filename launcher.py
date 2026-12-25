
import os
import sys
import shutil
import socket
import threading
import time
import webbrowser
from pathlib import Path
from tkinter import Tk, messagebox

if not getattr(sys, "frozen", False):
    raise SystemExit("Run the packaged application.")

data_dir = Path(os.environ["LOCALAPPDATA"]) / "GSTInvoiceBox"
data_dir.mkdir(parents=True, exist_ok=True)
os.environ["GST_INVOICE_DATA_DIR"] = str(data_dir)

installed_db = data_dir / "gst_invoice_box.db"
bundled_db = Path(sys._MEIPASS) / "gst_invoice_box.db"

if not installed_db.exists() and bundled_db.exists():
    shutil.copy2(bundled_db, installed_db)

APP_HOST = "127.0.0.1"
APP_PORT = 8001
APP_URL = f"http://{APP_HOST}:{APP_PORT}"

sock = socket.socket()
try:
    if sock.connect_ex((APP_HOST, APP_PORT)) == 0:
        root = Tk()
        root.withdraw()
        messagebox.showerror("GST Invoice Box", "Port 8001 is already in use.")
        root.destroy()
        raise SystemExit(1)
finally:
    sock.close()

from app.main import app
import uvicorn

def open_browser_when_ready():
    for _ in range(60):
        try:
            with socket.create_connection((APP_HOST, APP_PORT), timeout=1):
                webbrowser.open(APP_URL)
                return
        except OSError:
            time.sleep(1)

threading.Thread(target=open_browser_when_ready, daemon=True).start()

uvicorn.run(
    app,
    host=APP_HOST,
    port=APP_PORT,
    log_level="info"
)
