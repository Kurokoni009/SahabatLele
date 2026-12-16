from __future__ import annotations

import math
import tkinter as tk
from dataclasses import replace

import customtkinter as ctk

from models.exceptions import InputTidakValidError
from ui import charts, theme
from ui import controller as ctl
from ui.controller import HasilSimulasi, KonfigurasiSimulasi, SesiSimulasi
from ui.halaman import Halaman
from ui.widgets import Tabel, dropdown, entry, kartu, label, petunjuk, segmen, tombol

DEFAULT = [
    ("A", "Tanpa Intervensi", "Cukup"),
    ("B", "Sortir Rutin", "Cukup"),
    ("C", "Pakan Bertahap", "Terbatas"),
]


class _KartuSkenario(ctk.CTkFrame):
    def __init__(self, master, huruf: str, strategi: str, pakan: str, warna: str) -> None:
        super().__init__(master, fg_color=theme.PANEL, border_color=theme.LINE, border_width=1,
                         corner_radius=8)
        self.huruf = huruf
        self.aktif = tk.BooleanVar(value=True)
        self.strategi = tk.StringVar(value=strategi)
        self.pakan = tk.StringVar(value=pakan)
        self.interval = tk.StringVar(value="14")
        self.ambang = tk.StringVar(value="1.40")
        self.transisi = tk.StringVar(value="10")
        kepala = ctk.CTkFrame(self, fg_color="transparent")
        kepala.pack(fill="x", padx=14, pady=(12, 4))
        ctk.CTkLabel(kepala, text=huruf, width=28, height=28, corner_radius=4, fg_color=warna,
                     text_color=theme.WHITE, font=theme.font(13, True)).pack(side="left")
        label(kepala, f"Skenario {huruf}", 14, True).pack(side="left", padx=8)
        if huruf == "C":
            ctk.CTkSwitch(kepala, text="Ikut", variable=self.aktif, onvalue=True, offvalue=False,
                          progress_color=theme.SAGE, font=theme.font(11), width=60).pack(side="right")
        label(self, "Strategi", 11, warna=theme.MUTED).pack(anchor="w", padx=14)
        dropdown(self, ctl.STRATEGI, self.strategi, 220, lambda _: self._atur()).pack(anchor="w", padx=14, pady=(0, 6))
        label(self, "Pakan", 11, warna=theme.MUTED).pack(anchor="w", padx=14)
        segmen(self, ["Cukup", "Terbatas"], self.pakan, None, 220).pack(anchor="w", padx=14, pady=(0, 6))
        self.param = ctk.CTkFrame(self, fg_color="transparent", width=1, height=1)
        self.param.pack(fill="x", padx=14, pady=(0, 12))
        self.f_sortir = ctk.CTkFrame(self.param, fg_color="transparent")
        label(self.f_sortir, "Sortir tiap (hari)", 11, warna=theme.MUTED).grid(row=0, column=0, sticky="w")
        label(self.f_sortir, "Ambang Rasio Ukuran (x)", 11, warna=theme.MUTED).grid(row=0, column=1, sticky="w", padx=(10, 0))
        entry(self.f_sortir, self.interval, 100).grid(row=1, column=0, sticky="w")
        entry(self.f_sortir, self.ambang, 100).grid(row=1, column=1, sticky="w", padx=(10, 0))
        petunjuk(self.f_sortir, "Panjang terbesar ÷ terkecil; nilainya harus >1,0.", 280).grid(
            row=2, column=0, columnspan=2, sticky="w", pady=(2, 0))
        self.f_bertahap = ctk.CTkFrame(self.param, fg_color="transparent")
        label(self.f_bertahap, "Pakan penuh mulai hari ke-", 11, warna=theme.MUTED).pack(anchor="w")
        entry(self.f_bertahap, self.transisi, 100).pack(anchor="w")
        self._atur()

    def _atur(self) -> None:
        self.f_sortir.pack_forget()
        self.f_bertahap.pack_forget()
        s = self.strategi.get()
        if s == "Sortir Rutin":
            self.f_sortir.pack(anchor="w")
        elif s == "Pakan Bertahap":
            self.f_bertahap.pack(anchor="w")

    def bangun_cfg(self, dasar: KonfigurasiSimulasi) -> KonfigurasiSimulasi:
        def angka(v: tk.StringVar, nama: str, bulat: bool):
            try:
                n = float(v.get().strip().replace(",", "."))
            except ValueError:
                raise ctl.InputTidakValidError(f"Skenario {self.huruf}: {nama} harus berupa angka.", field=nama) from None
            if not math.isfinite(n):
                raise ctl.InputTidakValidError(
                    f"Skenario {self.huruf}: {nama} harus berupa angka yang valid.", field=nama)
            if bulat and n != int(n):
                raise ctl.InputTidakValidError(
                    f"Skenario {self.huruf}: {nama} harus bilangan bulat.", field=nama)
            return int(n) if bulat else n
        return replace(
            dasar, nama_skenario=f"{self.huruf}. {self.strategi.get()}",
            strategi=self.strategi.get(),
            porsi_pakan_persen=ctl.porsi_untuk(self.pakan.get() == "Cukup", dasar.porsi_pakan_persen),
            interval_sortir=angka(self.interval, "interval sortir", True),
            ambang_rasio_ukuran=angka(self.ambang, "ambang rasio ukuran", False),
            hari_transisi=angka(self.transisi, "hari transisi", True))


