"""Run MindVault as a native desktop app (its own window, no browser, no address bar).

    pip install -r requirements-desktop.txt
    python run_desktop.py
"""
import socket
import threading
import time
import urllib.request

import webview  # pywebview

from app import app


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def main():
    port = free_port()
    threading.Thread(
        target=lambda: app.run(host="127.0.0.1", port=port, debug=False, use_reloader=False),
        daemon=True,
    ).start()

    url = f"http://127.0.0.1:{port}/"
    for _ in range(100):  # wait until the server answers
        try:
            urllib.request.urlopen(url, timeout=0.5)
            break
        except Exception:
            time.sleep(0.1)

    try:
        webview.settings["ALLOW_DOWNLOADS"] = True  # lets "Download" buttons work
    except Exception:
        pass
    webview.create_window("MindVault", url, width=1000, height=760, min_size=(380, 520))
    webview.start()


if __name__ == "__main__":
    main()
