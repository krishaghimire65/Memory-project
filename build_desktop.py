"""Build a double-clickable app (Windows .exe / macOS .app / Linux binary).

    pip install -r requirements-desktop.txt
    python build_desktop.py

The result is in dist/. Build on the OS you want to run it on.
"""
import os
import PyInstaller.__main__

sep = os.pathsep  # ';' on Windows, ':' elsewhere
PyInstaller.__main__.run([
    "run_desktop.py",
    "--name", "MindVault",
    "--windowed",
    "--noconfirm",
    "--icon", "static/icons/app.ico",
    "--add-data", f"templates{sep}templates",
    "--add-data", f"static{sep}static",
])
print("\nDone. Open the dist/ folder. Your data is saved in ~/MindVault")
