"""Tema do Windows: modo claro/escuro e a cor de destaque escolhida pelo usuário."""

from __future__ import annotations

import contextlib

try:
    import winreg
except ImportError:  # fora do Windows: usa os valores padrão
    winreg = None

PERSONALIZE_KEY = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
ACCENT_KEY = r"Software\Microsoft\Windows\CurrentVersion\Explorer\Accent"
DEFAULT = {"dark": True, "accent_light": "#4cc2ff", "accent_dark": "#0067c0"}


def _read(key: str, name: str):
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key) as handle:
        return winreg.QueryValueEx(handle, name)[0]


def theme() -> dict:
    """`accent_light` é o tom que o Windows usa sobre fundo escuro; `accent_dark`, sobre fundo claro."""
    result = dict(DEFAULT)
    if winreg is None:
        return result
    with contextlib.suppress(OSError):
        result["dark"] = _read(PERSONALIZE_KEY, "SystemUsesLightTheme") == 0
    with contextlib.suppress(OSError, IndexError, TypeError):
        palette = _read(ACCENT_KEY, "AccentPalette")  # 8 tons, 4 bytes (RGBA) cada
        tones = ["#" + bytes(palette[i:i + 3]).hex() for i in range(0, 32, 4)]
        result["accent_light"], result["accent_dark"] = tones[1], tones[4]
    return result


def accent() -> str:
    """A cor de destaque no tom certo para o tema atual."""
    current = theme()
    return current["accent_light"] if current["dark"] else current["accent_dark"]
