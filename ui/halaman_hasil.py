from __future__ import annotations

from tkinter import filedialog

import customtkinter as ctk

from models.exceptions import InputTidakValidError
from ui import charts, theme
from ui.controller import HasilSimulasi, KATEGORI, pesan_validasi
from ui.halaman import Halaman
from ui.widgets import GaugeSurvival, KartuStat, Tabel, chip, kartu, label, petunjuk, tombol


def ringkasan_bahasa_awam(h: HasilSimulasi) -> str:
    awal, akhir = h.jumlah_awal_kategori(), h.jumlah_akhir_kategori()
    hari = h.ringkasan.get("hari_terjalankan", len(h.riwayat))
    teks = (f"Dari {h.populasi_awal} bibit, {h.populasi_akhir_kolam} ekor tersisa di kolam dan "
            f"{h.populasi_tersortir} ekor tersortir. Total ikan hidup {h.total_populasi_hidup} "
            f"setelah {hari} hari (survival rate {h.survival:.1f}%). ")
    if h.total_kanibal == 0:
        return teks + "Tidak ada ikan yang dimangsa. Kondisi kolam aman."
    teks += f"Sebanyak {h.total_kanibal} ekor hilang akibat kanibalisme"
    if awal:
        rugi = {k: awal.get(k, 0) - akhir.get(k, 0) for k in KATEGORI}
        rugi["LeleBongsor"] = max(0, rugi["LeleBongsor"] - h.populasi_tersortir)
        paling = max(rugi, key=rugi.get)
        if rugi[paling] > 0:
            teks += (f", paling banyak dari {theme.NAMA_KATEGORI[paling]} "
                     f"({awal[paling]} → {akhir[paling]} ekor)")
    teks += ". "
    hari_puncak = max(h.riwayat, key=lambda x: x["korban_kanibal"]) if h.riwayat else None
    if hari_puncak and hari_puncak["korban_kanibal"] > 0:
        teks += f"Kejadian terbanyak ada di hari ke-{hari_puncak['hari']} ({hari_puncak['korban_kanibal']} ekor)."
    return teks


