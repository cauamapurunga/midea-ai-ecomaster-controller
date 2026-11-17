"""Ponto de entrada: o comando `ar-midea` (ou `python -m ar_midea`)."""

from __future__ import annotations

import argparse
import contextlib
import subprocess
import sys
import urllib.request
from pathlib import Path

from .config import APP_NAME, CRED_FILE, URL
from .i18n import t

COMMANDS = {
    "app": "abre o controle na bandeja do Windows (padrão)",
    "configurar": "primeira configuração: acha o ar e pega a chave dele com a sua conta SmartHome",
    "atalho": "cria o atalho na Área de Trabalho",
    "servidor": "só o servidor do painel, para desenvolvimento (abre no navegador do próprio PC)",
}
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
        print(t("not_configured"))
        return 1
    if already_running():
        return 0
    pythonw = Path(sys.executable).with_name("pythonw.exe")
    if in_terminal() and pythonw.exists():
        # Reabre sem console e devolve o terminal na hora, em vez de deixá-lo preso enquanto o app roda.
        command = [str(pythonw), "-m", "ar_midea"] + (["--bandeja"] if start_hidden else [])
        subprocess.Popen(command, creationflags=DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP, close_fds=True)
        print(t("opened"))
        return 0
    from . import tray
    return tray.run(start_hidden)


def serve() -> int:
    from .aircon import Service
    from .server import make_server
    if not CRED_FILE.exists():
        print(t("not_configured"))
        return 1
    if already_running():
        print(f"O Ar Midea já está aberto e servindo o painel em {URL}")
        return 0
    try:
        httpd = make_server(Service())
    except OSError:
        print(f"Outro programa está usando a porta do Ar Midea ({URL}). Feche-o e tente de novo.")
        return 1
    print(f"Painel em {URL} (Ctrl+C para sair)")
    with contextlib.suppress(KeyboardInterrupt):
        httpd.serve_forever()
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="ar-midea", description=f"{APP_NAME}: controle do ar-condicionado Midea pela rede local.",
        epilog="comandos: " + "; ".join(f"{name} = {text}" for name, text in COMMANDS.items()),
    )
    parser.add_argument("comando", nargs="?", default="app", choices=COMMANDS)
    parser.add_argument("--bandeja", action="store_true", help="inicia só na bandeja, sem abrir a janela")
    parser.add_argument("--ip", help="IP do ar, para o comando configurar (sem isso, procura na rede)")
    args = parser.parse_args(argv)

    if args.comando == "configurar":
        from . import pairing
        return pairing.main(args.ip)
    if args.comando == "atalho":
        from .tray import DESKTOP_LINK, create_shortcut
        create_shortcut(DESKTOP_LINK, hidden=False)
        print(t("shortcut_created", path=DESKTOP_LINK))
        return 0
    if args.comando == "servidor":
        return serve()
    return open_app(args.bandeja)


if __name__ == "__main__":
    sys.exit(main())
