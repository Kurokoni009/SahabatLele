"""Halaman B: Konfigurasi kolam dan bibit (dengan pratinjau langsung)."""
from __future__ import annotations

import tkinter as tk
from dataclasses import replace

import customtkinter as ctk

from models.exceptions import InputTidakValidError
from models.exceptions import ValueError as GalatDomain
from ui import controller as ctl
from ui import theme
from ui.controller import KATEGORI, KonfigurasiSimulasi
from ui.halaman import Halaman
from ui.pond_view import PondView
from ui.widgets import (chip, dropdown, entry, judul_kartu, kartu, kotak_galat, label,
                        label_ikan, petunjuk, segmen, slider, tombol)

PETUNJUK_KOLAM = {
    "Terpal": "Mudah dipasang dan murah. Cocok untuk skala kecil sampai menengah.",
    "Beton": "Awet dan mudah dibersihkan. Biaya awal paling besar.",
    "Tanah": "Alami dan murah, tetapi sulit dikendalikan dan dibersihkan.",
}


class HalamanKonfigurasi(Halaman):
    def __init__(self, master, app) -> None:
        super().__init__(master, app, "Atur Kolam dan Bibit",
                         "Isi kondisi awal kolam. Pratinjau di kanan langsung berubah mengikuti isianmu.")
        b = self.badan
        b.grid_columnconfigure(0, weight=3)
        b.grid_columnconfigure(1, weight=2, minsize=400)
        self._tertunda: str | None = None
        self._membangun = True

        v = self.v = {}
        v["nama"] = tk.StringVar()
        v["jenis"] = tk.StringVar()
        v["luas"] = tk.StringVar()
        v["bibit"] = tk.StringVar()
        v["pb"] = tk.DoubleVar()
        v["pk"] = tk.DoubleVar()
        v["ub"], v["un"], v["uk"] = tk.StringVar(), tk.StringVar(), tk.StringVar()
        v["porsi"] = tk.DoubleVar()
        v["durasi"] = tk.StringVar()
        v["strategi"] = tk.StringVar()
        v["interval"], v["ambang"], v["transisi"] = tk.StringVar(), tk.StringVar(), tk.StringVar()
        v["sens"] = tk.DoubleVar()

        kiri = ctk.CTkFrame(b, fg_color="transparent")
        kiri.grid(row=0, column=0, sticky="nsew", padx=(10, 8))
        self._bangun_kolam(kiri)
        self._bangun_bibit(kiri)
        self._bangun_pakan(kiri)
        self._bangun_strategi(kiri)
        self._bangun_pratinjau()

        self._memuat(app.data.cfg)
        self._membangun = False
        for var in v.values():
            var.trace_add("write", lambda *a: self._jadwalkan())
        self._pratinjau()

    # ------------------------------------------------------------ bagian form
    def _baris(self, induk, teks: str, widget_fn, hint: str = "", lebar_hint: int = 520):
        f = ctk.CTkFrame(induk, fg_color="transparent")
        f.pack(fill="x", padx=16, pady=(4, 6))
        label(f, teks, 12, True).pack(anchor="w")
        w = widget_fn(f)
        w.pack(anchor="w", pady=(2, 0))
        if hint:
            petunjuk(f, hint, lebar_hint).pack(anchor="w", pady=(2, 0))
        return f

    def _bangun_kolam(self, kiri) -> None:
        k = kartu(kiri)
        k.pack(fill="x", pady=(6, 8))
        judul_kartu(k, "1", "Kolam").pack(anchor="w", padx=16, pady=(14, 4))
        self._baris(k, "Nama skenario", lambda f: entry(f, self.v["nama"], 260),
                    "Nama bebas supaya mudah dikenali di riwayat dan perbandingan.")
        self._baris(k, "Jenis kolam", lambda f: segmen(f, ["Terpal", "Beton", "Tanah"], self.v["jenis"],
                                                        lambda _: self._info_kolam(), 300))
        self.info_kolam = petunjuk(k, "", 520)
        self.info_kolam.pack(anchor="w", padx=16)
        f = self._baris(k, "Luas kolam (m²)", lambda f: entry(f, self.v["luas"], 110),
                        "Menentukan daya tampung. Aplikasi memakai asumsi "
                        f"{ctl.DAYA_TAMPUNG_PER_M2} ekor bibit per m².")
        self.info_tampung = chip(f, "", theme.SAGE_LIGHT, theme.SAGE_DEEP)
        self.info_tampung.pack(anchor="w", pady=(0, 10))

    def _bangun_bibit(self, kiri) -> None:
        k = kartu(kiri)
        k.pack(fill="x", pady=(0, 8))
        judul_kartu(k, "2", "Bibit Lele").pack(anchor="w", padx=16, pady=(14, 4))
        self._baris(k, "Jumlah bibit awal (ekor)", lambda f: entry(f, self.v["bibit"], 110),
                    "Total semua ukuran yang ditebar di hari pertama.")
        self._baris(k, "Porsi Lele Bongsor", lambda f: self._slider_persen(f, "pb"),
                    "Bibit yang paling besar. Biasanya jumlahnya paling sedikit.")
        self._baris(k, "Porsi Lele Kuntet", lambda f: self._slider_persen(f, "pk"),
                    "Bibit yang paling kecil. Paling rentan dimangsa.")
        # ringkasan distribusi
        self.kotak_dist = ctk.CTkFrame(k, fg_color=theme.PANEL_ALT, corner_radius=6)
        self.kotak_dist.pack(fill="x", padx=16, pady=(2, 8))
        self.label_dist: dict[str, ctk.CTkLabel] = {}
        for i, kat in enumerate(KATEGORI):
            self.kotak_dist.grid_columnconfigure(i, weight=1, uniform="dist")
            sel = ctk.CTkFrame(self.kotak_dist, fg_color="transparent")
            sel.grid(row=0, column=i, pady=8)
            label_ikan(sel, kat, {"LeleBongsor": 64, "LeleNormal": 48, "LeleKuntet": 30}[kat]).pack()
            self.label_dist[kat] = label(sel, "", 12, True, anchor="center", justify="center")
            self.label_dist[kat].pack()
        petunjuk(k, "Lele Normal otomatis mengisi sisanya.", 520).pack(anchor="w", padx=16)
        # ukuran awal
        label(k, "Ukuran rata-rata awal (cm)", 12, True).pack(anchor="w", padx=16, pady=(10, 2))
        baris = ctk.CTkFrame(k, fg_color="transparent")
        baris.pack(anchor="w", padx=16)
        for kat, kunci in zip(KATEGORI, ("ub", "un", "uk")):
            sel = ctk.CTkFrame(baris, fg_color="transparent")
            sel.pack(side="left", padx=(0, 16))
            label(sel, theme.NAMA_KATEGORI[kat].replace("Lele ", ""), 11, warna=theme.MUTED).pack(anchor="w")
            entry(sel, self.v[kunci], 90).pack(anchor="w")
        petunjuk(k, f"Rentang {ctl.UKURAN_MIN:g}–{ctl.UKURAN_MAKS:g} cm. Urutan harus Bongsor ≥ Normal ≥ Kuntet. "
                    "Makin besar selisihnya, makin tinggi risiko kanibalisme.", 520
                 ).pack(anchor="w", padx=16, pady=(4, 14))

    def _slider_persen(self, f, kunci: str):
        w = ctk.CTkFrame(f, fg_color="transparent")
        slider(w, 0, 80, self.v[kunci], 80, lebar=280).pack(side="left")
        lb = label(w, "", 12, True, width=50)
        lb.pack(side="left", padx=(10, 0))
        setattr(self, f"lb_{kunci}", lb)
        return w

    def _bangun_pakan(self, kiri) -> None:
        k = kartu(kiri)
        k.pack(fill="x", pady=(0, 8))
        judul_kartu(k, "3", "Pakan dan Waktu").pack(anchor="w", padx=16, pady=(14, 4))
        f = self._baris(k, "Porsi pakan harian (% bobot ikan)",
                        lambda f: self._slider_porsi(f),
                        f"Jumlah pakan per hari dibanding berat ikan. Mulai {ctl.AMBANG_PAKAN_CUKUP:g}% "
                        "dianggap cukup. Di bawah itu ikan lapar dan lebih agresif.")
        self.chip_pakan = chip(f, "", theme.SAGE_LIGHT, theme.SAGE_DEEP)
        self.chip_pakan.pack(anchor="w", pady=(6, 0))
        self._baris(k, "Durasi simulasi (hari)", lambda f: entry(f, self.v["durasi"], 110),
                    f"1–{ctl.DURASI_MAKS} hari. Masa pendederan biasanya sekitar 21–30 hari.")
        ctk.CTkFrame(k, fg_color="transparent", width=1, height=6).pack()

    def _slider_porsi(self, f):
        w = ctk.CTkFrame(f, fg_color="transparent")
        slider(w, 0.5, 8.0, self.v["porsi"], 75, lebar=280).pack(side="left")
        self.lb_porsi = label(w, "", 12, True, width=60)
        self.lb_porsi.pack(side="left", padx=(10, 0))
        return w

    def _bangun_strategi(self, kiri) -> None:
        k = kartu(kiri)
        k.pack(fill="x", pady=(0, 14))
        judul_kartu(k, "4", "Strategi Pakan dan Sortir").pack(anchor="w", padx=16, pady=(14, 4))
        self._baris(k, "Strategi", lambda f: dropdown(f, ctl.STRATEGI, self.v["strategi"], 240,
                                                      lambda _: self._info_strategi()))
        self.info_strategi = petunjuk(k, "", 520)
        self.info_strategi.pack(anchor="w", padx=16)
        self.param = ctk.CTkFrame(k, fg_color="transparent")
        self.param.pack(fill="x", padx=16, pady=(6, 0))
        self.p_sortir = ctk.CTkFrame(self.param, fg_color="transparent")
        self.p_bertahap = ctk.CTkFrame(self.param, fg_color="transparent")
        for teks, kunci, hint in (("Sortir tiap berapa hari?", "interval", "Contoh: 7 = sortir seminggu sekali."),
                                  ("Ambang selisih ukuran (cm)", "ambang",
                                   "Sortir baru dijalankan jika selisih ikan terbesar dan terkecil melewati angka ini.")):
            self._baris(self.p_sortir, teks, lambda f, kk=kunci: entry(f, self.v[kk], 110), hint, 480)
        self._baris(self.p_bertahap, "Pakan penuh mulai hari ke-", lambda f: entry(f, self.v["transisi"], 110),
                    "Sebelum hari ini, pakan dibatasi sesuai porsi pakan di atas.", 480)
        self._baris(k, "Kerawanan kanibalisme", lambda f: self._slider_sens(f),
                    "Seberapa mudah ikan besar memangsa ikan kecil. Biarkan di tengah jika ragu.")
        ctk.CTkFrame(k, fg_color="transparent", width=1, height=8).pack()

    def _slider_sens(self, f):
        w = ctk.CTkFrame(f, fg_color="transparent")
        slider(w, 0.02, 0.12, self.v["sens"], 10, lebar=280).pack(side="left")
        self.lb_sens = label(w, "", 12, True, width=80)
        self.lb_sens.pack(side="left", padx=(10, 0))
        return w

    # ------------------------------------------------------------ pratinjau
    def _bangun_pratinjau(self) -> None:
        kanan = ctk.CTkFrame(self.badan, fg_color="transparent")
        kanan.grid(row=0, column=1, sticky="nsew", padx=(0, 10))
        p = kartu(kanan)
        p.pack(fill="x", pady=(6, 8))
        label(p, "Pratinjau kolam", 15, True).pack(anchor="w", padx=16, pady=(14, 0))
        petunjuk(p, "Ikon ikan mewakili beberapa ekor. Ukuran sprite mengikuti ukuran awal.", 360
                 ).pack(anchor="w", padx=16, pady=(0, 6))
        wrap = ctk.CTkFrame(p, fg_color="transparent", width=1, height=250)
        wrap.pack(fill="x", padx=12)
        wrap.pack_propagate(False)
        self.kolam = PondView(wrap)
        self.kolam.pack(fill="both", expand=True)
        self.status = label(p, "", 12, True, wraplength=360)
        self.status.pack(fill="x", padx=16, pady=(8, 2))
        self.galat = kotak_galat(p)
        # bar ukuran
        label(p, "Perbandingan ukuran awal", 12, True).pack(anchor="w", padx=16, pady=(8, 2))
        self.bar: dict[str, tuple[ctk.CTkProgressBar, ctk.CTkLabel]] = {}
        for kat in KATEGORI:
            f = ctk.CTkFrame(p, fg_color="transparent")
            f.pack(fill="x", padx=16, pady=1)
            label(f, theme.NAMA_KATEGORI[kat].replace("Lele ", ""), 11, width=60).pack(side="left")
            pb = ctk.CTkProgressBar(f, width=190, height=12, corner_radius=2,
                                    progress_color=theme.WARNA_KATEGORI[kat], fg_color=theme.PANEL_ALT)
            pb.pack(side="left", padx=6)
            lb = label(f, "", 11, True, width=60)
            lb.pack(side="left")
            self.bar[kat] = (pb, lb)
        aksi = ctk.CTkFrame(p, fg_color="transparent")
        aksi.pack(fill="x", padx=16, pady=(14, 14))
        tombol(aksi, "Mulai Simulasi", self._mulai, "utama", 170, 40).pack(side="left")
        tombol(aksi, "Kembalikan Standar", self._standar, "sekunder", 170, 40).pack(side="left", padx=8)

    # ------------------------------------------------------------ baca / tulis
    def _angka(self, kunci: str, field: str, nama: str, bulat: bool = False):
        teks = self.v[kunci].get().strip().replace(",", ".")
        try:
            n = float(teks)
        except ValueError:
            raise InputTidakValidError(f"{nama} harus berupa angka (contoh: 10).", field=field) from None
        if bulat:
            if n != int(n):
                raise InputTidakValidError(f"{nama} harus bilangan bulat.", field=field)
            return int(n)
        return n

    def _baca(self) -> KonfigurasiSimulasi:
        v = self.v
        return KonfigurasiSimulasi(
            nama_skenario=v["nama"].get().strip(), jenis_kolam=v["jenis"].get(),
            luas_m2=self._angka("luas", "luas_m2", "Luas kolam"),
            jumlah_bibit=self._angka("bibit", "jumlah_bibit", "Jumlah bibit", True),
            persen_bongsor=int(round(v["pb"].get())), persen_kuntet=int(round(v["pk"].get())),
            ukuran_bongsor=self._angka("ub", "ukuran", "Ukuran Bongsor"),
            ukuran_normal=self._angka("un", "ukuran", "Ukuran Normal"),
            ukuran_kuntet=self._angka("uk", "ukuran", "Ukuran Kuntet"),
            porsi_pakan_persen=round(v["porsi"].get(), 1),
            durasi_hari=self._angka("durasi", "durasi_hari", "Durasi", True),
            strategi=v["strategi"].get(),
            interval_sortir=self._angka("interval", "interval_sortir", "Interval sortir", True),
            ambang_selisih=self._angka("ambang", "ambang_selisih", "Ambang selisih"),
            hari_transisi=self._angka("transisi", "hari_transisi", "Hari transisi", True),
            sensitivitas=round(v["sens"].get(), 3))

    def _memuat(self, c: KonfigurasiSimulasi) -> None:
        v = self.v
        v["nama"].set(c.nama_skenario); v["jenis"].set(c.jenis_kolam)
        v["luas"].set(f"{c.luas_m2:g}"); v["bibit"].set(str(c.jumlah_bibit))
        v["pb"].set(c.persen_bongsor); v["pk"].set(c.persen_kuntet)
        v["ub"].set(f"{c.ukuran_bongsor:g}"); v["un"].set(f"{c.ukuran_normal:g}")
        v["uk"].set(f"{c.ukuran_kuntet:g}"); v["porsi"].set(c.porsi_pakan_persen)
        v["durasi"].set(str(c.durasi_hari)); v["strategi"].set(c.strategi)
        v["interval"].set(str(c.interval_sortir)); v["ambang"].set(f"{c.ambang_selisih:g}")
        v["transisi"].set(str(c.hari_transisi)); v["sens"].set(c.sensitivitas)

    def _standar(self) -> None:
        nama = self.v["nama"].get()
        self._memuat(replace(KonfigurasiSimulasi(), nama_skenario=nama or "Skenario 1"))
        self.app.notifikasi.tampil("Pengaturan dikembalikan ke nilai standar.", "info")

    # ------------------------------------------------------------ pembaruan
    def _jadwalkan(self) -> None:
        if self._membangun:
            return
        if self._tertunda:
            self.after_cancel(self._tertunda)
        self._tertunda = self.after(120, self._pratinjau)

    def _info_kolam(self) -> None:
        self.info_kolam.configure(text=PETUNJUK_KOLAM.get(self.v["jenis"].get(), ""))

    def _info_strategi(self) -> None:
        s = self.v["strategi"].get()
        self.info_strategi.configure(text=ctl.PENJELASAN_STRATEGI.get(s, ""))
        self.p_sortir.pack_forget()
        self.p_bertahap.pack_forget()
        if s == "Sortir Rutin":
            self.p_sortir.pack(fill="x")
        elif s == "Pakan Bertahap":
            self.p_bertahap.pack(fill="x")

    def _pratinjau(self) -> None:
        self._tertunda = None
        v = self.v
        self._info_kolam()
        self._info_strategi()
        self.lb_pb.configure(text=f"{int(round(v['pb'].get()))}%")
        self.lb_pk.configure(text=f"{int(round(v['pk'].get()))}%")
        porsi = round(v["porsi"].get(), 1)
        self.lb_porsi.configure(text=f"{porsi:g}%")
        cukup = porsi >= ctl.AMBANG_PAKAN_CUKUP
        self.chip_pakan.configure(text="Pakan cukup" if cukup else "Pakan terbatas: risiko naik",
                                  fg_color=theme.SAGE_LIGHT if cukup else theme.WARN_LIGHT,
                                  text_color=theme.SAGE_DEEP if cukup else theme.BROWN_DARK)
        s = v["sens"].get()
        self.lb_sens.configure(text="Rendah" if s < 0.045 else ("Sedang" if s < 0.085 else "Tinggi"))
        try:
            cfg = self._baca()
        except InputTidakValidError as e:
            self._tampil_galat(e)
            return
        # info yang tidak butuh validasi penuh
        self.info_tampung.configure(text=f"Daya tampung: {cfg.kapasitas_maks} ekor")
        try:
            ctl.validasi(cfg)
        except GalatDomain as e:
            self._tampil_galat(e)
            self._perbarui_distribusi(cfg)
            return
        self.galat.pack_forget()
        self.status.configure(text="Pengaturan valid. Siap disimulasikan.", text_color=theme.SAGE_DARK)
        self.app.data.cfg = cfg
        self._perbarui_distribusi(cfg)
        self._perbarui_kolam(cfg)

    def _tampil_galat(self, e) -> None:
        self.status.configure(text="Ada isian yang perlu diperbaiki:", text_color=theme.DANGER)
        self.galat.teks.configure(text=e.pesan)
        self.galat.pack(fill="x", padx=16, pady=(0, 4), after=self.status)

    def _perbarui_distribusi(self, cfg: KonfigurasiSimulasi) -> None:
        n = cfg.jumlah_per_kategori()
        for kat in KATEGORI:
            self.label_dist[kat].configure(
                text=f"{theme.NAMA_KATEGORI[kat].replace('Lele ', '')}\n{max(0, n[kat])} ekor")
        for kat in KATEGORI:
            pb, lb = self.bar[kat]
            u = cfg.ukuran_per_kategori()[kat]
            pb.set(max(0.0, min(1.0, u / ctl.UKURAN_MAKS)))
            lb.configure(text=f"{u:g} cm")

    def _perbarui_kolam(self, cfg: KonfigurasiSimulasi) -> None:
        n, u = cfg.jumlah_per_kategori(), cfg.ukuran_per_kategori()
        import math
        k_baru = max(1, math.ceil(sum(n.values()) / self.kolam.maks_ikon))
        if cfg.jenis_kolam != self.kolam.jenis:
            self.kolam.atur_kolam(cfg.jenis_kolam)
        if self.kolam.ikan and k_baru == self.kolam.k:
            self.kolam.ukuran_awal = dict(u)
            self.kolam.sinkron(n, u)
        else:
            self.kolam.mulai_sesi(n, u)

    # ------------------------------------------------------------ aksi
    def _mulai(self) -> None:
        try:
            cfg = self._baca()
            ctl.validasi(cfg)
        except GalatDomain as e:
            self._tampil_galat(e)
            self.app.notifikasi.tampil(e.pesan, "galat", 6)
            return
        self.app.data.cfg = cfg
        self.app.mulai_simulasi(otomatis=True)

    def on_show(self) -> None:
        self._membangun = True
        if self.app.data.cfg != self._baca_aman():
            self._memuat(self.app.data.cfg)
        self._membangun = False
        self._pratinjau()
        self.kolam.start()

    def _baca_aman(self):
        try:
            return self._baca()
        except GalatDomain:
            return None

    def on_hide(self) -> None:
        self.kolam.stop()
