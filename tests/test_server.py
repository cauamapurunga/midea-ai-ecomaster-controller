"""Testes do servidor local: arquivos servidos e a barreira contra pedidos de outras páginas."""

import http.client
import json
import socket
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

from ar_midea import store
from ar_midea.aircon import NotConfigured
from ar_midea.server import find_image, make_server, static_file


class FakeService:
    def __init__(self) -> None:
        self.applied: list[dict] = []
        self.fail_with: Exception | None = None

    def read(self) -> dict:
        if self.fail_with:
            raise self.fail_with
        return {"power": True}

    def apply(self, changes: dict) -> dict:
        self.applied.append(changes)
        return {"power": changes.get("power", True)}

    def start_timer(self) -> None:
        pass


class FilesTest(unittest.TestCase):
    def test_serves_only_files_inside_web(self) -> None:
        self.assertEqual(static_file("/").name, "index.html")
        self.assertEqual(static_file("/app.js").name, "app.js")
        self.assertIsNone(static_file("/../config.py"))
        self.assertIsNone(static_file("/../../pyproject.toml"))
        self.assertIsNone(static_file("/../LICENSE"))
        self.assertIsNone(static_file("/nao-existe.js"))

    def test_user_image_wins_over_default(self) -> None:
        with tempfile.TemporaryDirectory() as user, tempfile.TemporaryDirectory() as default:
            (Path(default) / "logo.png").write_bytes(b"padrao")
            self.assertEqual(find_image("logo", (Path(user), Path(default))).parent, Path(default))
            (Path(user) / "logo.webp").write_bytes(b"do usuario")
            self.assertEqual(find_image("logo", (Path(user), Path(default))).parent, Path(user))
            self.assertIsNone(find_image("outra", (Path(user), Path(default))))


class RequestsTest(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()  # as preferências do teste não tocam nas do usuário
        self.addCleanup(folder.cleanup)
        patcher = mock.patch.object(store, "PREFS_FILE", Path(folder.name) / "prefs.json")
        patcher.start()
        self.addCleanup(patcher.stop)
        self.service = FakeService()
        self.shown = 0
        self.settings_changed = 0
        self.httpd = make_server(self.service, on_show=self._on_show, on_settings=self._on_settings, port=0)
        self.port = self.httpd.server_address[1]
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        self.addCleanup(self.httpd.server_close)
        self.addCleanup(self.httpd.shutdown)

    def _on_show(self) -> None:
        self.shown += 1

    def _on_settings(self) -> None:
        self.settings_changed += 1

    def request(self, method: str, path: str, body: str | None = None, **headers: str) -> tuple[int, dict | bytes]:
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        headers = {"Host": f"localhost:{self.port}", **{k.replace("_", "-"): v for k, v in headers.items()}}
        connection.request(method, path, body=body, headers=headers)
        response = connection.getresponse()
        data = response.read()
        connection.close()
        is_json = response.getheader("Content-Type") == "application/json"
        return response.status, json.loads(data) if is_json else data

    def test_widget_requests_work(self) -> None:
        self.assertEqual(self.request("GET", "/api/state", Sec_Fetch_Site="same-origin"), (200, {"power": True}))
        status, _ = self.request("POST", "/api/set", '{"power": false}', Content_Type="application/json",
                                 Origin=f"http://localhost:{self.port}")
        self.assertEqual(status, 200)
        self.assertEqual(self.service.applied, [{"power": False}])
        self.assertEqual(self.request("GET", "/")[0], 200)
        self.assertEqual(self.request("GET", "/img/logo")[0], 200)
        self.assertEqual(self.request("GET", "/img/segredo")[0], 404)

    def test_other_pages_are_refused(self) -> None:
        cross_site = [
            ("GET", "/api/state", None, {"Sec_Fetch_Site": "cross-site"}),
            ("GET", "/api/state", None, {"Host": f"evil.example:{self.port}"}),  # DNS rebinding
            ("POST", "/api/set", "{}", {"Content_Type": "application/json", "Origin": "http://evil.example"}),
            ("POST", "/api/set", "{}", {"Content_Type": "text/plain"}),  # o que um <form> de outro site consegue mandar
        ]
        for method, path, body, headers in cross_site:
            with self.subTest(headers=headers):
                self.assertEqual(self.request(method, path, body, **headers)[0], 403)
        self.assertEqual(self.service.applied, [])

    def test_errors_become_clear_status_codes(self) -> None:
        self.assertEqual(self.request("POST", "/api/set", "nao e json", Content_Type="application/json")[0], 400)
        self.assertEqual(self.request("POST", "/api/outra", "{}", Content_Type="application/json")[0], 404)
        self.service.fail_with = NotConfigured("sem credenciais")
        self.assertEqual(self.request("GET", "/api/state")[0], 503)
        self.service.fail_with = TimeoutError("ar fora do alcance")
        self.assertEqual(self.request("GET", "/api/state"), (502, {"error": "ar fora do alcance"}))

    def test_settings_are_saved_validated_and_announced(self) -> None:
        json_type = {"Content_Type": "application/json"}
        status, data = self.request("GET", "/api/settings")
        self.assertEqual(status, 200)
        self.assertEqual((data["lang"], data["accent_app"], data["accent_linked"]), (None, None, True))
        self.assertIn("accent_light", data)

        status, data = self.request("POST", "/api/settings", '{"lang": "en", "accent_app": "#FF8C42", "accent_linked": false}', **json_type)
        self.assertEqual(status, 200)
        self.assertEqual((data["lang"], data["accent_app"], data["accent_linked"]), ("en", "#ff8c42", False))
        self.assertEqual(self.settings_changed, 1)

        for bad in ('{"accent_icon": "vermelho"}', '{"lang": "<script>"}', '{"desconhecido": 1}'):
            with self.subTest(body=bad):
                self.assertEqual(self.request("POST", "/api/settings", bad, **json_type)[0], 400)
        self.assertEqual(self.settings_changed, 1)
        self.assertEqual(self.request("POST", "/api/settings", '{"accent_app": null}', **json_type)[1]["accent_app"], None)
        self.assertEqual(self.request("POST", "/api/settings", "{}", Content_Type="text/plain")[0], 403)

    def test_port_cannot_be_shared(self) -> None:
        intruder = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.addCleanup(intruder.close)
        intruder.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        with self.assertRaises(OSError):
            intruder.bind(("127.0.0.1", self.port))

    def test_show_calls_the_tray(self) -> None:
        self.assertEqual(self.request("GET", "/api/show"), (200, {"tray": True}))
        self.assertEqual(self.shown, 1)


if __name__ == "__main__":
    unittest.main()
