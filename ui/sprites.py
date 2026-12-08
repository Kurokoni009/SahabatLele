"""Sprite pixel art ikan lele, digambar lewat kode (tanpa berkas gambar).

Tiap kategori punya proporsi tubuh sendiri sehingga mudah dibedakan
tanpa membaca label:
  - Bongsor : panjang, besar, kepala lebar, sungut panjang
  - Normal  : sedang
  - Kuntet  : pendek dan gemuk, tubuh kecil

Sprite dibuat sebagai grid piksel lalu diperbesar dengan NEAREST agar tetap tajam.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

from PIL import Image

from ui import theme


@dataclass(frozen=True)
class BentukIkan:
    panjang: int      # panjang badan (sel)
    tinggi: int       # tinggi badan (sel)
    ekor: int         # panjang sirip ekor (sel)
    sungut: int       # panjang sungut (sel)
    skala_dasar: float  # pengali ukuran dasar di kolam


BENTUK = {
    "LeleBongsor": BentukIkan(panjang=30, tinggi=11, ekor=6, sungut=5, skala_dasar=1.0),
    "LeleNormal": BentukIkan(panjang=21, tinggi=9, ekor=5, sungut=3, skala_dasar=0.78),
    "LeleKuntet": BentukIkan(panjang=12, tinggi=8, ekor=3, sungut=2, skala_dasar=0.62),
}

_TRANSPARAN = (0, 0, 0, 0)


def _rgba(hexwarna: str) -> tuple[int, int, int, int]:
    r, g, b = theme.hex_ke_rgb(hexwarna)
    return (r, g, b, 255)


def _profil(t: float) -> float:
    """Tinggi relatif badan (0..1) pada posisi t (0 = pangkal ekor, 1 = moncong)."""
    if t < 0.15:
        return 0.30 + 0.9 * t
    if t < 0.78:
        return 0.435 + 0.565 * ((t - 0.15) / 0.63) ** 0.8
    # kepala pipih dan lebar, ujung membulat
    sisa = (t - 0.78) / 0.22
    return 1.0 - 0.28 * sisa ** 2


@lru_cache(maxsize=None)
def buat_dasar(kategori: str, frame: int) -> Image.Image:
    """Gambar ikan menghadap KANAN, 1 sel = 1 piksel. frame 0/1 = ekor naik/turun."""
    b = BENTUK[kategori]
    warna = theme.WARNA_KATEGORI[kategori]
    badan, garis = _rgba(warna), _rgba(theme.gelapkan(warna, 0.55))
    perut = _rgba(theme.terangkan(warna, 0.38))
    sirip = _rgba(theme.gelapkan(warna, 0.82))

    lebar = b.ekor + b.panjang + b.sungut + 2
    tinggi = b.tinggi + 6
    gambar = Image.new("RGBA", (lebar, tinggi), _TRANSPARAN)
    px = gambar.load()
    cy = tinggi // 2
    x0 = b.ekor  # kolom awal badan

    kosong = set()
    isi: dict[tuple[int, int], tuple] = {}

    # badan
    for i in range(b.panjang):
        t = i / (b.panjang - 1)
        setengah = max(1.0, (b.tinggi / 2) * _profil(t))
        atas = cy - int(round(setengah))
        bawah = cy + int(round(setengah * 0.72))   # perut lebih datar
        for y in range(atas, bawah + 1):
            isi[(x0 + i, y)] = badan
        # perut lebih terang (30% bagian bawah)
        tebal = bawah - atas + 1
        for y in range(bawah - max(1, int(tebal * 0.3)) + 1, bawah + 1):
            isi[(x0 + i, y)] = perut

    # sirip punggung kecil
    pa = x0 + int(b.panjang * 0.42)
    atas_dorsal = cy - int(round((b.tinggi / 2) * _profil(0.42)))
    for k in range(max(2, b.panjang // 7)):
        for dy in range(1, 2 + (1 if k in (1,) else 0) + 1):
            isi[(pa + k, atas_dorsal - dy)] = sirip

    # sirip ekor: kipas yang mengayun naik/turun antar frame
    geser = -1 if frame == 0 else 1
    for j in range(b.ekor):                      # j=0 ujung terjauh
        sisa = 1 - j / b.ekor
        tinggi_ekor = 2 + int(b.tinggi * 0.55 * sisa)
        pusat = cy + geser * int(round(2.2 * sisa))
        for y in range(pusat - tinggi_ekor // 2, pusat + tinggi_ekor // 2 + 1):
            isi[(j, y)] = sirip
    for y in range(cy - 1, cy + 2):              # pangkal ekor menyambung ke badan
        isi[(b.ekor - 1, y)] = sirip

    # sungut (kumis) di depan moncong, dua sisi
    xm = x0 + b.panjang
    ym = cy + 1
    for k in range(b.sungut):
        isi[(xm + k, ym - (1 if k > 0 else 0))] = garis
        isi[(xm + k, ym + 1 + (1 if k > 1 else 0))] = garis
    if b.sungut >= 4:
        for k in range(2):
            isi[(xm - 1 + k, ym - 3 - k)] = garis

    # garis tepi
    titik = set(isi)
    for (x, y) in list(titik):
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (x + dx, y + dy)
            if n not in titik:
                kosong.add(n)
    for (x, y), w in isi.items():
        if 0 <= x < lebar and 0 <= y < tinggi:
            px[x, y] = w
    for (x, y) in kosong:
        if 0 <= x < lebar and 0 <= y < tinggi and px[x, y][3] == 0:
            px[x, y] = garis

    # mata (besar relatif untuk kuntet agar terlihat lucu)
    ex = x0 + int(b.panjang * 0.80)
    ey = cy - max(1, int(b.tinggi * 0.18))
    ukuran_mata = 2 if kategori == "LeleKuntet" or b.tinggi >= 10 else 1
    for dx in range(ukuran_mata):
        for dy in range(ukuran_mata):
            px[ex + dx, ey + dy] = (20, 20, 20, 255)
    px[ex, ey] = (255, 255, 255, 255) if ukuran_mata == 2 else (20, 20, 20, 255)
    if ukuran_mata == 2:
        px[ex + 1, ey + 1] = (20, 20, 20, 255)
        px[ex + 1, ey] = (20, 20, 20, 255)
        px[ex, ey + 1] = (20, 20, 20, 255)
    return gambar


@lru_cache(maxsize=512)
def ambil_gambar(kategori: str, frame: int, hadap_kanan: bool, lebar_px: int) -> Image.Image:
    """Sprite siap tampil dengan lebar `lebar_px` (dibulatkan agar cache efisien)."""
    dasar = buat_dasar(kategori, frame)
    rasio = lebar_px / dasar.width
    baru = dasar.resize((max(1, int(dasar.width * rasio)), max(1, int(dasar.height * rasio))),
                        Image.NEAREST)
    if not hadap_kanan:
        baru = baru.transpose(Image.FLIP_LEFT_RIGHT)
    return baru


def lebar_dasar(kategori: str, sel_px: int = 3) -> int:
    return buat_dasar(kategori, 0).width * sel_px
