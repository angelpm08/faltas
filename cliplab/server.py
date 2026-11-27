"""ClipLab: servidor personal. Ejecutar desde esta carpeta."""
import hmac
import os
import secrets
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path
from urllib.parse import urlsplit
from flask import Flask, request, jsonify, Response, send_from_directory

ROOT = Path(__file__).resolve().parent
app = Flask(__name__, static_folder=None)
app.config["MAX_CONTENT_LENGTH"] = 8192
TOKEN = os.environ.get("CLIPLAB_TOKEN") or secrets.token_urlsafe(18)
LIMIT = 100 * 1024 * 1024
LOCK = threading.BoundedSemaphore(1)

def valid_url(value):
    if not isinstance(value, str) or len(value) > 2048:
        return False
    try:
        u = urlsplit(value)
        h = (u.hostname or "").lower()
        return (u.scheme == "https" and not u.username and not u.password
                and u.port is None
                and any(h == d or h.endswith("." + d)
                        for d in ("tiktok.com", "instagram.com")))
    except ValueError:
        return False

@app.after_request
def protect(response):
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Frame-Options"] = "DENY"
    return response

@app.get("/")
def home():
    return send_from_directory(ROOT, "index.html")

@app.get("/api/health")
def health():
    return jsonify(service="cliplab")

@app.post("/api/download")
def download():
    auth = request.headers.get("Authorization", "")
    if not hmac.compare_digest(auth.encode(), ("Bearer " + TOKEN).encode()):
        return jsonify(error="Clave incorrecta."), 401
    body = request.get_json(silent=True)
    if not isinstance(body, dict) or body.get("authorized") is not True or not valid_url(body.get("url")):
        return jsonify(error="Enlace no válido o permiso sin confirmar."), 400
    if not LOCK.acquire(blocking=False):
        return jsonify(error="Ya hay una descarga en curso. Inténtalo después."), 429
    tmp = None
    handed_off = False
    try:
        tmp = tempfile.TemporaryDirectory(prefix="cliplab-")
        folder = Path(tmp.name)
        fmt = "b[ext=mp4][vcodec!=none][acodec!=none]"
        if shutil.which("ffmpeg"):
            fmt = "bv[ext=mp4]+ba[ext=m4a]/" + fmt
        cmd = [sys.executable, "-m", "yt_dlp", "--ignore-config", "--no-playlist",
               "--no-cache-dir", "--no-progress", "--no-warnings", "--socket-timeout", "20",
               "--retries", "1", "--fragment-retries", "1",
               "--max-filesize", "100M", "--format", fmt, "--merge-output-format", "mp4",
               "--output", str(folder / "clip.%(ext)s"), "--", body["url"]]
        run = subprocess.run(cmd, cwd=folder, capture_output=True, timeout=150)
        path = folder / "clip.mp4"
        if run.returncode or not path.is_file():
            return jsonify(error="No se pudo obtener un MP4. Puede que la publicación requiera iniciar sesión, no esté disponible, supere el límite o que TikTok/Instagram hayan cambiado su sistema. Actualiza yt-dlp e inténtalo de nuevo."), 422
        size = path.stat().st_size
        if not 0 < size <= LIMIT:
            return jsonify(error="El vídeo supera 100 MB o está vacío."), 413
        cleaned = False
        def cleanup():
            nonlocal cleaned
            if not cleaned:
                cleaned = True
                try:
                    tmp.cleanup()
                finally:
                    LOCK.release()
        def stream():
            try:
                with path.open("rb") as f:
                    while chunk := f.read(256 * 1024):
                        yield chunk
            finally:
                cleanup()
        response = Response(stream(), mimetype="video/mp4",
                            headers={"Content-Length": str(size),
                                     "Content-Disposition": 'attachment; filename="clip.mp4"'})
        response.call_on_close(cleanup)
        handed_off = True
        return response
    except subprocess.TimeoutExpired:
        return jsonify(error="El sitio tardó demasiado en responder."), 504
    except OSError:
        return jsonify(error="No se pudo procesar el vídeo en el servidor."), 500
    finally:
        if not handed_off:
            try:
                if tmp:
                    tmp.cleanup()
            finally:
                LOCK.release()

if __name__ == "__main__":
    from waitress import serve
    print("ClipLab: http://127.0.0.1:8765/", flush=True)
    print("Clave privada: " + TOKEN, flush=True)
    print("No compartas esta clave. Ctrl+C para cerrar.", flush=True)
    serve(app, host="127.0.0.1", port=8765, threads=4,
          channel_timeout=200, max_request_body_size=8192)