class HalamanPerbandingan(Halaman):
    def __init__(self, master, app) -> None:
        super().__init__(master, app, "Bandingkan Strategi",
                         "Jalankan beberapa strategi pada kondisi awal yang persis sama, lalu lihat mana yang paling aman.")
        self.hasil: list[HasilSimulasi] = []
        b = self.badan
        b.grid_columnconfigure(0, weight=1)

        self.kartu_dasar = kartu(b)
        self.kartu_dasar.grid(row=0, column=0, sticky="ew", padx=10, pady=(6, 8))
        label(self.kartu_dasar, "Kondisi awal (sama untuk semua skenario)", 14, True).pack(
            padx=16, pady=(12, 2), anchor="w")
        self.teks_dasar = label(self.kartu_dasar, "", 12, wraplength=860)
        self.teks_dasar.pack(padx=16, anchor="w", fill="x")
        tombol(self.kartu_dasar, "Ubah di Pengaturan", lambda: app.tampilkan("konfigurasi"), "sekunder", 190, 32
               ).pack(padx=16, pady=(8, 12), anchor="w")

        baris = ctk.CTkFrame(b, fg_color="transparent")
        baris.grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 8))
        baris.grid_columnconfigure((0, 1, 2), weight=1, uniform="sk")
        self.skenario = []
        for i, (h, s, p) in enumerate(DEFAULT):
            k = _KartuSkenario(baris, h, s, p, charts.WARNA_SKENARIO[i])
            k.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 6, 0))
            self.skenario.append(k)

        aksi = ctk.CTkFrame(b, fg_color="transparent")
        aksi.grid(row=2, column=0, sticky="w", padx=10, pady=(0, 8))
        tombol(aksi, "Jalankan Perbandingan", self._jalankan, "utama", 210, 42).pack(side="left")
        self.btn_simpan = tombol(aksi, "Simpan ke Riwayat", self._simpan, "sekunder", 180, 42)
        self.btn_simpan.pack(side="left", padx=8)
        self.btn_simpan.configure(state="disabled")

        self.hasil_frame = ctk.CTkFrame(b, fg_color="transparent")
        self.hasil_frame.grid(row=3, column=0, sticky="ew")
        self.hasil_frame.grid_columnconfigure((0, 1), weight=1)
        self.kesimpulan = kartu(self.hasil_frame)
        self.kesimpulan.grid(row=0, column=0, columnspan=2, sticky="ew", padx=10, pady=(0, 8))
        self.teks_kesimpulan = label(self.kesimpulan, "", 13, True, wraplength=860)
        self.teks_kesimpulan.pack(padx=16, pady=14, anchor="w", fill="x")
        tb = kartu(self.hasil_frame)
        tb.grid(row=1, column=0, columnspan=2, sticky="ew", padx=10, pady=(0, 8))
        label(tb, "Tabel perbandingan", 13, True).pack(padx=16, pady=(12, 4), anchor="w")
        self.tabel = Tabel(tb, [("Skenario", 125, "w"), ("Strategi pakan", 130, "w"),
                                ("Strategi sortir", 110, "w"), ("Survival", 70, "center"),
                                ("Di kolam", 70, "center"), ("Tersortir", 70, "center"),
                                ("Total hidup", 75, "center"), ("FCR", 55, "center"),
                                ("Pakan kg", 70, "center"), ("Luas m²", 65, "center"),
                                ("Kanibalisme", 80, "center")], tinggi=3)
        self.tabel.pack(fill="x", padx=14, pady=(0, 14))
        g1 = kartu(self.hasil_frame)
        g1.grid(row=2, column=0, sticky="nsew", padx=(10, 4), pady=(0, 8))
        label(g1, "Survival, populasi akhir, dan kanibalisme", 13, True).pack(padx=16, pady=(12, 0), anchor="w")
        self.fig1, self.axes1, self.kv1 = charts.buat_kanvas(g1, 6.2, 3.1, kolom=3)
        self.kv1.get_tk_widget().pack(fill="both", expand=True, padx=8, pady=(0, 8))
        g2 = kartu(self.hasil_frame)
        g2.grid(row=2, column=1, sticky="nsew", padx=(4, 0), pady=(0, 8))
        label(g2, "Perkembangan total populasi", 13, True).pack(padx=16, pady=(12, 0), anchor="w")
        self.fig2, (self.ax2,), self.kv2 = charts.buat_kanvas(g2, 5.0, 3.1)
        self.kv2.get_tk_widget().pack(fill="both", expand=True, padx=8, pady=(0, 8))
        self.hasil_frame.grid_remove()

    def on_show(self) -> None:
        c = self.app.data.cfg
        n = c.jumlah_per_kategori()
        self.teks_dasar.configure(
            text=f"Kolam {c.jenis_kolam} {c.luas_m2:g} m²  ·  {c.jumlah_bibit} bibit "
                 f"(Bongsor {n['LeleBongsor']}, Normal {n['LeleNormal']}, Kuntet {n['LeleKuntet']})  ·  "
                 f"ukuran awal {c.ukuran_bongsor:g}/{c.ukuran_normal:g}/{c.ukuran_kuntet:g} cm  ·  "
                 f"{c.durasi_hari} hari")

    def _jalankan(self) -> None:
        dasar = self.app.data.cfg
        daftar = [s for s in self.skenario if s.huruf != "C" or s.aktif.get()]
        hasil: list[HasilSimulasi] = []
        try:
            for s in daftar:
                sesi = SesiSimulasi(s.bangun_cfg(dasar))
                sesi.jalankan_semua()
                hasil.append(sesi.hasil())
        except InputTidakValidError as e:
            self.app.notifikasi.tampil(ctl.pesan_validasi(e), "galat", 6)
            return
        self.hasil = hasil
        self.btn_simpan.configure(state="normal")
        self.hasil_frame.grid()
        terbaik = max(hasil, key=lambda h: (h.survival, h.total_populasi_hidup))
        seri = [h for h in hasil if h.survival == terbaik.survival]
        if len(seri) > 1:
            self.teks_kesimpulan.configure(text="Hasilnya imbang. Beberapa skenario memiliki survival rate yang sama.")
        else:
            terburuk = min(hasil, key=lambda h: h.survival)
            self.teks_kesimpulan.configure(
                text=f"Terbaik: {terbaik.nama} dengan survival rate {terbaik.survival:.1f}%. "
                     f"Selisihnya {terbaik.survival - terburuk.survival:.1f} poin dari yang terendah "
                     f"({terburuk.nama}).")
        baris, tag = [], []
        for h in hasil:
            c = KonfigurasiSimulasi(**{k: v for k, v in h.konfigurasi.items()
                                       if k in KonfigurasiSimulasi.__dataclass_fields__})
            baris.append((
                h.nama, ctl.label_pakan(c), ctl.label_sortir(c), f"{h.survival:.1f}%",
                h.populasi_akhir_kolam, h.populasi_tersortir, h.total_populasi_hidup,
                f"{h.fcr:.2f}", f"{h.total_pakan_kg:.3f}", f"{h.luas_m2:g}",
                h.total_kanibal))
            tag.append(("terbaik",) if (h is terbaik and len(seri) == 1) else ())
        self.tabel.isi(baris, tag)
        nama = [h.nama.split(".")[0] for h in hasil]
        charts.gambar_batang(self.fig1, self.axes1[0], self.kv1, nama, [round(h.survival, 1) for h in hasil],
                             "Survival rate", "%")
        charts.gambar_batang(self.fig1, self.axes1[1], self.kv1, nama,
                             [h.total_populasi_hidup for h in hasil], "Total ikan hidup")
        charts.gambar_batang(self.fig1, self.axes1[2], self.kv1, nama, [h.total_kanibal for h in hasil],
                             "Kanibalisme", warna=[theme.DANGER] * 3)
        deret = []
        for h in hasil:
            hari, total = h.deret_total_hidup()
            deret.append((h.nama, hari, total))
        charts.gambar_garis_skenario(self.fig2, self.ax2, self.kv2, deret)

    def _simpan(self) -> None:
        try:
            for h in self.hasil:
                self.app.data.penyimpanan.simpan(h)
        except OSError as e:
            self.app.notifikasi.tampil(f"Gagal menyimpan: {e}", "galat")
            return
        self.btn_simpan.configure(state="disabled")
        self.app.notifikasi.tampil(f"{len(self.hasil)} skenario disimpan ke Riwayat.", "sukses")
