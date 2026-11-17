"""Constantes e caminhos usados pelo app inteiro."""

import os
from pathlib import Path

APP_NAME = "Ar Midea"

# O servidor só escuta nesta máquina; nada fica exposto na rede.
HOST = "127.0.0.1"
PORT = 8765
# 127.0.0.1 e não "localhost": o Windows resolve localhost primeiro para o IPv6 (::1), onde outro programa
# pode estar escutando na mesma porta e responder no lugar do app.
URL = f"http://{HOST}:{PORT}"

WEB_DIR = Path(__file__).resolve().parent / "web"  # a interface do painel vai dentro do pacote

# Dados do usuário ficam fora da pasta do projeto, para nunca irem parar num repositório.
DATA_DIR = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local" / "share") / "ArMidea"
CRED_FILE = DATA_DIR / "cred.json"    # IP, id e chave do ar
CAPS_FILE = DATA_DIR / "caps.json"    # o que o ar suporta (cache)
PREFS_FILE = DATA_DIR / "prefs.json"  # preferências do widget
IMG_DIR = DATA_DIR / "img"            # imagens que substituem as padrão (unit-on, unit-off, logo)
ICON_FILE = DATA_DIR / "icon.ico"     # ícone gerado para os atalhos
