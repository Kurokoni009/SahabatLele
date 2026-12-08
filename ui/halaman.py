"""Kelas dasar halaman: judul + isi (bisa digulir)."""
from __future__ import annotations

import customtkinter as ctk

from ui import theme
from ui.widgets import label


class Halaman(ctk.CTkFrame):
    def __init__(self, master, app, judul: str, subjudul: str, gulir: bool = True) -> None:
        super().__init__(master, fg_color=theme.CREAM, corner_radius=0)
        self.app = app
        kepala = ctk.CTkFrame(self, fg_color="transparent")
        kepala.pack(fill="x", padx=28, pady=(18, 4))
        label(kepala, judul, 24, True).pack(anchor="w")
        label(kepala, subjudul, 12, warna=theme.MUTED).pack(anchor="w")
        if gulir:
            self.badan = ctk.CTkScrollableFrame(self, fg_color=theme.CREAM, corner_radius=0,
                                                scrollbar_button_color=theme.BROWN_LIGHT,
                                                scrollbar_button_hover_color=theme.BROWN)
            self.badan.pack(fill="both", expand=True, padx=(18, 8), pady=(4, 8))
        else:
            self.badan = ctk.CTkFrame(self, fg_color=theme.CREAM, corner_radius=0)
            self.badan.pack(fill="both", expand=True, padx=28, pady=(4, 16))

    def on_show(self) -> None:
        pass

    def on_hide(self) -> None:
        pass
