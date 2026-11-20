"""Cores para mensagens do terminal, com suporte ao CMD do Windows."""

from __future__ import annotations

import ctypes
import os
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from ctypes import wintypes

TITLE = "1;96"
STEP = "96"
SUCCESS = "92"
WARNING = "93"
ERROR = "91"
ENABLE_PROCESSED_OUTPUT = 0x0001
ENABLE_VIRTUAL_TERMINAL_PROCESSING = 0x0004


@contextmanager
def _color_output() -> Iterator[bool]:
    if sys.stdout is None or not sys.stdout.isatty() or os.environ.get("NO_COLOR") or os.environ.get("TERM") == "dumb":
        yield False
        return
    if sys.platform != "win32":
        yield True
        return

    import msvcrt

    kernel32 = ctypes.WinDLL("kernel32")
    kernel32.GetConsoleMode.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
    kernel32.SetConsoleMode.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    handle = msvcrt.get_osfhandle(sys.stdout.fileno())
    original = wintypes.DWORD()
    if not kernel32.GetConsoleMode(handle, ctypes.byref(original)):
        yield False
        return
    mode = original.value | ENABLE_PROCESSED_OUTPUT | ENABLE_VIRTUAL_TERMINAL_PROCESSING
    if mode == original.value:
        yield True
        return
    enabled = bool(kernel32.SetConsoleMode(handle, mode))
    try:
        yield enabled
    finally:
        if enabled:
            kernel32.SetConsoleMode(handle, original.value)


def write(text: str, color: str) -> None:
    with _color_output() as enabled:
        print(f"\x1b[{color}m{text}\x1b[0m" if enabled else text, flush=True)
