# MindVault — Flask Memory Manager

A local web app for creating, viewing, searching, editing and deleting personal memories, with **image, PDF and voice-note attachments**. Flask + SQLite; the database is created automatically.

## Setup

```bash
python -m venv venv
# Windows:      venv\Scripts\activate
# macOS/Linux:  source venv/bin/activate
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000

## Attachments
- **Images** (png, jpg, gif, webp, heic), **PDFs** and **audio** (webm, ogg, mp3, wav, m4a, aac, opus).
- Pick files on the New/Edit form, or add more later from a memory's page.
- **Voice notes:** press "Record voice note", allow the microphone, press stop, then save. Recording works on `localhost`/`127.0.0.1` or over HTTPS.
- Files are stored in `uploads/`; the database stores their names. Back up both `memories.db` and `uploads/`.
- Limit: 100 MB per save.

## Use it as an app (not just a browser tab)

### Option A — Desktop app (own window, no browser)
```bash
pip install -r requirements-desktop.txt
python run_desktop.py          # opens MindVault in its own window
```
To make a double-clickable app (`.exe` on Windows, `.app` on macOS, binary on Linux):
```bash
python build_desktop.py        # result is in dist/  (build on the OS you'll run it on)
```
The packaged app keeps your data in `~/MindVault` (database + uploads). To move your existing data in, copy `memories.db` and `uploads/` there.
Voice recording depends on the system webview (works on Windows; on macOS it may be blocked). Uploading audio files always works.

### Option B — Installable web app (PWA)
Run `python app.py`, open http://127.0.0.1:5000 in Chrome or Edge and click **⬇ Install app** (or the install icon in the address bar). It then opens in its own window with its own icon, Start-menu/Dock entry and offline screen.
- **On a phone:** the browser only allows installing from `https://`. Host the app (e.g. on a small server behind HTTPS), open it on the phone, then *Add to Home screen* (Android Chrome: menu → Install app; iPhone Safari: Share → Add to Home Screen). Add login first if it's public.
- The app still needs the Flask server running; the PWA only caches the shell, your data stays on the server.

## Project files
- `app.py` — routes, database and upload logic
- `templates/` — HTML pages
- `static/style.css`, `static/recorder.js` — styling and voice recorder
- `static/manifest.webmanifest`, `static/sw.js`, `static/icons/` — installable-app files
- `run_desktop.py`, `build_desktop.py`, `requirements-desktop.txt` — desktop app launcher and packager
- `memories.db` — created automatically (your existing memories are kept)
- `uploads/` — attachment files

## Notes
Local use only. Before deploying publicly, change `SECRET_KEY`, add authentication and use a production server.
