from __future__ import annotations

import customtkinter as ctk

from ui import theme
from ui.controller import HasilSimulasi, KATEGORI
from ui.halaman import Halaman
from ui.pond_view import PondView
from ui.widgets import KartuStat, kartu, label, label_ikan, petunjuk, tombol


class HalamanDashboard(Halaman):
    def __init__(self, master, app) -> None:
        super().__init__(master, app, "Halo, Sobat Lele!",
                         "SahabatLele adalah kolam virtual untuk mencoba strategi budidaya "
                         "sebelum dipraktikkan di kolam sungguhan.")
        b = self.badan
        b.grid_columnconfigure(0, weight=3)
        b.grid_columnconfigure(1, weight=2, minsize=330)

        hero = kartu(b)
        hero.grid(row=0, column=0, sticky="nsew", padx=(10, 8), pady=(6, 8))
        self.keterangan_kolam = label(hero, "", 12, True)
        self.keterangan_kolam.pack(fill="x", padx=14, pady=(10, 4))
        pembungkus = ctk.CTkFrame(hero, fg_color="transparent", width=1, height=330)
        pembungkus.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        pembungkus.pack_propagate(False)
        self.kolam = PondView(pembungkus)
        self.kolam.pack(fill="both", expand=True)

        kanan = ctk.CTkFrame(b, fg_color="transparent")
        kanan.grid(row=0, column=1, sticky="nsew", padx=(0, 10), pady=(6, 8))
        mulai = kartu(kanan)
        mulai.pack(fill="x")
        label(mulai, "Siap mencoba?", 15, True).pack(fill="x", padx=16, pady=(14, 2))
        petunjuk(mulai, "Atur kolam dan bibit dulu, atau langsung jalankan dengan pengaturan "
                        "yang sedang dipakai.", 290).pack(fill="x", padx=16)
        tombol(mulai, "Mulai Simulasi", lambda: app.mulai_simulasi(), "utama", 260, 42
               ).pack(padx=16, pady=(12, 6), anchor="w")
        tombol(mulai, "Atur Kolam dan Bibit", lambda: app.tampilkan("konfigurasi"), "sekunder",
               260, 36).pack(padx=16, pady=(0, 14), anchor="w")

        self.kartu_terakhir = kartu(kanan)
        self.kartu_terakhir.pack(fill="both", expand=True, pady=(8, 0))
        label(self.kartu_terakhir, "Simulasi terakhir", 15, True).pack(fill="x", padx=16, pady=(14, 4))
        self.isi_terakhir = ctk.CTkFrame(self.kartu_terakhir, fg_color="transparent")
        self.isi_terakhir.pack(fill="both", expand=True, padx=16, pady=(0, 12))

        baris = ctk.CTkFrame(b, fg_color="transparent")
        baris.grid(row=1, column=0, columnspan=2, sticky="ew", padx=10, pady=(0, 8))
        for i in range(5):
            baris.grid_columnconfigure(i, weight=1, uniform="stat")
        self.stat_total = KartuStat(baris, "Total hidup akhir", warna=theme.SAGE_DARK)
        self.stat_kat = {k: KartuStat(baris, theme.NAMA_KATEGORI[k], warna=theme.WARNA_KATEGORI[k],
                                      kategori=k) for k in KATEGORI}
        self.stat_survival = KartuStat(baris, "Survival rate", warna=theme.WATER_DARK)
        semua = [self.stat_total, *self.stat_kat.values(), self.stat_survival]
        for i, k in enumerate(semua):
            k.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 6, 0))

        kenal = kartu(b)
        kenal.grid(row=2, column=0, columnspan=2, sticky="ew", padx=10, pady=(0, 14))
        label(kenal, "Kenali tiga ukuran bibit lele", 15, True).pack(fill="x", padx=16, pady=(14, 0))
        petunjuk(kenal, "Rasio ukuran predator/mangsa ≥ 1,40x dalam satu kolam memicu kanibalisme. "
                        "Ikan besar memangsa ikan kecil, terutama saat pakan defisit.", 900
                 ).pack(fill="x", padx=16, pady=(0, 6))
        deret = ctk.CTkFrame(kenal, fg_color="transparent")
        deret.pack(fill="x", padx=10, pady=(0, 14))
        self.label_ukuran: dict[str, ctk.CTkLabel] = {}
        for i, k in enumerate(KATEGORI):
            deret.grid_columnconfigure(i, weight=1, uniform="kenal")
            sel = ctk.CTkFrame(deret, fg_color=theme.PANEL_ALT, corner_radius=8)
            sel.grid(row=0, column=i, sticky="nsew", padx=6)
            lebar = {"LeleBongsor": 150, "LeleNormal": 110, "LeleKuntet": 66}[k]
            ctk.CTkFrame(sel, fg_color="transparent", width=1, height=10).pack()
            area = ctk.CTkFrame(sel, fg_color=theme.WATER, corner_radius=6, height=84)
            area.pack(fill="x", padx=12)
            area.pack_propagate(False)
            label_ikan(area, k, lebar).place(relx=0.5, rely=0.5, anchor="center")
            label(sel, theme.NAMA_KATEGORI[k], 14, True).pack(fill="x", padx=14, pady=(8, 0))
            self.label_ukuran[k] = label(sel, "", 11, True, warna=theme.SAGE_DARK)
            self.label_ukuran[k].pack(fill="x", padx=14)
            petunjuk(sel, theme.KETERANGAN_KATEGORI[k], 250).pack(fill="x", padx=14, pady=(2, 12))

    def on_show(self) -> None:
        self.perbarui()
        self.kolam.start()

    def on_hide(self) -> None:
        self.kolam.stop()

    def perbarui(self) -> None:
        cfg = self.app.data.cfg
        hasil = self.app.data.hasil_terakhir
        for k in KATEGORI:
            self.label_ukuran[k].configure(
                text=f"Ukuran awal pada pengaturan: {cfg.ukuran_per_kategori()[k]:g} cm")
        if hasil is None:
            hasil = self.app.data.simulasi_tersimpan_terbaru()
        if hasil is None:
            awal = cfg.jumlah_per_kategori()
            self.kolam.atur_kolam(cfg.jenis_kolam)
            self.kolam.mulai_sesi(awal, cfg.ukuran_per_kategori())
            self.keterangan_kolam.configure(
                text=f"Kolam dari pengaturan saat ini: {cfg.jenis_kolam}, {cfg.jumlah_bibit} bibit "
                     f"(belum disimulasikan)")
            self.stat_total.set("–", "Belum ada simulasi")
            for k in KATEGORI:
                self.stat_kat[k].set("–", f"awal: {awal[k]} ekor")
            self.stat_survival.set("–", "Jalankan simulasi dulu")
            self._isi_terakhir(None)
            return
        self._tampilkan_hasil(hasil)

    def _tampilkan_hasil(self, h: HasilSimulasi) -> None:
        jenis = (h.konfigurasi or {}).get("jenis_kolam", self.app.data.cfg.jenis_kolam)
        akhir = h.jumlah_akhir_kategori()
        awal = h.jumlah_awal_kategori() or {}
        det = h.riwayat[-1]["detail_kategori"] if h.riwayat else {}
        ukuran = {
            k: det.get(k, {}).get("ukuran_rata2_cm", det.get(k, {}).get("ukuran_rata2", 1.0))
            for k in KATEGORI
        }
        ukuran_awal = h.ringkasan.get("ukuran_awal_kategori") or ukuran
        self.kolam.atur_kolam(jenis if jenis in ("Terpal", "Beton", "Tanah") else "Terpal")
        self.kolam.mulai_sesi(akhir, ukuran, ukuran_awal)
        self.keterangan_kolam.configure(text=f"Kolam pada akhir simulasi «{h.nama}»")
        sub_total = (f"kolam {h.populasi_akhir_kolam} + sortir {h.populasi_tersortir}"
                     if h.populasi_tersortir > 0 else f"dari {h.populasi_awal} ekor di awal")
        self.stat_total.set(f"{h.populasi_akhir} ekor", sub_total)
        for k in KATEGORI:
            sub = f"dari {awal[k]} ekor" if k in awal else ""
            if k == "LeleBongsor" and h.populasi_tersortir > 0:
                sub += f" (+{h.populasi_tersortir} sortir)"
            self.stat_kat[k].set(f"{akhir[k]} ekor", sub.strip())
        self.stat_survival.set(f"{h.survival:.1f}%".replace(".", ","), "bibit yang bertahan")
        self._isi_terakhir(h)

    def _isi_terakhir(self, h: HasilSimulasi | None) -> None:
        for w in self.isi_terakhir.winfo_children():
            w.destroy()
        if h is None:
            petunjuk(self.isi_terakhir, "Belum ada simulasi. Setelah simulasi pertama selesai, "
                                        "ringkasannya akan muncul di sini.", 290).pack(fill="x")
            return
        label(self.isi_terakhir, h.nama, 13, True).pack(fill="x")
        petunjuk(self.isi_terakhir, h.ringkasan.get("strategi_ringkas", h.ringkasan.get("strategi", "")),
                 290).pack(fill="x", pady=(0, 6))
        baris = [
            ("Durasi", f"{h.ringkasan.get('hari_terjalankan', len(h.riwayat))} hari"),
            ("Populasi", f"{h.populasi_awal} → {h.populasi_akhir} ekor"),
            ("Dimangsa", f"{h.total_kanibal} ekor"),
            ("FCR", f"{h.fcr:.2f}".replace(".", ",") if h.fcr > 0 else "–"),
            ("Waktu", h.dibuat_pada.replace("T", " ")[:16]),
        ]
        for nama, nilai in baris:
            f = ctk.CTkFrame(self.isi_terakhir, fg_color="transparent")
            f.pack(fill="x", pady=1)
            label(f, nama, 11, warna=theme.MUTED, width=80).pack(side="left")
            label(f, nilai, 12, True).pack(side="left")
        tombol(self.isi_terakhir, "Lihat Hasil Lengkap",
               lambda: self.app.tampilkan("hasil", h), "sekunder", 200, 32).pack(anchor="w", pady=(10, 0))
