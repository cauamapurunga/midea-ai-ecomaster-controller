"""Ajustes de aparência escolhidos no painel: idioma e cores."""

from __future__ import annotations

import re
from typing import Any

from . import store
from .wintheme import accent, theme

COLOR = re.compile(r"#[0-9a-f]{6}")
LANGUAGE = re.compile(r"[A-Za-z]{2,3}(-[A-Za-z]{2,4})?")


def _color(value: Any) -> str | None:
    """Cor "#rrggbb", ou None para acompanhar a cor de destaque do Windows."""
    if value is None:
        return None
    color = str(value).lower()
    if not COLOR.fullmatch(color):
        raise ValueError(f"Cor inválida: {value!r}")
    return color


def _language(value: Any) -> str | None:
    """Código de idioma como "pt-BR", ou None para acompanhar o idioma do Windows."""
    if value is None:
        return None
    if not LANGUAGE.fullmatch(str(value)):
        raise ValueError(f"Idioma inválido: {value!r}")
    return str(value)


VALIDATORS = {"lang": _language, "accent_app": _color, "accent_icon": _color, "accent_linked": bool}


def current() -> dict[str, Any]:
    """Tema do Windows mais as escolhas do usuário."""
    return {**theme(), **{key: store.pref(key) for key in VALIDATORS}}


def update(changes: dict[str, Any]) -> dict[str, Any]:
    unknown = changes.keys() - VALIDATORS.keys()
    if unknown:
        raise ValueError(f"Ajustes desconhecidos: {', '.join(sorted(unknown))}")
    cleaned = {key: VALIDATORS[key](value) for key, value in changes.items()}  # valida tudo antes de gravar
    for key, value in cleaned.items():
        store.set_pref(key, value)
    return current()


def icon_color() -> str:
    """Cor do ícone da bandeja: a escolhida ou a de destaque do Windows."""
    return store.pref("accent_icon") or accent()
