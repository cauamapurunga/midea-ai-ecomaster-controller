"""O app da bandeja: ícone ao lado do relógio e a janelinha do widget.

Clique no ícone abre/fecha o controle; botão direito abre o menu.
"""

from __future__ import annotations

import contextlib
import os
import sys
import threading
import time
from pathlib import Path

import pystray
import webview
from PIL import Image

from . import settings, win32
from .aircon import Service
from .config import APP_NAME, CRED_FILE, DATA_DIR, ICON_FILE, IMG_DIR, PORT, URL, WEB_DIR
from .i18n import t
from .server import find_image, make_server
from .wintheme import theme

WINDOW_WIDTH = 340            # px de CSS; a altura acompanha o conteúdo da página
INITIAL_HEIGHT = 460
REOPEN_GUARD_S = 0.4          # o clique no ícone tira o foco e já fecha a janela; não reabrir em seguida
IDLE_REFRESH_S = 120          # com a janela fechada, consulta o ar só de vez em quando
WATCH_INTERVAL_S = 5
BACKGROUND = {True: "#202020", False: "#f3f3f3"}

DESKTOP_LINK = win32.known_folder(win32.FOLDER_DESKTOP) / f"{APP_NAME}.lnk"
STARTUP_LINK = win32.known_folder(win32.FOLDER_STARTUP) / f"{APP_NAME}.lnk"

# Ícones do menu (fonte "Segoe Fluent Icons")
GLYPH_OPEN, GLYPH_POWER, GLYPH_EXIT = 0xE8A7, 0xE7E8, 0xF3B1


def logo_shape() -> Image.Image:
    """Só o formato do logo (canal alfa); a cor vem do tema do Windows."""
    for folder in (IMG_DIR, WEB_DIR / "img"):  # primeiro a imagem do usuário, depois a padrão
        path = find_image("logo", (folder,))
        if path is None:
            continue
        try:
            return Image.open(path).convert("RGBA").getchannel("A")
        except (OSError, ValueError):  # formato que o Pillow não abre (ex.: SVG)
            continue
    return Image.new("L", (64, 64), 255)


def tinted_logo(color: str) -> Image.Image:
    shape = logo_shape()
    image = Image.new("RGBA", shape.size, color)
    image.putalpha(shape)
    return image


def create_shortcut(link: Path, *, hidden: bool) -> None:
    """Atalho que abre o app sem janela de console. `hidden` = inicia só na bandeja."""
    tinted_logo(settings.icon_color()).save(ICON_FILE, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (256, 256)])
    pythonw = Path(sys.executable).with_name("pythonw.exe")
    arguments = "-m ar_midea" + (" --bandeja" if hidden else "")
    win32.create_shortcut(link, pythonw, arguments, DATA_DIR, ICON_FILE, t("shortcut"))


class PageApi:
    """O pouco que a página do widget pode pedir ao app (exposto ao JavaScript pela pywebview)."""

    def __init__(self, app: TrayApp) -> None:
        self._app = app

    def hide(self) -> None:
        self._app.hide()

    def fit(self, height: float) -> None:
        self._app.fit(height)


