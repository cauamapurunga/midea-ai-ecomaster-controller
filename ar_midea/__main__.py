"""Ponto de entrada: o comando `ar-midea` (ou `python -m ar_midea`)."""

from __future__ import annotations

import argparse
import contextlib
import subprocess
import sys
import urllib.request
from pathlib import Path

from . import console
from .config import APP_NAME, CRED_FILE, URL
from .i18n import t

COMMANDS = {
    "app": "Open the control in the Windows system tray (default)",
    "setup": "Find the air conditioner and connect it using your SmartHome account",
    "shortcut": "Create a desktop shortcut",
    "serve": "Run the widget server for local development",
}
ALIASES = {"configurar": "setup", "atalho": "shortcut", "servidor": "serve"}
DETACHED_PROCESS, CREATE_NEW_PROCESS_GROUP = 0x00000008, 0x00000200


def already_running() -> bool:
    """Se já houver uma instância, pede para ela mostrar a janela."""
    try:
        urllib.request.urlopen(f"{URL}/api/show", timeout=3).close()
        return True
    except OSError:
        return False


def in_terminal() -> bool:
    """Verdadeiro quando alguém digitou o comando num terminal (e não veio do atalho, que usa pythonw)."""
    return sys.stdout is not None and sys.stdout.isatty()


def open_app(start_hidden: bool) -> int:
    if not CRED_FILE.exists() and in_terminal():
        console.write(t("not_configured"), console.WARNING)
        return 1
    if already_running():
        return 0
    pythonw = Path(sys.executable).with_name("pythonw.exe")
    if in_terminal() and pythonw.exists():
        # Reabre sem console e devolve o terminal na hora, em vez de deixá-lo preso enquanto o app roda.
        command = [str(pythonw), "-m", "ar_midea"] + (["--tray"] if start_hidden else [])
        subprocess.Popen(command, creationflags=DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP, close_fds=True)
        console.write(t("opened"), console.SUCCESS)
        return 0
    from . import tray
    return tray.run(start_hidden)


def serve() -> int:
    from .aircon import Service
    from .server import make_server
    if not CRED_FILE.exists():
        console.write(t("not_configured"), console.WARNING)
        return 1
    if already_running():
        console.write(t("server_running", url=URL), console.STEP)
        return 0
    try:
        httpd = make_server(Service())
    except OSError:
        console.write(t("server_busy", url=URL), console.ERROR)
        return 1
    console.write(t("server_started", url=URL), console.SUCCESS)
    with contextlib.suppress(KeyboardInterrupt):
        httpd.serve_forever()
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="ar-midea",
        description=f"{APP_NAME} — Control your Midea air conditioner over your local network.",
        epilog="Commands:\n" + "\n".join(f"  {name:8} {text}" for name, text in COMMANDS.items()),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("command", nargs="?", default="app", choices=(*COMMANDS, *ALIASES), metavar="{" + ",".join(COMMANDS) + "}")
    parser.add_argument("--tray", "--bandeja", action="store_true", help="Start in the system tray with the widget closed")
    parser.add_argument("--ip", help="Air conditioner IP address for setup (default: discover automatically)")
    args = parser.parse_args(argv)
    command = ALIASES.get(args.command, args.command)

    if command == "setup":
        from . import pairing
        return pairing.main(args.ip)
    if command == "shortcut":
        from .tray import DESKTOP_LINK, create_shortcut
        create_shortcut(DESKTOP_LINK, hidden=False)
        console.write(t("shortcut_created", path=DESKTOP_LINK), console.SUCCESS)
        return 0
    if command == "serve":
        return serve()
    return open_app(args.tray)


if __name__ == "__main__":
    sys.exit(main())
