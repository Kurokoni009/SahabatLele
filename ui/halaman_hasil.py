from __future__ import annotations

from tkinter import filedialog

import customtkinter as ctk

from models.exceptions import InputTidakValidError
from ui import charts, theme
from ui.controller import HasilSimulasi, KATEGORI
from ui.halaman import Halaman
from ui.widgets import GaugeSurvival, KartuStat, Tabel, chip, kartu, label, petunjuk, tombol


def ringkasan_bahasa_awam(h: HasilSimulasi) -> str:
    awal, akhir = h.jumlah_awal_kategori(), h.jumlah_akhir_kategori()
    hari = h.ringkasan.get("hari_terjalankan", len(h.riwayat))
    teks = (f"Dari {h.populasi_awal} bibit, {h.populasi_akhir} ekor bertahan setelah {hari} hari "
            f"(survival rate {h.survival:.1f}%). ")
    if h.populasi_tersortir > 0:
        teks += (f"Sebanyak {h.populasi_tersortir} ekor Lele Bongsor dipisah ke petak pembesaran "
                 f"dan {h.populasi_akhir_kolam} ekor berada di kolam utama. ")
    if h.fcr > 0:
        teks += f"Total pakan {h.total_pakan_kg:.2f} kg dengan FCR {h.fcr:.2f}. "
    if h.total_kanibal == 0:
        return teks + "Tidak ada ikan yang dimangsa. Kondisi kolam aman."
    teks += f"Sebanyak {h.total_kanibal} ekor hilang akibat kanibalisme"
    if awal:
        rugi = {
            k: awal.get(k, 0) - akhir.get(k, 0) - (h.populasi_tersortir if k == "LeleBongsor" else 0)
            for k in KATEGORI
        }
        paling = max(rugi, key=rugi.get)
        if rugi[paling] > 0:
            teks += (f", paling banyak dari {theme.NAMA_KATEGORI[paling]} "
                     f"(berkurang {rugi[paling]} ekor)")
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
        self.s_awal = KartuStat(kanan, "Populasi awal", warna=theme.BROWN)
        self.s_akhir = KartuStat(kanan, "Total hidup akhir", warna=theme.SAGE_DARK)
        self.s_hilang = KartuStat(kanan, "Korban kanibalisme", warna=theme.DANGER)
        self.s_fcr = KartuStat(kanan, "FCR (Konversi Pakan)", warna=theme.WATER_DARK)
        for i, s in enumerate((self.s_awal, self.s_akhir, self.s_hilang, self.s_fcr)):
            s.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 6, 0))
        sm = kartu(kanan)
        sm.grid(row=1, column=0, columnspan=4, sticky="nsew", pady=(8, 0))
        label(sm, "Ringkasan", 13, True).pack(padx=16, pady=(12, 2), anchor="w")
        self.teks_ringkasan = label(sm, "", 12, wraplength=620)
        self.teks_ringkasan.pack(padx=16, pady=(0, 14), anchor="w", fill="x")
        kanan.grid_rowconfigure(1, weight=1)

        gp = kartu(isi)
        gp.grid(row=3, column=0, sticky="nsew", padx=(10, 4), pady=(0, 8))
        label(gp, "Perkembangan populasi harian (kolam utama)", 13, True).pack(padx=16, pady=(12, 0), anchor="w")
        self.fig1, (self.ax1,), self.kv1 = charts.buat_kanvas(gp, 5.6, 3.3)
        self.kv1.get_tk_widget().pack(fill="both", expand=True, padx=8, pady=(0, 8))
        gb = kartu(isi)
        gb.grid(row=3, column=1, sticky="nsew", padx=(4, 0), pady=(0, 8))
        label(gb, "Jumlah tiap kategori di kolam: awal dan akhir", 13, True).pack(padx=16, pady=(12, 0), anchor="w")
        self.fig2, (self.ax2,), self.kv2 = charts.buat_kanvas(gb, 4.6, 3.3)
        self.kv2.get_tk_widget().pack(fill="both", expand=True, padx=8, pady=(0, 8))

        lg = kartu(isi)
        lg.grid(row=4, column=0, columnspan=2, sticky="nsew", padx=10, pady=(0, 8))
        label(lg, "Log aktivitas harian", 13, True).pack(padx=16, pady=(12, 4), anchor="w")
        self.tabel = Tabel(lg, [("Hari", 55, "center"), ("Kolam", 75, "center"),
                                ("Tersortir", 80, "center"), ("Bongsor", 75, "center"),
                                ("Normal", 75, "center"), ("Kuntet", 75, "center"),
                                ("Dimangsa", 80, "center"), ("Pakan", 85, "center"),
                                ("Catatan strategi", 360, "w")], tinggi=9)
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
        hari = h.ringkasan.get("hari_terjalankan", len(h.riwayat))
        self.s_awal.set(f"{h.populasi_awal} ekor", "bibit yang ditebar")
        sub_akhir = (f"kolam {h.populasi_akhir_kolam} + sortir {h.populasi_tersortir}"
                     if h.populasi_tersortir > 0 else f"setelah {hari} hari")
        self.s_akhir.set(f"{h.populasi_akhir} ekor", sub_akhir)
        persen = h.total_kanibal / h.populasi_awal * 100 if h.populasi_awal else 0
        self.s_hilang.set(f"{h.total_kanibal} ekor", f"{persen:.1f}% dari populasi awal".replace(".", ","))
        if h.fcr > 0:
            self.s_fcr.set(f"{h.fcr:.2f}".replace(".", ","),
                           f"pakan {h.total_pakan_kg:.2f} kg".replace(".", ","))
        else:
            self.s_fcr.set("–", "belum dihitung")
        self.teks_ringkasan.configure(text=ringkasan_bahasa_awam(h))
        hari_x, data = h.deret_populasi()
        charts.gambar_populasi_harian(self.fig1, self.ax1, self.kv1, hari_x, data)
        charts.gambar_awal_akhir(self.fig2, self.ax2, self.kv2, h.jumlah_awal_kategori(),
                                 h.jumlah_akhir_kategori())
        baris, tag = [], []
        for r in h.riwayat:
            d = r["detail_kategori"]
            pop_kolam = r.get("total_populasi_kolam", r.get("total_populasi", 0))
            tersortir = r.get("total_tersortir", 0)
            baris.append((r["hari"], pop_kolam, tersortir,
                          d.get("LeleBongsor", {}).get("jumlah", 0), d.get("LeleNormal", {}).get("jumlah", 0),
                          d.get("LeleKuntet", {}).get("jumlah", 0),
                          r["korban_kanibal"], "Cukup" if r["pakan_cukup"] else "Terbatas",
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
            self.app.notifikasi.tampil(f"Ekspor gagal: {getattr(e, 'pesan', e)}", "galat")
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
