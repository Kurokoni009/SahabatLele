"""Komponen UI bersama (kartu, kolom isian, gauge, meter, tabel, notifikasi)."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Callable

import customtkinter as ctk
from PIL import Image

from ui import sprites, theme


# ---------------------------------------------------------------- dasar
def kartu(master, **kw) -> ctk.CTkFrame:
    kw.setdefault("fg_color", theme.PANEL)
    kw.setdefault("border_color", theme.LINE)
    kw.setdefault("border_width", 1)
    kw.setdefault("corner_radius", 8)
    return ctk.CTkFrame(master, **kw)


def label(master, teks: str = "", ukuran: int = 12, tebal: bool = False,
          warna: str = theme.TEXT, **kw) -> ctk.CTkLabel:
    kw.setdefault("anchor", "w")
    kw.setdefault("justify", "left")
    return ctk.CTkLabel(master, text=teks, font=theme.font(ukuran, tebal), text_color=warna, **kw)


def petunjuk(master, teks: str, lebar: int = 360) -> ctk.CTkLabel:
    return label(master, teks, 11, warna=theme.MUTED, wraplength=lebar)


def tombol(master, teks: str, perintah: Callable | None = None, gaya: str = "utama",
           lebar: int = 140, tinggi: int = 36) -> ctk.CTkButton:
    gaya_map = {
        "utama": dict(fg_color=theme.SAGE_DARK, hover_color=theme.SAGE_DEEP,
                      text_color=theme.WHITE, border_width=0),
        "sekunder": dict(fg_color=theme.PANEL, hover_color=theme.SAGE_LIGHT,
                         text_color=theme.SAGE_DEEP, border_width=2, border_color=theme.SAGE),
        "cokelat": dict(fg_color=theme.BROWN_LIGHT, hover_color=theme.SAND,
                        text_color=theme.BROWN_DARK, border_width=2, border_color=theme.BROWN),
        "bahaya": dict(fg_color=theme.PANEL, hover_color=theme.DANGER_LIGHT,
                       text_color=theme.DANGER, border_width=2, border_color=theme.DANGER),
    }[gaya]
    return ctk.CTkButton(master, text=teks, command=perintah, width=lebar, height=tinggi,
                         corner_radius=6, font=theme.font(12, True), **gaya_map)


def entry(master, var: tk.StringVar, lebar: int = 110, **kw) -> ctk.CTkEntry:
    return ctk.CTkEntry(master, textvariable=var, width=lebar, height=34, corner_radius=6,
                        fg_color=theme.WHITE, border_color=theme.LINE, border_width=2,
                        text_color=theme.TEXT, font=theme.font(12), **kw)


def dropdown(master, nilai: list[str], var: tk.StringVar, lebar: int = 180,
             perintah: Callable | None = None) -> ctk.CTkOptionMenu:
    return ctk.CTkOptionMenu(
        master, values=nilai, variable=var, width=lebar, height=34, corner_radius=6,
        fg_color=theme.WHITE, button_color=theme.SAGE, button_hover_color=theme.SAGE_DARK,
        text_color=theme.TEXT, dropdown_fg_color=theme.PANEL, dropdown_text_color=theme.TEXT,
        dropdown_hover_color=theme.SAGE_LIGHT, font=theme.font(12), dropdown_font=theme.font(12),
        command=perintah)


def segmen(master, nilai: list[str], var: tk.StringVar, perintah: Callable | None = None,
           lebar: int = 300) -> ctk.CTkSegmentedButton:
    return ctk.CTkSegmentedButton(
        master, values=nilai, variable=var, command=perintah, width=lebar, height=34,
        corner_radius=6, selected_color=theme.SAGE_DARK, selected_hover_color=theme.SAGE_DEEP,
        unselected_color=theme.PANEL_ALT, unselected_hover_color=theme.SAGE_LIGHT,
        text_color=theme.TEXT, fg_color=theme.PANEL_ALT, font=theme.font(12, True))


def slider(master, dari: float, sampai: float, var: tk.DoubleVar, langkah: int | None = None,
           perintah: Callable | None = None, lebar: int = 260) -> ctk.CTkSlider:
    return ctk.CTkSlider(master, from_=dari, to=sampai, variable=var, width=lebar, height=16,
                         number_of_steps=langkah, command=perintah,
                         button_color=theme.SAGE_DARK, button_hover_color=theme.SAGE_DEEP,
                         progress_color=theme.SAGE, fg_color=theme.SAGE_LIGHT)


def chip(master, teks: str, warna_latar: str, warna_teks: str = theme.TEXT) -> ctk.CTkLabel:
    return ctk.CTkLabel(master, text=teks, fg_color=warna_latar, text_color=warna_teks,
                        corner_radius=10, font=theme.font(11, True), padx=10, pady=2, height=22)


def judul_kartu(master, nomor: str, teks: str) -> ctk.CTkFrame:
    f = ctk.CTkFrame(master, fg_color="transparent")
    if nomor:
        ctk.CTkLabel(f, text=nomor, width=26, height=26, corner_radius=4, fg_color=theme.SAGE,
                     text_color=theme.WHITE, font=theme.font(12, True)).pack(side="left")
    label(f, teks, 14, True).pack(side="left", padx=(8 if nomor else 0, 0))
    return f


# ---------------------------------------------------------------- ikon ikan
_ikon_cache: dict[tuple, ctk.CTkImage] = {}


def ikon_ikan(kategori: str, lebar: int = 64, frame: int = 0) -> ctk.CTkImage:
    kunci = (kategori, lebar, frame)
    if kunci not in _ikon_cache:
        pil = sprites.ambil_gambar(kategori, frame, True, lebar)
        _ikon_cache[kunci] = ctk.CTkImage(light_image=pil, dark_image=pil, size=pil.size)
    return _ikon_cache[kunci]


def label_ikan(master, kategori: str, lebar: int = 64) -> ctk.CTkLabel:
    return ctk.CTkLabel(master, text="", image=ikon_ikan(kategori, lebar), fg_color="transparent")


# ---------------------------------------------------------------- kartu statistik
class KartuStat(ctk.CTkFrame):
    def __init__(self, master, judul: str, nilai: str = "–", sub: str = "",
                 warna: str = theme.SAGE, kategori: str | None = None, **kw) -> None:
        super().__init__(master, fg_color=theme.PANEL, border_color=theme.LINE,
                         border_width=1, corner_radius=8, **kw)
        garis = ctk.CTkFrame(self, width=5, height=1, fg_color=warna, corner_radius=2)
        garis.pack(side="left", fill="y", padx=(6, 0), pady=8)
        isi = ctk.CTkFrame(self, fg_color="transparent")
        isi.pack(side="left", fill="both", expand=True, padx=(10, 10), pady=8)
        atas = ctk.CTkFrame(isi, fg_color="transparent")
        atas.pack(fill="x")
        label(atas, judul, 11, warna=theme.MUTED).pack(side="left")
        if kategori:
            label_ikan(atas, kategori, 40).pack(side="right")
        self._nilai = label(isi, nilai, 24, True)
        self._nilai.pack(fill="x")
        self._sub = label(isi, sub, 11, warna=theme.MUTED, wraplength=170)
        self._sub.pack(fill="x")

    def set(self, nilai: str, sub: str = "") -> None:
        self._nilai.configure(text=nilai)
        self._sub.configure(text=sub)


# ---------------------------------------------------------------- gauge survival rate
class GaugeSurvival(tk.Canvas):
    def __init__(self, master, ukuran: int = 190, **kw) -> None:
        super().__init__(master, width=ukuran, height=ukuran, bg=theme.PANEL,
                         highlightthickness=0, **kw)
        self.u = ukuran
        self.set(None)

    def set(self, persen: float | None) -> None:
        self.delete("all")
        u, m = self.u, 16
        self.create_arc(m, m, u - m, u - m, start=0, extent=359.9, style="arc",
                        outline=theme.SAGE_LIGHT, width=18)
        if persen is None:
            self.create_text(u / 2, u / 2, text="–", fill=theme.MUTED, font=theme.font(30, True))
            return
        warna = theme.SAGE_DARK if persen >= 85 else (theme.AMBER if persen >= 70 else theme.DANGER)
        self.create_arc(m, m, u - m, u - m, start=90, extent=-3.6 * max(0.01, persen),
                        style="arc", outline=warna, width=18)
        self.create_text(u / 2, u / 2 - 6, text=f"{persen:.1f}%".replace(".", ","),
                         fill=theme.TEXT, font=theme.font(26, True))
        self.create_text(u / 2, u / 2 + 24, text="bertahan hidup", fill=theme.MUTED,
                         font=theme.font(11))


# ---------------------------------------------------------------- meter risiko
class MeterRisiko(tk.Canvas):
    WARNA = [theme.SAGE, theme.AMBER, theme.DANGER]

    def __init__(self, master, lebar: int = 280, **kw) -> None:
        super().__init__(master, width=lebar, height=26, bg=theme.PANEL, highlightthickness=0, **kw)
        self.lebar = lebar
        self.set(0.0, "Rendah")

    def set(self, nilai: float, tingkat: str) -> None:
        self.delete("all")
        aktif = {"Rendah": 1, "Sedang": 2, "Tinggi": 3}.get(tingkat, 0)
        w = (self.lebar - 8) / 3
        for i in range(3):
            warna = self.WARNA[i] if i < aktif else theme.PANEL_ALT
            self.create_rectangle(i * (w + 4), 4, i * (w + 4) + w, 22, fill=warna,
                                  outline=theme.LINE if i >= aktif else "", width=1)
        # penunjuk kecil
        px = max(4, min(self.lebar - 4, nilai * self.lebar))
        self.create_polygon(px - 5, 0, px + 5, 0, px, 7, fill=theme.TEXT, outline="")


# ---------------------------------------------------------------- tabel (ttk, bergaya)
_gaya_terpasang = False


def _pasang_gaya_tabel() -> None:
    global _gaya_terpasang
    if _gaya_terpasang:
        return
    gaya = ttk.Style()
    gaya.theme_use("clam")
    f = theme.font(10)
    gaya.configure("Lele.Treeview", background=theme.WHITE, fieldbackground=theme.WHITE,
                   foreground=theme.TEXT, rowheight=28, borderwidth=0, font=f)
    gaya.configure("Lele.Treeview.Heading", background=theme.SAGE_LIGHT, foreground=theme.SAGE_DEEP,
                   relief="flat", font=theme.font(10, True), padding=(6, 6))
    gaya.map("Lele.Treeview", background=[("selected", theme.SAGE)],
             foreground=[("selected", theme.WHITE)])
    gaya.map("Lele.Treeview.Heading", background=[("active", theme.SAGE_LIGHT)])
    _gaya_terpasang = True


class Tabel(ctk.CTkFrame):
    def __init__(self, master, kolom: list[tuple[str, int, str]], tinggi: int = 8, **kw) -> None:
        super().__init__(master, fg_color=theme.WHITE, border_color=theme.LINE,
                         border_width=1, corner_radius=6, **kw)
        _pasang_gaya_tabel()
        self.tree = ttk.Treeview(self, columns=[k[0] for k in kolom], show="headings",
                                 height=tinggi, style="Lele.Treeview", selectmode="browse")
        for nama, lebar, rata in kolom:
            self.tree.heading(nama, text=nama)
            self.tree.column(nama, width=lebar, anchor=rata, stretch=(rata == "w"))
        sb = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="both", expand=True, padx=(2, 0), pady=2)
        sb.pack(side="right", fill="y", pady=2)
        self.tree.tag_configure("korban", foreground=theme.DANGER)
        self.tree.tag_configure("sortir", foreground=theme.BROWN_DARK)
        self.tree.tag_configure("terbaik", background=theme.SAGE_LIGHT)

    def isi(self, baris: list[tuple], tag_baris: list[tuple] | None = None) -> None:
        self.tree.delete(*self.tree.get_children())
        for i, b in enumerate(baris):
            self.tree.insert("", "end", iid=str(i), values=b,
                             tags=tag_baris[i] if tag_baris else ())


# ---------------------------------------------------------------- notifikasi
class Notifikasi(ctk.CTkFrame):
    """Pesan singkat yang muncul di pojok kanan bawah lalu hilang sendiri."""
    GAYA = {
        "info": (theme.SAGE_LIGHT, theme.SAGE_DEEP, theme.SAGE),
        "sukses": (theme.SAGE_LIGHT, theme.SAGE_DEEP, theme.SAGE_DARK),
        "peringatan": (theme.WARN_LIGHT, theme.BROWN_DARK, theme.AMBER),
        "galat": (theme.DANGER_LIGHT, "#7A2D1E", theme.DANGER),
    }

    def __init__(self, master) -> None:
        super().__init__(master, corner_radius=8, border_width=2)
        self._teks = ctk.CTkLabel(self, text="", font=theme.font(12, True), wraplength=420,
                                  justify="left")
        self._teks.pack(padx=16, pady=12)
        self._after: str | None = None

    def tampil(self, pesan: str, jenis: str = "info", detik: float = 4.5) -> None:
        latar, teks, garis = self.GAYA[jenis]
        self.configure(fg_color=latar, border_color=garis)
        self._teks.configure(text=pesan, text_color=teks)
        self.place(relx=1.0, rely=1.0, x=-24, y=-24, anchor="se")
        self.lift()
        if self._after:
            self.after_cancel(self._after)
        self._after = self.after(int(detik * 1000), self.place_forget)


def kotak_galat(master) -> ctk.CTkFrame:
    """Kotak merah di dalam form untuk menampilkan pesan validasi."""
    f = ctk.CTkFrame(master, fg_color=theme.DANGER_LIGHT, border_color=theme.DANGER,
                     border_width=2, corner_radius=6)
    f.teks = ctk.CTkLabel(f, text="", font=theme.font(12, True), text_color="#7A2D1E",
                          wraplength=420, justify="left", anchor="w")
    f.teks.pack(padx=12, pady=8, fill="x")
    return f
