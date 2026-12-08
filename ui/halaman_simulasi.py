"""Halaman C: Simulasi kolam. Semua angka dan gerak ikan berasal dari SimulatorEngine."""
from __future__ import annotations

import tkinter as tk

import customtkinter as ctk

from models.exceptions import ValueError as GalatDomain
from ui import controller as ctl
from ui import theme
from ui.controller import KATEGORI, PeristiwaHari, SesiSimulasi, tingkat_risiko
from ui.halaman import Halaman
from ui.pond_view import PondView
from ui.widgets import (MeterRisiko, chip, kartu, label, label_ikan, petunjuk, segmen, tombol)

INTERVAL_HARI_MS = {"1x": 1500, "2x": 750, "4x": 350}
KECEPATAN_RENANG = {"1x": 1.0, "2x": 1.5, "4x": 2.2}
KETERANGAN_RISIKO = {
    "Rendah": "Selisih ukuran kecil atau pakan cukup. Ikan relatif aman.",
    "Sedang": "Selisih ukuran mulai terasa. Pertimbangkan sortir atau tambah pakan.",
    "Tinggi": "Ikan kecil sangat rawan dimangsa. Sortir dan cukupi pakan.",
}


class HalamanSimulasi(Halaman):
    def __init__(self, master, app) -> None:
        super().__init__(master, app, "Simulasi Kolam",
                         "Tonton kolam berjalan hari demi hari. Jumlah dan ukuran ikan mengikuti hitungan mesin simulasi.",
                         gulir=False)
        self.sesi: SesiSimulasi | None = None
        self.berjalan = False
        self._after: str | None = None
        self.kecepatan = tk.StringVar(value="1x")

        b = self.badan
        b.grid_columnconfigure(0, weight=1)
        b.grid_columnconfigure(1, weight=0, minsize=350)
        b.grid_rowconfigure(0, weight=1)

        # ---- kiri: kolam + legenda + riwayat kejadian
        kiri = ctk.CTkFrame(b, fg_color="transparent")
        kiri.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        kiri.grid_rowconfigure(0, weight=1)
        kiri.grid_columnconfigure(0, weight=1)
        kol = kartu(kiri)
        kol.grid(row=0, column=0, sticky="nsew")
        self.info_atas = label(kol, "", 12, True)
        self.info_atas.pack(fill="x", padx=14, pady=(10, 4))
        self.kolam = PondView(kol)
        self.kolam.pack(fill="both", expand=True, padx=10, pady=(0, 8))
        ctk.CTkLabel(kol, text="Garis putus-putus merah menunjukkan ikan besar yang mengincar ikan kecil. "
                               "Tanda ! berarti ada ikan yang dimangsa hari itu.",
                     font=theme.font(11), text_color=theme.MUTED, anchor="w", wraplength=560,
                     justify="left").pack(fill="x", padx=14, pady=(0, 10))
        kej = kartu(kiri)
        kej.grid(row=1, column=0, sticky="ew", pady=(8, 0))
        label(kej, "Catatan kejadian", 12, True).pack(fill="x", padx=14, pady=(8, 2))
        self.catatan = ctk.CTkTextbox(kej, height=92, fg_color=theme.WHITE, text_color=theme.TEXT,
                                      font=theme.font(11), border_width=1, border_color=theme.LINE,
                                      corner_radius=6)
        self.catatan.pack(fill="x", padx=12, pady=(0, 10))
        self.catatan.configure(state="disabled")
        self.catatan.tag_config("kanibal", foreground=theme.DANGER)
        self.catatan.tag_config("sortir", foreground=theme.BROWN_DARK)

        # ---- kanan: panel kendali
        kanan = ctk.CTkScrollableFrame(b, fg_color="transparent", width=330,
                                       scrollbar_button_color=theme.BROWN_LIGHT)
        kanan.grid(row=0, column=1, sticky="nsew")
        self._bangun_kendali(kanan)
        self._bangun_populasi(kanan)
        self._bangun_status(kanan)

    # ------------------------------------------------------------ panel
    def _bangun_kendali(self, p) -> None:
        k = kartu(p)
        k.pack(fill="x", pady=(0, 8))
        atas = ctk.CTkFrame(k, fg_color="transparent")
        atas.pack(fill="x", padx=14, pady=(12, 0))
        self.label_hari = label(atas, "Hari 0 dari 0", 16, True)
        self.label_hari.pack(side="left")
        self.chip_status = chip(atas, "Siap", theme.SAGE_LIGHT, theme.SAGE_DEEP)
        self.chip_status.pack(side="right")
        self.progres = ctk.CTkProgressBar(k, height=12, corner_radius=2, progress_color=theme.SAGE_DARK,
                                          fg_color=theme.SAGE_LIGHT)
        self.progres.pack(fill="x", padx=14, pady=(6, 10))
        self.progres.set(0)
        baris = ctk.CTkFrame(k, fg_color="transparent")
        baris.pack(fill="x", padx=14)
        self.btn_main = tombol(baris, "Mulai", self._klik_main, "utama", 150, 40)
        self.btn_main.pack(side="left")
        self.btn_reset = tombol(baris, "Reset", self.reset, "sekunder", 100, 40)
        self.btn_reset.pack(side="left", padx=8)
        row2 = ctk.CTkFrame(k, fg_color="transparent")
        row2.pack(fill="x", padx=14, pady=(10, 2))
        label(row2, "Kecepatan", 11, warna=theme.MUTED).pack(side="left", padx=(0, 8))
        segmen(row2, ["1x", "2x", "4x"], self.kecepatan, self._ganti_kecepatan, 160).pack(side="left")
        self.btn_hasil = tombol(k, "Lihat Hasil", self._lihat_hasil, "cokelat", 302, 38)
        self.sinyal_cfg = petunjuk(k, "", 300)
        self._penutup = ctk.CTkFrame(k, fg_color="transparent", width=1, height=8)   # selalu terpasang
        self._penutup.pack()

    def _bangun_populasi(self, p) -> None:
        k = kartu(p)
        k.pack(fill="x", pady=(0, 8))
        label(k, "Populasi dan pertumbuhan", 13, True).pack(fill="x", padx=14, pady=(12, 4))
        self.baris_kat: dict[str, dict] = {}
        for kat in KATEGORI:
            f = ctk.CTkFrame(k, fg_color=theme.PANEL_ALT, corner_radius=6)
            f.pack(fill="x", padx=12, pady=3)
            area = ctk.CTkFrame(f, fg_color=theme.WATER, corner_radius=4, width=78, height=42)
            area.pack(side="left", padx=8, pady=8)
            area.pack_propagate(False)
            label_ikan(area, kat, {"LeleBongsor": 66, "LeleNormal": 50, "LeleKuntet": 32}[kat]
                       ).place(relx=0.5, rely=0.5, anchor="center")
            teks = ctk.CTkFrame(f, fg_color="transparent")
            teks.pack(side="left", fill="x", expand=True)
            label(teks, theme.NAMA_KATEGORI[kat], 11, warna=theme.MUTED).pack(fill="x")
            jumlah = label(teks, "0 ekor", 17, True)
            jumlah.pack(fill="x")
            ukuran = label(teks, "", 11, warna=theme.SAGE_DARK)
            ukuran.pack(fill="x")
            self.baris_kat[kat] = {"jumlah": jumlah, "ukuran": ukuran}
        tot = ctk.CTkFrame(k, fg_color="transparent")
        tot.pack(fill="x", padx=14, pady=(6, 12))
        self.label_total = label(tot, "Total 0 ekor", 12, True)
        self.label_total.pack(side="left")
        self.label_sr = label(tot, "", 12, True, warna=theme.SAGE_DARK)
        self.label_sr.pack(side="right")

    def _bangun_status(self, p) -> None:
        k = kartu(p)
        k.pack(fill="x", pady=(0, 8))
        label(k, "Kondisi kolam", 13, True).pack(fill="x", padx=14, pady=(12, 4))
        f = ctk.CTkFrame(k, fg_color="transparent")
        f.pack(fill="x", padx=14)
        label(f, "Pakan", 11, warna=theme.MUTED, width=60).pack(side="left")
        self.chip_pakan = chip(f, "–", theme.PANEL_ALT)
        self.chip_pakan.pack(side="left")
        self.label_kepadatan = label(k, "", 11, warna=theme.MUTED)
        self.label_kepadatan.pack(fill="x", padx=14, pady=(4, 6))
        label(k, "Risiko kanibalisme besok", 11, warna=theme.MUTED).pack(fill="x", padx=14)
        self.meter = MeterRisiko(k, 300)
        self.meter.pack(padx=14, pady=(4, 2), anchor="w")
        self.label_risiko = label(k, "", 12, True)
        self.label_risiko.pack(fill="x", padx=14)
        self.ket_risiko = petunjuk(k, "", 300)
        self.ket_risiko.pack(fill="x", padx=14, pady=(0, 12))

    # ------------------------------------------------------------ siklus hidup halaman
    def on_show(self) -> None:
        cfg = self.app.data.cfg
        if self.sesi is None or (self.sesi.hari == 0 and self.sesi.cfg != cfg):
            self._buat_sesi()
        elif self.sesi.cfg != cfg and not self.sesi.selesai:
            self.sinyal_cfg.configure(text="Pengaturan di halaman Konfigurasi sudah berubah. "
                                           "Tekan Reset untuk memakainya.", text_color=theme.AMBER)
            self.sinyal_cfg.pack(fill="x", padx=14, before=self._penutup)
        if self.sesi is not None and (self.berjalan or self.sesi.hari == 0 or self.sesi.selesai):
            self.kolam.start()

    def on_hide(self) -> None:
        if self.berjalan:
            self._jeda()
        self.kolam.stop()

    # ------------------------------------------------------------ kendali
    def _buat_sesi(self) -> bool:
        self._batalkan_jadwal()
        self.berjalan = False
        try:
            self.sesi = SesiSimulasi(self.app.data.cfg)
        except GalatDomain as e:
            self.sesi = None
            self.app.notifikasi.tampil(f"Pengaturan belum valid: {e.pesan}", "galat", 6)
            self.after(50, lambda: self.app.tampilkan("konfigurasi"))
            return False
        s = self.sesi
        self.kolam.atur_kolam(s.cfg.jenis_kolam)
        self.kolam.mulai_sesi(s.jumlah_sekarang(), s.ukuran_sekarang(), s.ukuran_awal)
        self.kolam.set_kecepatan(KECEPATAN_RENANG[self.kecepatan.get()])
        self.kolam.set_hud(f"HARI 0/{s.durasi}")
        self.info_atas.configure(text=f"{s.cfg.nama_skenario}  ·  {s.cfg.jenis_kolam} {s.cfg.luas_m2:g} m²  ·  "
                                      f"{s.cfg.ringkas_strategi()}")
        self._catatan_kosong()
        self.btn_hasil.pack_forget()
        self.sinyal_cfg.pack_forget()
        self.btn_main.configure(text="Mulai", state="normal")
        self._perbarui_panel(None)
        self._set_status("Siap", theme.SAGE_LIGHT, theme.SAGE_DEEP)
        self.kolam.start()
        return True

    def reset(self) -> None:
        if self._buat_sesi():
            self.app.notifikasi.tampil("Simulasi diulang dari hari pertama.", "info", 2.5)

    def mulai_otomatis(self) -> None:
        """Dipanggil dari Dashboard/Konfigurasi: mulai dari awal dan langsung jalan."""
        if self.sesi is None or self.sesi.hari > 0 or self.sesi.cfg != self.app.data.cfg:
            if not self._buat_sesi():
                return
        if not self.berjalan and not self.sesi.selesai:
            self._jalankan()

    def _klik_main(self) -> None:
        if self.sesi is None and not self._buat_sesi():
            return
        if self.berjalan:
            self._jeda()
        elif self.sesi.selesai:
            self.reset()
        else:
            self._jalankan()

    def _jalankan(self) -> None:
        self.berjalan = True
        self.btn_main.configure(text="Jeda")
        self._set_status("Berjalan", theme.SAGE_LIGHT, theme.SAGE_DEEP)
        self.kolam.start()
        self._after = self.after(250, self._langkah)

    def _jeda(self) -> None:
        self.berjalan = False
        self._batalkan_jadwal()
        self.kolam.stop()                       # animasi ikut berhenti
        self.btn_main.configure(text="Lanjutkan")
        self._set_status("Dijeda", theme.WARN_LIGHT, theme.BROWN_DARK)

    def _batalkan_jadwal(self) -> None:
        if self._after:
            self.after_cancel(self._after)
            self._after = None

    def _ganti_kecepatan(self, nilai: str) -> None:
        self.kolam.set_kecepatan(KECEPATAN_RENANG[nilai])

    def _langkah(self) -> None:
        self._after = None
        if not self.berjalan or self.sesi is None:
            return
        interval = INTERVAL_HARI_MS[self.kecepatan.get()]
        try:
            ev = self.sesi.langkah()
        except GalatDomain as e:
            self._jeda()
            self.app.notifikasi.tampil(e.pesan, "galat")
            return
        self.kolam.terapkan_peristiwa(ev, durasi_tick=int(interval * 0.8 / 33))
        self.kolam.set_hud(f"HARI {ev.hari}/{self.sesi.durasi}")
        self._perbarui_panel(ev)
        self._tulis_catatan(ev)
        if self.sesi.selesai:
            self._selesai()
        else:
            self._after = self.after(interval, self._langkah)

    def _selesai(self) -> None:
        self.berjalan = False
        s = self.sesi
        hasil = s.hasil()
        self.app.data.hasil_terakhir = hasil
        try:
            self.app.data.penyimpanan.simpan(hasil)
            pesan = f"Simulasi selesai. Survival rate {hasil.survival:.1f}% dan hasilnya tersimpan di Riwayat."
            jenis = "sukses"
        except OSError as e:
            pesan = f"Simulasi selesai, tetapi gagal menyimpan riwayat: {e}"
            jenis = "peringatan"
        self.app.notifikasi.tampil(pesan, jenis, 6)
        self.btn_main.configure(text="Ulangi")
        self._set_status("Selesai", theme.SAGE_DARK, theme.WHITE)
        self.btn_hasil.pack(padx=14, pady=(10, 0), before=self._penutup)
        self.kolam.set_kecepatan(1.0)

    def _lihat_hasil(self) -> None:
        self.app.tampilkan("hasil", self.app.data.hasil_terakhir)

    # ------------------------------------------------------------ tampilan
    def _set_status(self, teks: str, latar: str, warna_teks: str) -> None:
        self.chip_status.configure(text=teks, fg_color=latar, text_color=warna_teks)

    def _perbarui_panel(self, ev: PeristiwaHari | None) -> None:
        s = self.sesi
        jumlah, ukuran = (ev.jumlah, ev.ukuran) if ev else (s.jumlah_sekarang(), s.ukuran_sekarang())
        self.label_hari.configure(text=f"Hari {s.hari} dari {s.durasi}")
        self.progres.set(s.hari / s.durasi if s.durasi else 0)
        for kat in KATEGORI:
            sebelum = s.ukuran_awal[kat]
            tambah = ukuran[kat] - sebelum
            self.baris_kat[kat]["jumlah"].configure(
                text=f"{jumlah[kat]} ekor",
                text_color=theme.TEXT if jumlah[kat] > 0 else theme.MUTED)
            self.baris_kat[kat]["ukuran"].configure(
                text=f"Rata-rata {ukuran[kat]:.1f} cm" + (f"  (+{tambah:.1f})" if tambah > 0.05 else ""))
        total = sum(jumlah.values())
        awal = sum(s.jumlah_awal.values())
        self.label_total.configure(text=f"Total {total} dari {awal} ekor")
        sr = total / awal * 100 if awal else 0
        self.label_sr.configure(text=f"Bertahan {sr:.1f}%".replace(".", ","))
        pakan = ev.pakan_cukup if ev else s.cfg.pakan_cukup
        if s.cfg.strategi == "Pakan Bertahap" and not ev:
            pakan = s.engine.strategi.evaluasi_kecukupan_pakan(s.engine.populasi, 1)
        self.chip_pakan.configure(text="Cukup" if pakan else "Terbatas",
                                  fg_color=theme.SAGE_LIGHT if pakan else theme.WARN_LIGHT,
                                  text_color=theme.SAGE_DEEP if pakan else theme.BROWN_DARK)
        self.label_kepadatan.configure(
            text=f"Kepadatan kolam {s.engine.kolam.kepadatan_saat_ini * 100:.0f}% dari daya tampung")
        skor = s.risiko_sekarang() if not s.selesai else 0.0
        tingkat, nilai = tingkat_risiko(skor)
        if s.selesai:
            tingkat, nilai = "Rendah", 0.0
            self.label_risiko.configure(text="Simulasi selesai", text_color=theme.MUTED)
            self.ket_risiko.configure(text="")
            self.meter.set(0.0, "")
            return
        self.meter.set(nilai, tingkat)
        self.label_risiko.configure(
            text=tingkat, text_color={"Rendah": theme.SAGE_DARK, "Sedang": theme.AMBER,
                                      "Tinggi": theme.DANGER}[tingkat])
        self.ket_risiko.configure(text=KETERANGAN_RISIKO[tingkat])

    def _catatan_kosong(self) -> None:
        self.catatan.configure(state="normal")
        self.catatan.delete("1.0", "end")
        self.catatan.insert("end", "Tekan Mulai untuk menjalankan simulasi.\n")
        self.catatan.configure(state="disabled")

    def _tulis_catatan(self, ev: PeristiwaHari) -> None:
        self.catatan.configure(state="normal")
        if ev.hari == 1:
            self.catatan.delete("1.0", "end")
        baris = f"Hari {ev.hari}: "
        tag = ()
        if ev.korban:
            nama = theme.NAMA_KATEGORI.get(ev.kategori_korban or "", "ikan")
            baris += f"{ev.korban} ekor {nama} dimangsa. "
            tag = ("kanibal",)
        if ev.sortir:
            baris += str(ev.log["catatan_strategi"])
            tag = ("sortir",)
        elif not ev.korban:
            baris += "tidak ada ikan yang dimangsa."
        self.catatan.insert("end", baris + "\n", tag)
        self.catatan.see("end")
        self.catatan.configure(state="disabled")