class HalamanHasil(Halaman):
    def __init__(self, master, app) -> None:
        super().__init__(master, app, "Hasil Simulasi",
                         "Ringkasan akhir, grafik perkembangan populasi, dan catatan setiap hari.")
        self.hasil: HasilSimulasi | None = None
        b = self.badan
        b.grid_columnconfigure(0, weight=1)

        self.kosong = kartu(b)
        label(self.kosong, "Belum ada hasil untuk ditampilkan", 15, True).pack(padx=20, pady=(24, 4), anchor="w")
        petunjuk(self.kosong, "Jalankan simulasi sampai selesai, lalu hasilnya muncul di sini.", 600
                 ).pack(padx=20, anchor="w")
        tombol(self.kosong, "Mulai Simulasi", lambda: app.mulai_simulasi(), "utama", 180, 38
               ).pack(padx=20, pady=(12, 24), anchor="w")

        self.isi = ctk.CTkFrame(b, fg_color="transparent")
        isi = self.isi
        isi.grid_columnconfigure(0, weight=1)
        isi.grid_columnconfigure(1, weight=1)

        self.kepala = label(isi, "", 16, True)
        self.kepala.grid(row=0, column=0, columnspan=2, sticky="ew", padx=10, pady=(4, 0))
        self.sub_kepala = petunjuk(isi, "", 900)
        self.sub_kepala.grid(row=1, column=0, columnspan=2, sticky="ew", padx=10, pady=(0, 6))

        atas = ctk.CTkFrame(isi, fg_color="transparent")
        atas.grid(row=2, column=0, columnspan=2, sticky="ew", padx=10, pady=(0, 8))
        atas.grid_columnconfigure(1, weight=1)
        g = kartu(atas)
        g.grid(row=0, column=0, sticky="ns", padx=(0, 8))
        label(g, "Survival rate", 13, True).pack(padx=16, pady=(12, 0), anchor="w")
        self.gauge = GaugeSurvival(g, 190)
        self.gauge.pack(padx=16, pady=(0, 4))
        self.chip_nilai = chip(g, "", theme.SAGE_LIGHT, theme.SAGE_DEEP)
        self.chip_nilai.pack(pady=(0, 14))
        kanan = ctk.CTkFrame(atas, fg_color="transparent")
        kanan.grid(row=0, column=1, sticky="nsew")
        kanan.grid_columnconfigure((0, 1, 2, 3), weight=1, uniform="s")
        self.statistik = [
            KartuStat(kanan, "Populasi awal", warna=theme.BROWN),
            KartuStat(kanan, "Di kolam", warna=theme.SAGE_DARK),
            KartuStat(kanan, "Tersortir", warna=theme.WATER_DARK),
            KartuStat(kanan, "Total hidup", warna=theme.SAGE),
            KartuStat(kanan, "Hilang karena kanibalisme", warna=theme.DANGER),
            KartuStat(kanan, "FCR", warna=theme.AMBER),
            KartuStat(kanan, "Total pakan", warna=theme.BROWN),
            KartuStat(kanan, "Luas kolam", warna=theme.WATER_DARK),
        ]
        for i, stat in enumerate(self.statistik):
            stat.grid(row=i // 4, column=i % 4, sticky="nsew",
                      padx=(0 if i % 4 == 0 else 6, 0), pady=(0, 6 if i < 4 else 0))
        sm = kartu(kanan)
        sm.grid(row=2, column=0, columnspan=4, sticky="nsew", pady=(8, 0))
        label(sm, "Ringkasan", 13, True).pack(padx=16, pady=(12, 2), anchor="w")
        self.teks_ringkasan = label(sm, "", 12, wraplength=620)
        self.teks_ringkasan.pack(padx=16, pady=(0, 14), anchor="w", fill="x")
        kanan.grid_rowconfigure(1, weight=1)

        gp = kartu(isi)
        gp.grid(row=3, column=0, sticky="nsew", padx=(10, 4), pady=(0, 8))
        label(gp, "Perkembangan populasi harian", 13, True).pack(padx=16, pady=(12, 0), anchor="w")
        self.fig1, (self.ax1,), self.kv1 = charts.buat_kanvas(gp, 5.6, 3.3)
        self.kv1.get_tk_widget().pack(fill="both", expand=True, padx=8, pady=(0, 8))
        gb = kartu(isi)
        gb.grid(row=3, column=1, sticky="nsew", padx=(4, 0), pady=(0, 8))
        label(gb, "Jumlah tiap kategori: awal dan akhir", 13, True).pack(padx=16, pady=(12, 0), anchor="w")
        self.fig2, (self.ax2,), self.kv2 = charts.buat_kanvas(gb, 4.6, 3.3)
        self.kv2.get_tk_widget().pack(fill="both", expand=True, padx=8, pady=(0, 8))

        lg = kartu(isi)
        lg.grid(row=4, column=0, columnspan=2, sticky="nsew", padx=10, pady=(0, 8))
        label(lg, "Log aktivitas harian", 13, True).pack(padx=16, pady=(12, 4), anchor="w")
        self.tabel = Tabel(lg, [("Hari", 55, "center"), ("Di kolam", 75, "center"),
                                ("Tersortir", 75, "center"), ("Total hidup", 80, "center"),
                                ("Bongsor", 80, "center"), ("Normal", 80, "center"),
                                ("Kuntet", 80, "center"), ("Dimangsa", 75, "center"),
                                ("Kepadatan ekor/m²", 110, "center"), ("Pakan (g)", 85, "center"),
                                ("Pakan", 75, "center"), ("Catatan strategi", 350, "w")], tinggi=9)
        self.tabel.pack(fill="x", padx=14, pady=(0, 14))

        aksi = ctk.CTkFrame(isi, fg_color="transparent")
        aksi.grid(row=5, column=0, columnspan=2, sticky="w", padx=10, pady=(0, 16))
        tombol(aksi, "Ekspor CSV", self._ekspor, "utama", 150, 38).pack(side="left")
        tombol(aksi, "Simulasi Lagi", lambda: app.tampilkan("konfigurasi"), "sekunder", 150, 38
               ).pack(side="left", padx=8)

    def on_show(self) -> None:
        if self.hasil is None and self.app.data.hasil_terakhir is not None:
            self.tampilkan(self.app.data.hasil_terakhir)
        self._atur_tampilan()

    def _atur_tampilan(self) -> None:
        if self.hasil is None:
            self.isi.grid_forget()
            self.kosong.grid(row=0, column=0, sticky="ew", padx=10, pady=10)
        else:
            self.kosong.grid_forget()
            self.isi.grid(row=0, column=0, sticky="nsew")

    def tampilkan(self, h: HasilSimulasi) -> None:
        self.hasil = h
        self._atur_tampilan()
        self.kepala.configure(text=h.nama)
        self.sub_kepala.configure(
            text=f"{h.ringkasan.get('strategi_ringkas', h.ringkasan.get('strategi', ''))}  ·  "
                 f"{h.ringkasan.get('jenis_kolam', '')}  ·  {h.dibuat_pada.replace('T', ' ')[:16]}")
        self.gauge.set(h.survival)
        tingkat, latar, tek = (("Sangat baik", theme.SAGE_LIGHT, theme.SAGE_DEEP) if h.survival >= 85 else
                               ("Cukup", theme.WARN_LIGHT, theme.BROWN_DARK) if h.survival >= 70 else
                               ("Perlu diperbaiki", theme.DANGER_LIGHT, "#7A2D1E"))
        self.chip_nilai.configure(text=tingkat, fg_color=latar, text_color=tek)
        persen = h.total_kanibal / h.populasi_awal * 100 if h.populasi_awal else 0
        statistik = (
            (f"{h.populasi_awal} ekor", "bibit yang ditebar"),
            (f"{h.populasi_akhir_kolam} ekor", "tersisa di kolam"),
            (f"{h.populasi_tersortir} ekor", "dipisah dengan aman"),
            (f"{h.total_populasi_hidup} ekor", "kolam + hasil sortir"),
            (f"{h.total_kanibal} ekor", f"{persen:.1f}% dari populasi awal".replace(".", ",")),
            (f"{h.fcr:.2f}", "Feed Conversion Ratio"),
            (f"{h.total_pakan_kg:.3f} kg", "total pakan"),
            (f"{h.luas_m2:g} m²", "luas kolam"),
        )
        for stat, (nilai, sub) in zip(self.statistik, statistik):
            stat.set(nilai, sub)
        self.teks_ringkasan.configure(text=ringkasan_bahasa_awam(h))
        hari_x, data = h.deret_populasi()
        _, total_hidup = h.deret_total_hidup()
        charts.gambar_populasi_harian(
            self.fig1, self.ax1, self.kv1, hari_x, data, total_hidup=total_hidup)
        charts.gambar_awal_akhir(self.fig2, self.ax2, self.kv2, h.jumlah_awal_kategori(),
                                 h.jumlah_akhir_kategori())
        baris, tag = [], []
        for r in h.riwayat:
            d = r["detail_kategori"]
            total_hidup = int(r["total_populasi_kolam"]) + int(r.get("total_tersortir", 0))
            baris.append((r["hari"], r["total_populasi_kolam"], r.get("total_tersortir", 0),
                          total_hidup,
                          d.get("LeleBongsor", {}).get("jumlah", 0), d.get("LeleNormal", {}).get("jumlah", 0),
                          d.get("LeleKuntet", {}).get("jumlah", 0),
                          r["korban_kanibal"], f"{r['kepadatan_ekor_m2']:g}",
                          f"{r['pakan_harian_g']:g}", "Cukup" if r["pakan_cukup"] else "Terbatas",
                          r["catatan_strategi"]))
            tag.append(("korban",) if r["korban_kanibal"] else (("sortir",) if str(r["catatan_strategi"]).startswith("Sortir dijalankan") else ()))
        self.tabel.isi(baris, tag)

    def _ekspor(self) -> None:
        h = self.hasil
        if h is None:
            return
        try:
            sumber = self.app.data.penyimpanan.ekspor_csv(h)
        except (InputTidakValidError, OSError) as e:
            pesan = pesan_validasi(e) if isinstance(e, InputTidakValidError) else str(e)
            self.app.notifikasi.tampil(f"Ekspor gagal: {pesan}", "galat")
            return
        tujuan = filedialog.asksaveasfilename(
            title="Simpan ekspor CSV", defaultextension=".csv", initialfile=sumber.name,
            filetypes=[("CSV", "*.csv")])
        if tujuan:
            import shutil
            try:
                shutil.copyfile(sumber, tujuan)
            except OSError as e:
                self.app.notifikasi.tampil(f"Gagal menyalin berkas: {e}", "galat")
                return
            self.app.notifikasi.tampil(f"CSV disimpan di {tujuan}", "sukses", 6)
        else:
            self.app.notifikasi.tampil(f"CSV tersimpan di {sumber}", "sukses", 6)
