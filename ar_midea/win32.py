"""Chamadas à API do Windows que as bibliotecas usadas não cobrem: posição da janela,
menus no tema do sistema, ícones de menu, atalhos e caixas de aviso."""

from __future__ import annotations

import ctypes
import subprocess
from ctypes import wintypes
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont

user32 = ctypes.WinDLL("user32")
gdi32 = ctypes.WinDLL("gdi32")
dwmapi = ctypes.WinDLL("dwmapi")

SPI_GETWORKAREA = 0x30
SWP_NOZORDER, SWP_NOACTIVATE = 0x0004, 0x0010
GWL_EXSTYLE = -20
WS_EX_TOOLWINDOW, WS_EX_APPWINDOW = 0x80, 0x40000
DWMWA_WINDOW_CORNER_PREFERENCE, DWMWCP_ROUND = 33, 2
MIIM_BITMAP = 0x80
MB_ICONWARNING = 0x30
CREATE_NO_WINDOW = 0x08000000
ICON_FONT = r"C:\Windows\Fonts\SegoeIcons.ttf"  # "Segoe Fluent Icons", presente no Windows 11
BASE_DPI = 96

user32.SystemParametersInfoW.argtypes = [wintypes.UINT, wintypes.UINT, ctypes.c_void_p, wintypes.UINT]
user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
user32.GetDpiForWindow.argtypes = [wintypes.HWND]
user32.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.UINT]
user32.SetForegroundWindow.argtypes = [wintypes.HWND]
user32.GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
user32.GetWindowLongPtrW.restype = ctypes.c_ssize_t
user32.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
user32.SetMenuItemInfoW.argtypes = [wintypes.HMENU, wintypes.UINT, wintypes.BOOL, ctypes.c_void_p]
user32.MessageBoxW.argtypes = [wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.UINT]
dwmapi.DwmSetWindowAttribute.argtypes = [wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD]
gdi32.CreateDIBSection.restype = wintypes.HBITMAP
gdi32.CreateDIBSection.argtypes = [wintypes.HDC, ctypes.c_void_p, wintypes.UINT, ctypes.POINTER(ctypes.c_void_p), wintypes.HANDLE, wintypes.DWORD]


class MENUITEMINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.UINT), ("fMask", wintypes.UINT), ("fType", wintypes.UINT), ("fState", wintypes.UINT),
        ("wID", wintypes.UINT), ("hSubMenu", wintypes.HMENU), ("hbmpChecked", wintypes.HBITMAP),
        ("hbmpUnchecked", wintypes.HBITMAP), ("dwItemData", ctypes.c_void_p), ("dwTypeData", wintypes.LPWSTR),
        ("cch", wintypes.UINT), ("hbmpItem", wintypes.HBITMAP),
    ]


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG), ("biHeight", wintypes.LONG), ("biPlanes", wintypes.WORD),
        ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD), ("biSizeImage", wintypes.DWORD),
        ("biXPelsPerMeter", wintypes.LONG), ("biYPelsPerMeter", wintypes.LONG), ("biClrUsed", wintypes.DWORD),
        ("biClrImportant", wintypes.DWORD),
    ]


# ---------- janela ----------

def dock_bottom_right(hwnd: int, width: int, height: int | None = None, margin: int = 12) -> None:
    """Encosta a janela no canto inferior direito, acima da barra de tarefas.
    `width` e `height` são em pixels de CSS; sem `height`, mantém a altura atual."""
    work, current = wintypes.RECT(), wintypes.RECT()
    user32.SystemParametersInfoW(SPI_GETWORKAREA, 0, ctypes.byref(work), 0)
    user32.GetWindowRect(hwnd, ctypes.byref(current))
    scale = (user32.GetDpiForWindow(hwnd) or BASE_DPI) / BASE_DPI
    w = round(width * scale)
    h = round(height * scale) if height else current.bottom - current.top
    h = min(h, work.bottom - work.top - 2 * margin)
    user32.SetWindowPos(hwnd, None, work.right - w - margin, work.bottom - h - margin, w, h, SWP_NOZORDER | SWP_NOACTIVATE)


def round_corners(hwnd: int) -> None:
    preference = ctypes.c_int(DWMWCP_ROUND)
    dwmapi.DwmSetWindowAttribute(hwnd, DWMWA_WINDOW_CORNER_PREFERENCE, ctypes.byref(preference), ctypes.sizeof(preference))


