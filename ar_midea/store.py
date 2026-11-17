"""Leitura e gravação dos pequenos arquivos JSON do app (credenciais, capacidades, preferências)."""

import json
import os
from pathlib import Path
from typing import Any

from .config import PREFS_FILE

PREF_DEFAULTS: dict[str, Any] = {
    "beep": False,             # o ar apita ao receber cada comando
    "off_at": None,            # horário (epoch) em que o timer desliga o ar
    # O AI Ecomaster diz suportar aletas laterais pela rede, mas elas são manuais (alavanca), então vêm escondidas.
    # Aparelhos com motor nas aletas laterais: True mostra a oscilação lateral e as posições fixas.
    "horizontal_vanes": False,
    "follow_me_button": False,  # experimental: mostra o botão Siga-me (sensor do controle remoto)
    "lang": None,              # idioma do painel e do menu (None = o do Windows)
    "accent_app": None,        # cor de destaque do painel, "#rrggbb" (None = a do Windows)
    "accent_icon": None,       # cor do ícone da bandeja (None = a do Windows)
    "accent_linked": True,     # painel e ícone usam a mesma cor
}


def load(path: Path, default: Any = None) -> Any:
    """Lê um JSON; devolve `default` se o arquivo não existir ou estiver corrompido."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def save(path: Path, data: Any) -> None:
    """Grava de forma atômica: escreve num temporário e troca, para nunca deixar um arquivo pela metade."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=1), encoding="utf-8")
    os.replace(tmp, path)


def pref(key: str) -> Any:
    return {**PREF_DEFAULTS, **(load(PREFS_FILE) or {})}[key]


def set_pref(key: str, value: Any) -> None:
    save(PREFS_FILE, {**(load(PREFS_FILE) or {}), key: value})
