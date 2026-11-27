"""Serve the public demonstration and its synthetic, in-memory inspection API."""

import argparse
import json
import time
from functools import partial
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock
from urllib.parse import urlsplit
from uuid import uuid4

ROOT = Path(__file__).resolve().parent
SCENARIOS = json.loads((ROOT / "demo-data.json").read_text(encoding="utf-8"))["scenarios"]
STATIC_FILES = {
    "/": ("index.html", "text/html"),
    "/index.html": ("index.html", "text/html"),
    "/style.css": ("style.css", "text/css"),
    "/demo.js": ("demo.js", "text/javascript"),
    "/demo-data.json": ("demo-data.json", "application/json"),
    "/assets/brazildnit-amostra.jpg": ("assets/brazildnit-amostra.jpg", "image/jpeg"),
    "/assets/siiu-demonstracao.mp4": ("assets/siiu-demonstracao.mp4", "video/mp4"),
    "/EVIDENCIAS.md": ("EVIDENCIAS.md", "text/plain"),
    "/NOTICE": ("NOTICE", "text/plain"),
    "/LICENSE": ("LICENSE", "text/plain"),
}


class Inspections:
    def __init__(self, clock=time.monotonic):
        self.clock = clock
        self.jobs = {}
        self.lock = Lock()

    def submit(self, scenario):
        if not isinstance(scenario, str) or scenario not in SCENARIOS:
            return 400, {"detail": "Cenário desconhecido"}
        if scenario == "falha":
            return 503, {"mode": "simulated", "queued": False, "detail": "Anonimização indisponível"}
        job_id = str(uuid4())
        with self.lock:
            self.jobs[job_id] = (scenario, self.clock())
            if len(self.jobs) > 128:
                del self.jobs[next(iter(self.jobs))]
        return 202, {"mode": "simulated", "job_id": job_id, "status": "queued",
                     "status_url": f"/api/inspections/{job_id}"}

    def status(self, job_id):
        with self.lock:
            job = self.jobs.get(job_id)
        if job is None:
            return 404, {"detail": "Inspeção desconhecida ou expirada"}
        scenario, started = job
        elapsed = self.clock() - started
        payload = {"mode": "simulated", "job_id": job_id, "status": "queued"}
        if elapsed >= 0.35:
            payload["status"] = "started"
        if elapsed >= 0.9:
            fixture = SCENARIOS[scenario]
            payload.update(
                status="finished",
                result_source="recorded_baseline" if "image" in fixture else "synthetic_fixture",
                result={"image_width": fixture.get("image_width", 640),
                        "image_height": fixture.get("image_height", 340),
                        "detections": fixture["detections"]},
                audit=({"dataset": "BrazilDNIT v4", "stored": False}
                       if "image" in fixture else
                       {"plates_masked": fixture["plates"], "payload": "synthetic-fixture",
                        "stored": False}),
            )
        return 200, payload


class DemoHandler(BaseHTTPRequestHandler):
    def __init__(self, *args, inspections, **kwargs):
        self.inspections = inspections
        super().__init__(*args, **kwargs)

    def reply(self, status, content, mime="application/json"):
        data = content if isinstance(content, bytes) else json.dumps(content, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime if mime.startswith(("image/", "video/"))
                         else f"{mime}; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = urlsplit(self.path).path
        if path.startswith("/api/inspections/"):
            self.reply(*self.inspections.status(path.removeprefix("/api/inspections/")))
        elif path in STATIC_FILES:
            filename, mime = STATIC_FILES[path]
            self.reply(200, (ROOT / filename).read_bytes(), mime)
        else:
            self.reply(404, {"detail": "Página desconhecida"})

    def do_POST(self):
        if self.path != "/api/inspections":
            self.reply(404, {"detail": "Rota desconhecida"})
            return
        if self.headers.get_content_type() != "application/json":
            self.reply(415, {"detail": "Envie apenas o identificador do cenário em JSON"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 1024:
                self.reply(413, {"detail": "Envie um JSON de até 1024 bytes"})
                return
            payload = json.loads(self.rfile.read(length))
        except (ValueError, UnicodeError):
            self.reply(400, {"detail": "JSON inválido"})
            return
        if not isinstance(payload, dict) or set(payload) != {"scenario"}:
            self.reply(400, {"detail": "Informe apenas o campo scenario"})
            return
        self.reply(*self.inspections.submit(payload["scenario"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8766)
    args = parser.parse_args()
    handler = partial(DemoHandler, inspections=Inspections())
    with ThreadingHTTPServer(("127.0.0.1", args.port), handler) as server:
        print(f"SIIU Demo: http://127.0.0.1:{args.port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