def hide_from_taskbar(hwnd: int) -> None:
    """Tira a janela da barra de tarefas e do Alt+Tab. Só vale se chamada com ela escondida."""
    style = user32.GetWindowLongPtrW(hwnd, GWL_EXSTYLE)
    wanted = (style | WS_EX_TOOLWINDOW) & ~WS_EX_APPWINDOW
    if wanted != style:
        user32.SetWindowLongPtrW(hwnd, GWL_EXSTYLE, wanted)


def bring_to_front(hwnd: int) -> None:
    user32.SetForegroundWindow(hwnd)


def alert(text: str, title: str) -> None:
    user32.MessageBoxW(None, text, title, MB_ICONWARNING)


# ---------- menus ----------

def allow_dark_menus() -> None:
    """Faz os menus de contexto seguirem o tema claro/escuro do Windows.
    Usa duas funções da uxtheme.dll exportadas só por número (não documentadas, estáveis desde o Windows 10 1903)."""
    try:
        uxtheme = ctypes.WinDLL("uxtheme")
        uxtheme[135](1)  # SetPreferredAppMode(AllowDark)
        uxtheme[136]()   # FlushMenuThemes
    except (OSError, AttributeError):
        pass


_glyphs: dict[tuple[int, bool, int], int] = {}


def glyph_bitmap(code: int, dark: bool) -> int:
    """Ícone da fonte do Windows como bitmap com transparência, na cor do texto do menu.
    Devolve 0 se não der para criar (o menu funciona sem ícone)."""
    size = round(16 * (user32.GetDpiForSystem() or BASE_DPI) / BASE_DPI)
    key = (code, dark, size)
    if key not in _glyphs:
        try:
            font = ImageFont.truetype(ICON_FONT, size)
        except OSError:
            _glyphs[key] = 0
            return 0
        image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        ink = (255, 255, 255, 255) if dark else (0, 0, 0, 255)
        ImageDraw.Draw(image).text((size / 2, size / 2), chr(code), font=font, anchor="mm", fill=ink)
        red, green, blue, alpha = image.split()  # o Windows quer BGRA com a cor já multiplicada pela transparência
        pixels = Image.merge("RGBA", [ImageChops.multiply(c, alpha) for c in (blue, green, red)] + [alpha]).tobytes()
        header = BITMAPINFOHEADER(biSize=ctypes.sizeof(BITMAPINFOHEADER), biWidth=size, biHeight=-size, biPlanes=1, biBitCount=32)
        bits = ctypes.c_void_p()
        bitmap = gdi32.CreateDIBSection(None, ctypes.byref(header), 0, ctypes.byref(bits), None, 0)
        if bitmap and bits:
            ctypes.memmove(bits, pixels, len(pixels))
        _glyphs[key] = bitmap or 0
    return _glyphs[key]


def set_menu_item_bitmap(menu: int, index: int, bitmap: int) -> None:
    info = MENUITEMINFO(cbSize=ctypes.sizeof(MENUITEMINFO), fMask=MIIM_BITMAP, hbmpItem=bitmap)
    user32.SetMenuItemInfoW(menu, index, True, ctypes.byref(info))


# ---------- pastas e atalhos ----------

FOLDER_DESKTOP, FOLDER_STARTUP = 0x10, 0x07  # CSIDL_DESKTOPDIRECTORY, CSIDL_STARTUP


def known_folder(csidl: int) -> Path:
    """Pasta especial do usuário no lugar onde ela realmente está (a Área de Trabalho pode estar no OneDrive)."""
    buffer = ctypes.create_unicode_buffer(wintypes.MAX_PATH)
    ctypes.WinDLL("shell32").SHGetFolderPathW(None, csidl, None, 0, buffer)
    return Path(buffer.value)


def create_shortcut(link: Path, target: Path, arguments: str, workdir: Path, icon: Path, description: str) -> None:
    """Cria um atalho .lnk (via PowerShell, que já vem no Windows)."""
    quote = lambda value: "'" + str(value).replace("'", "''") + "'"  # noqa: E731
    script = (
        f"$s=(New-Object -ComObject WScript.Shell).CreateShortcut({quote(link)});"
        f"$s.TargetPath={quote(target)};$s.Arguments={quote(arguments)};$s.WorkingDirectory={quote(workdir)};"
        f"$s.IconLocation={quote(icon)};$s.Description={quote(description)};$s.Save()"
    )
    link.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["powershell", "-NoProfile", "-Command", script], check=True, creationflags=CREATE_NO_WINDOW)
