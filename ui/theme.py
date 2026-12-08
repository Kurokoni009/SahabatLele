"""Design system SahabatLele: warna, font, dan konstanta tampilan.

Semua warna dikumpulkan di sini supaya tampilan konsisten di seluruh halaman.
"""
from __future__ import annotations

import tkinter.font as tkfont

# --- Palet utama --------------------------------------------------------
CREAM = "#F6F1E4"        # latar aplikasi
PANEL = "#FCFAF3"        # kartu / panel
PANEL_ALT = "#EFE9D8"    # panel sekunder, sidebar
LINE = "#DDD4BC"         # garis tipis
SAGE = "#7C9A6E"         # hijau sage utama
SAGE_DARK = "#5B7A52"
SAGE_DEEP = "#3F5A3A"
SAGE_LIGHT = "#DCE6D1"
WATER = "#5FA8A4"        # air kolam
WATER_DARK = "#3F8683"
WATER_LIGHT = "#8CC7C0"
WATER_DEEP = "#2F6B6B"
BROWN = "#A8845A"        # cokelat muda pendukung
BROWN_DARK = "#7A5C3A"
BROWN_LIGHT = "#D9C3A0"
SAND = "#E6D5AE"
TEXT = "#2F3A2C"
MUTED = "#6F7A68"
WHITE = "#FFFFFF"

# --- Aksen (dipakai seperlunya) -----------------------------------------
AMBER = "#D9822B"
DANGER = "#C4553F"
DANGER_LIGHT = "#F3D9D2"
OK = "#5B7A52"
WARN_LIGHT = "#F6E3C4"

# --- Warna kategori lele (dipakai di sprite, chip, dan grafik) -----------
KATEGORI = ["LeleBongsor", "LeleNormal", "LeleKuntet"]
NAMA_KATEGORI = {
    "LeleBongsor": "Lele Bongsor",
    "LeleNormal": "Lele Normal",
    "LeleKuntet": "Lele Kuntet",
}
WARNA_KATEGORI = {
    "LeleBongsor": "#4A4036",   # cokelat arang, paling besar
    "LeleNormal": "#8B7B5E",    # khaki
    "LeleKuntet": "#D6B86A",    # emas pucat, paling kecil
}
KETERANGAN_KATEGORI = {
    "LeleBongsor": "Paling besar dan panjang. Tumbuh paling cepat, berpotensi memangsa yang kecil.",
    "LeleNormal": "Ukuran sedang. Pertumbuhan wajar dan jarang jadi korban.",
    "LeleKuntet": "Paling kecil dan pendek. Tumbuh lambat, paling rentan dimangsa.",
}

_FONT_PREF = ["Segoe UI", "Inter", "SF Pro Text", "Helvetica Neue", "Noto Sans",
              "DejaVu Sans", "Arial"]
_FONT_MONO = ["Consolas", "Cascadia Mono", "Menlo", "DejaVu Sans Mono", "Courier New"]
_cache: dict[str, str] = {}


def _pilih(daftar: list[str], kunci: str) -> str:
    if kunci in _cache:
        return _cache[kunci]
    ada = {f.lower(): f for f in tkfont.families()}
    for nama in daftar:
        if nama.lower() in ada:
            _cache[kunci] = ada[nama.lower()]
            return _cache[kunci]
    _cache[kunci] = "TkDefaultFont"
    return _cache[kunci]


def font(ukuran: int = 12, tebal: bool = False) -> tuple:
    """Font teks biasa. Harus dipanggil setelah jendela Tk dibuat."""
    return (_pilih(_FONT_PREF, "sans"), ukuran, "bold" if tebal else "normal")


def font_mono(ukuran: int = 11, tebal: bool = False) -> tuple:
    return (_pilih(_FONT_MONO, "mono"), ukuran, "bold" if tebal else "normal")


def hex_ke_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def gelapkan(h: str, faktor: float = 0.72) -> str:
    r, g, b = hex_ke_rgb(h)
    return "#%02X%02X%02X" % (int(r * faktor), int(g * faktor), int(b * faktor))


def terangkan(h: str, faktor: float = 0.35) -> str:
    r, g, b = hex_ke_rgb(h)
    return "#%02X%02X%02X" % (
        int(r + (255 - r) * faktor), int(g + (255 - g) * faktor), int(b + (255 - b) * faktor))
