"""Servidor HTTP local: entrega o widget e repassa os comandos ao ar.

Só escuta em 127.0.0.1 e só aceita pedidos vindos do próprio widget.
"""

from __future__ import annotations

import json
import socket
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from . import settings
from .aircon import NotConfigured, Service
from .config import HOST, IMG_DIR, PORT, WEB_DIR

CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".webp": "image/webp",
}
IMAGE_NAMES = ("unit-on", "unit-off", "logo")
IMAGE_EXTENSIONS = (".png", ".webp", ".svg")
MAX_BODY_BYTES = 4096


def find_image(name: str, folders: tuple[Path, ...] = (IMG_DIR, WEB_DIR / "img")) -> Path | None:
    """Imagem do widget pelo nome, sem extensão. As do usuário (pasta de dados) têm prioridade."""
    for folder in folders:
        for extension in IMAGE_EXTENSIONS:
            candidate = folder / f"{name}{extension}"
            if candidate.is_file():
                return candidate
    return None


def static_file(url_path: str) -> Path | None:
    """Arquivo dentro de web/, recusando qualquer caminho que escape da pasta."""
    root = WEB_DIR.resolve()
    target = (root / (url_path.lstrip("/") or "index.html")).resolve()
    inside = root in target.parents
    return target if inside and target.is_file() and target.suffix in CONTENT_TYPES else None


class Handler(BaseHTTPRequestHandler):
    service: Service
    on_show: Callable[[], None] | None = None      # outra instância pediu para mostrar a janela
    on_settings: Callable[[], None] | None = None  # idioma ou cores mudaram

    def log_message(self, *args) -> None:  # sem log no console (o app roda sem janela)
        pass

    def do_GET(self) -> None:
        if not self._trusted():
            return self._json(403, {"error": "forbidden"})
        path = urlsplit(self.path).path
        if path == "/api/state":
            return self._call(self.service.read)
        if path == "/api/settings":
            return self._json(200, self._settings())
        if path == "/api/show":  # usado por uma segunda instância para trazer a janela à frente
            if self.on_show:
                self.on_show()
            return self._json(200, {"tray": self.on_show is not None})
        if path.startswith("/img/"):
            name = path.removeprefix("/img/")
            file = find_image(name) if name in IMAGE_NAMES else None
        else:
            file = static_file(path)
        if file is None:
            return self._json(404, {"error": "not found"})
        self._send(200, file.read_bytes(), CONTENT_TYPES[file.suffix])

    def do_POST(self) -> None:
        is_json = (self.headers.get("Content-Type") or "").startswith("application/json")
        if not self._trusted() or not is_json:
            return self._json(403, {"error": "forbidden"})
        path = urlsplit(self.path).path
        if path not in ("/api/set", "/api/settings"):
            return self._json(404, {"error": "not found"})
        try:
            length = int(self.headers.get("Content-Length") or 0)
            changes = json.loads(self.rfile.read(min(length, MAX_BODY_BYTES)) or b"{}")
            if not isinstance(changes, dict):
                raise ValueError
        except ValueError:
            return self._json(400, {"error": "JSON inválido"})
        if path == "/api/set":
            return self._call(self.service.apply, changes)
        self._call(self._update_settings, changes)

    def _settings(self) -> dict:
        return settings.current()

    def _update_settings(self, changes: dict) -> dict:
        settings.update(changes)
        if self.on_settings:
            self.on_settings()
        return self._settings()

    def _trusted(self) -> bool:
        """Barra outras páginas abertas no navegador (que poderiam mandar comandos para
        localhost) e ataques de DNS rebinding."""
        port = self.server.server_address[1]
        if self.headers.get("Host") not in (f"localhost:{port}", f"127.0.0.1:{port}"):
            return False
        origin = self.headers.get("Origin")
        if origin and origin not in (f"http://localhost:{port}", f"http://127.0.0.1:{port}"):
            return False
        return self.headers.get("Sec-Fetch-Site", "same-origin") in ("same-origin", "none")

    def _call(self, action: Callable, *args) -> None:
        try:
            self._json(200, action(*args))
        except NotConfigured as exc:
            self._json(503, {"error": str(exc)})
        except (ValueError, TypeError) as exc:
            self._json(400, {"error": str(exc) or "pedido inválido"})
        except Exception as exc:  # ar desligado da tomada, fora do Wi-Fi, etc.
            self._json(502, {"error": str(exc) or type(exc).__name__})

    def _json(self, status: int, data: dict) -> None:
        self._send(status, json.dumps(data).encode(), "application/json")

    def _send(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)


class ExclusiveServer(ThreadingHTTPServer):
    """Servidor que não divide a porta com ninguém.

    O padrão do Python liga SO_REUSEADDR, e no Windows isso deixa outro programa escutar na mesma porta
    (por exemplo `python -m http.server 8765`) e "roubar" pedidos do painel. Com SO_EXCLUSIVEADDRUSE,
    ou a porta é só nossa ou o servidor nem abre, com um erro claro."""

    allow_reuse_address = False
    daemon_threads = True

    def server_bind(self) -> None:
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):  # só existe no Windows
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


def make_server(
    service: Service,
    on_show: Callable[[], None] | None = None,
    on_settings: Callable[[], None] | None = None,
    port: int = PORT,
) -> ThreadingHTTPServer:
    """Cria o servidor (falha com OSError se a porta já estiver em uso) e liga o timer do serviço."""
    hooks = {name: staticmethod(hook) if hook else None for name, hook in (("on_show", on_show), ("on_settings", on_settings))}
    handler = type("BoundHandler", (Handler,), {"service": service, **hooks})
    httpd = ExclusiveServer((HOST, port), handler)
    service.start_timer()  # só depois de garantir a porta, para nunca haver dois timers
    return httpd
