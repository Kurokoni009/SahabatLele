"""Jendela utama SahabatLele: navigasi, state bersama, dan perakitan halaman.

Struktur:
  AplikasiGUI  -> jendela + sidebar + pengatur halaman
  AppState     -> data bersama antarhalaman (konfigurasi, sesi, hasil, penyimpanan)
Logika simulasi TIDAK ada di sini: lihat ui/controller.py dan engine/simulator.py.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import customtkinter as ctk

from ui import sprites, theme
from ui.controller import HasilSimulasi, KonfigurasiSimulasi, PenyimpananHasil
from ui.halaman_dashboard import HalamanDashboard
from ui.halaman_hasil import HalamanHasil
from ui.halaman_konfigurasi import HalamanKonfigurasi
from ui.halaman_perbandingan import HalamanPerbandingan
from ui.halaman_riwayat import HalamanRiwayat
from ui.halaman_simulasi import HalamanSimulasi
from ui.widgets import Notifikasi, label, label_ikan

MENU = [
    ("dashboard", "Dashboard", HalamanDashboard),
    ("konfigurasi", "Kolam dan Bibit", HalamanKonfigurasi),
    ("simulasi", "Simulasi Kolam", HalamanSimulasi),
    ("hasil", "Hasil Simulasi", HalamanHasil),
    ("perbandingan", "Bandingkan Strategi", HalamanPerbandingan),
    ("riwayat", "Riwayat", HalamanRiwayat),
]


@dataclass
class AppState:
    penyimpanan: PenyimpananHasil
    cfg: KonfigurasiSimulasi = field(default_factory=KonfigurasiSimulasi)
    hasil_terakhir: HasilSimulasi | None = None
    _terbaru: HasilSimulasi | None = None
    _terbaru_dimuat: bool = False

    def simulasi_tersimpan_terbaru(self) -> HasilSimulasi | None:
        """Simulasi paling baru dari penyimpanan (dipakai dashboard saat aplikasi baru dibuka)."""
        if not self._terbaru_dimuat:
            daftar = self.penyimpanan.daftar()
            self._terbaru = daftar[0] if daftar else None
            self._terbaru_dimuat = True
        return self._terbaru


class AplikasiGUI(ctk.CTk):
    def __init__(self, folder_data: str = "data_simulasi") -> None:
        super().__init__(fg_color=theme.CREAM)
        ctk.set_appearance_mode("light")
        self.title("SahabatLele: Simulasi Pencegahan Kanibalisme Bibit Lele")
        self.geometry("1320x820")
        self.minsize(1120, 700)
        self.data = AppState(penyimpanan=PenyimpananHasil(folder_data))
        self.halaman_aktif: str | None = None

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self._bangun_sidebar()
        area = ctk.CTkFrame(self, fg_color=theme.CREAM, corner_radius=0)
        area.grid(row=0, column=1, sticky="nsew")
        area.grid_columnconfigure(0, weight=1)
        area.grid_rowconfigure(0, weight=1)
        self.notifikasi = Notifikasi(self)
        self.halaman: dict[str, ctk.CTkFrame] = {}
        for kunci, _, kelas in MENU:
            h = kelas(area, self)
            h.grid(row=0, column=0, sticky="nsew")
            self.halaman[kunci] = h
        self.tampilkan("dashboard")
        self.protocol("WM_DELETE_WINDOW", self._tutup)

    # ------------------------------------------------------------ sidebar
    def _bangun_sidebar(self) -> None:
        sb = ctk.CTkFrame(self, fg_color=theme.PANEL_ALT, corner_radius=0, width=230)
        sb.grid(row=0, column=0, sticky="ns")
        sb.grid_propagate(False)
        logo = ctk.CTkFrame(sb, fg_color="transparent")
        logo.pack(fill="x", padx=18, pady=(22, 2))
        kotak = ctk.CTkFrame(logo, fg_color=theme.WATER, corner_radius=6, width=62, height=46)
        kotak.pack(side="left")
        kotak.pack_propagate(False)
        label_ikan(kotak, "LeleNormal", 46).place(relx=0.5, rely=0.5, anchor="center")
        t = ctk.CTkFrame(logo, fg_color="transparent")
        t.pack(side="left", padx=10)
        label(t, "SahabatLele", 17, True, warna=theme.SAGE_DEEP).pack(anchor="w")
        label(t, "Kolam simulasi", 11, warna=theme.MUTED).pack(anchor="w")
        ctk.CTkFrame(sb, fg_color=theme.LINE, height=2).pack(fill="x", padx=18, pady=(16, 10))
        self.tombol_menu: dict[str, ctk.CTkButton] = {}
        for kunci, nama, _ in MENU:
            b = ctk.CTkButton(sb, text=nama, anchor="w", height=42, corner_radius=6,
                              fg_color="transparent", hover_color=theme.SAGE_LIGHT,
                              text_color=theme.TEXT, font=theme.font(13, True),
                              command=lambda k=kunci: self.tampilkan(k))
            b.pack(fill="x", padx=12, pady=2)
            self.tombol_menu[kunci] = b
        label(sb, "Angka dan gerak ikan berasal dari mesin simulasi, bukan animasi acak.", 10,
              warna=theme.MUTED, wraplength=190).pack(side="bottom", padx=18, pady=16, anchor="w")

    # ------------------------------------------------------------ navigasi
    def tampilkan(self, kunci: str, data: HasilSimulasi | None = None) -> None:
        if self.halaman_aktif and self.halaman_aktif != kunci:
            self.halaman[self.halaman_aktif].on_hide()
        if kunci == "hasil" and data is not None:
            self.halaman["hasil"].tampilkan(data)
        self.halaman[kunci].tkraise()
        self.halaman_aktif = kunci
        for k, b in self.tombol_menu.items():
            aktif = k == kunci
            b.configure(fg_color=theme.SAGE_DARK if aktif else "transparent",
                        text_color=theme.WHITE if aktif else theme.TEXT,
                        hover_color=theme.SAGE_DEEP if aktif else theme.SAGE_LIGHT)
        self.halaman[kunci].on_show()

    def mulai_simulasi(self, otomatis: bool = True) -> None:
        """Buka halaman simulasi dan langsung jalankan dengan konfigurasi saat ini."""
        self.tampilkan("simulasi")
        self.halaman["simulasi"].mulai_otomatis()

    def _tutup(self) -> None:
        for h in self.halaman.values():
            h.on_hide()
        self.destroy()