class TrayApp:
    def __init__(self, start_hidden: bool) -> None:
        self.start_hidden = start_hidden
        self.service = Service()
        self.httpd = make_server(self.service, on_show=self._show_async, on_settings=self._on_settings)
        self.visible = False
        self.hidden_at = 0.0
        self.content_height = 0
        self.logo_color = settings.icon_color()

        self.window = webview.create_window(
            APP_NAME, URL, width=WINDOW_WIDTH, height=INITIAL_HEIGHT, frameless=True, easy_drag=False,
            on_top=True, hidden=True, resizable=False, js_api=PageApi(self), background_color=BACKGROUND[theme()["dark"]],
        )
        self.window.events.closing += self._on_closing

        win32.allow_dark_menus()
        self._install_menu_icons()
        self.icon = pystray.Icon("ArMidea", tinted_logo(self.logo_color), APP_NAME, menu=pystray.Menu(
            pystray.MenuItem(lambda _: t("open"), self.toggle, default=True),   # textos em função: seguem o idioma escolhido
            pystray.MenuItem(lambda _: t("turn_off" if self._power_on() else "turn_on"), self.toggle_power),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(lambda _: t("startup"), self.toggle_startup, checked=lambda _: STARTUP_LINK.exists()),
            pystray.MenuItem(lambda _: t("quit"), self.quit),
        ))
        self.menu_glyphs = [GLYPH_OPEN, GLYPH_POWER, None, None, GLYPH_EXIT]  # na ordem dos itens acima

    def run(self) -> None:
        threading.Thread(target=self.httpd.serve_forever, name="http", daemon=True).start()
        threading.Thread(target=self.icon.run, name="tray", daemon=True).start()
        threading.Thread(target=self._watch, name="watch", daemon=True).start()
        webview.start(self._on_started)  # bloqueia na thread principal até o app sair

    # ---------- janela ----------

    def hide(self) -> None:
        if not self.visible:
            return
        self.visible, self.hidden_at = False, time.time()
        self._js("window.__hidden = true;")
        self.window.hide()

    def fit(self, height: float) -> None:
        """A página informa a altura do conteúdo; a janela se ajusta e continua colada no canto."""
        if int(height) != self.content_height:
            self.content_height = int(height)
            self._dock()

    # ---------- menu da bandeja ----------

    def toggle(self, *_) -> None:
        if self.visible:
            self.hide()
        elif time.time() - self.hidden_at > REOPEN_GUARD_S:
            self.show()

    def show(self) -> None:
        win32.hide_from_taskbar(self._hwnd())  # precisa ser antes de mostrar
        self.window.show()
        self._dock()
        win32.bring_to_front(self._hwnd())
        self.visible = True
        self._js("window.__hidden = false; window.refreshNow && refreshNow();")

    def toggle_power(self, *_) -> None:
        def work() -> None:
            try:
                self.service.apply({"power": not self._power_on()})
            except Exception:
                return  # o widget mostra o erro de conexão quando for aberto
            if self.visible:
                self._js("window.refreshNow && refreshNow();")
            self._refresh_icon()
        threading.Thread(target=work, daemon=True).start()

    def toggle_startup(self, *_) -> None:
        if STARTUP_LINK.exists():
            STARTUP_LINK.unlink()
        else:
            create_shortcut(STARTUP_LINK, hidden=True)

    def quit(self, *_) -> None:
        self.icon.stop()
        os._exit(0)  # encerra também as threads do servidor e da janela

    # ---------- internos ----------

    def _on_started(self) -> None:
        if not self.start_hidden:
            time.sleep(0.6)  # dá tempo de a página carregar antes de aparecer
            self.show()

    def _on_closing(self) -> bool:
        self.hide()
        return False  # Alt+F4 só esconde; para sair, use o menu

    def _show_async(self) -> None:
        threading.Thread(target=self.show, daemon=True).start()

    def _on_settings(self) -> None:
        """Idioma ou cor mudou no painel: atualiza o ícone e o menu na hora."""
        with contextlib.suppress(Exception):
            self._refresh_icon()

    def _hwnd(self) -> int:
        return int(self.window.native.Handle.ToInt64())

    def _dock(self) -> None:
        hwnd = self._hwnd()
        win32.dock_bottom_right(hwnd, WINDOW_WIDTH, self.content_height or None)
        win32.round_corners(hwnd)

    def _js(self, script: str) -> None:
        with contextlib.suppress(Exception):  # página ainda carregando
            self.window.evaluate_js(script)

    def _power_on(self) -> bool:
        return bool(self.service.aircon.state.get("power"))

    def _watch(self) -> None:
        """Mantém o texto e a cor do ícone em dia."""
        while True:
            if time.time() - self.service.aircon.read_at > IDLE_REFRESH_S:
                with contextlib.suppress(Exception):  # ar fora do alcance: tenta de novo na próxima volta
                    self.service.read()
            with contextlib.suppress(Exception):
                self._refresh_icon()
            time.sleep(WATCH_INTERVAL_S)

    def _refresh_icon(self) -> None:
        state = self.service.aircon.state
        if not state:
            title = APP_NAME
        elif state.get("power"):
            left = self.service.aircon.timer_minutes()
            countdown = f"{left // 60}h{left % 60:02d}" if left >= 60 else f"{left} min"
            timer = " · " + t("off_in", time=countdown) if left else ""
            title = f"{APP_NAME} · {round(state['target'])}° · {t('room')} {round(state['indoor'])}°{timer}"
        else:
            title = f"{APP_NAME} · {t('off')}"
        self.icon.title = title
        self.icon.update_menu()
        color = settings.icon_color()
        if color != self.logo_color:  # a cor escolhida, ou a de destaque do Windows, mudou
            self.logo_color = color
            self.icon.icon = tinted_logo(color)

    def _install_menu_icons(self) -> None:
        """A pystray não oferece ícones nos itens do menu; acrescentamos depois que ela o monta."""
        build_plain = pystray._win32.Icon._create_menu
        app = self

        def build_with_icons(icon, descriptors, callbacks):
            menu = build_plain(icon, descriptors, callbacks)
            try:
                if menu and descriptors is icon.menu:
                    dark = theme()["dark"]
                    for index, code in enumerate(app.menu_glyphs):
                        bitmap = win32.glyph_bitmap(code, dark) if code else 0
                        if bitmap:
                            win32.set_menu_item_bitmap(menu, index, bitmap)
            except Exception:
                pass  # sem ícones o menu continua funcionando
            return menu

        pystray._win32.Icon._create_menu = build_with_icons


def run(start_hidden: bool = False) -> int:
    if not CRED_FILE.exists():
        win32.alert(t("not_configured"), APP_NAME)
        return 1
    try:
        app = TrayApp(start_hidden)
    except OSError:  # porta ocupada por outro programa
        win32.alert(t("port_busy", port=PORT), APP_NAME)
        return 1
    app.run()
    return 0
