from __future__ import annotations

import shutil
from tkinter import filedialog

import customtkinter as ctk

from models.exceptions import InputTidakValidError
from ui import charts, theme
from ui.controller import HasilSimulasi, pesan_validasi
from ui.halaman import Halaman
from ui.widgets import Tabel, chip, kartu, label, petunjuk, tombol


class HalamanRiwayat(Halaman):
    def __init__(self, master, app) -> None:
        super().__init__(master, app, "Riwayat Simulasi",
                         "Semua simulasi yang pernah selesai tersimpan otomatis. Pilih salah satu untuk melihat detailnya.")
        self.daftar: list[HasilSimulasi] = []
        self.terpilih: HasilSimulasi | None = None
        b = self.badan
        b.grid_columnconfigure(0, weight=3)
        b.grid_columnconfigure(1, weight=2, minsize=380)

        kiri = kartu(b)
        kiri.grid(row=0, column=0, sticky="nsew", padx=(10, 8), pady=(6, 8))
        atas = ctk.CTkFrame(kiri, fg_color="transparent")
        atas.pack(fill="x", padx=16, pady=(12, 4))
        label(atas, "Daftar simulasi", 14, True).pack(side="left")
        self.jumlah = chip(atas, "0", theme.SAGE_LIGHT, theme.SAGE_DEEP)
        self.jumlah.pack(side="left", padx=8)
        tombol(atas, "Muat Ulang", self.muat, "sekunder", 110, 30).pack(side="right")
        self.tabel = Tabel(kiri, [("Tanggal", 150, "w"), ("Skenario", 150, "w"), ("Strategi", 230, "w"),
                                  ("Survival", 90, "center"), ("Hidup", 70, "center")], tinggi=14)
        self.tabel.pack(fill="both", expand=True, padx=14, pady=(0, 6))
        self.tabel.tree.bind("<<TreeviewSelect>>", self._pilih)
        self.kosong = petunjuk(kiri, "Belum ada simulasi tersimpan. Selesaikan satu simulasi dan hasilnya "
                                     "akan muncul di sini.", 560)
        self.kosong.pack(padx=16, pady=(0, 14), anchor="w")

        kanan = kartu(b)
        kanan.grid(row=0, column=1, sticky="nsew", padx=(0, 10), pady=(6, 8))
        label(kanan, "Detail", 14, True).pack(padx=16, pady=(12, 4), anchor="w")
        self.judul = label(kanan, "Pilih simulasi di daftar", 13, True, wraplength=340)
        self.judul.pack(padx=16, anchor="w", fill="x")
        self.sub = petunjuk(kanan, "", 340)
        self.sub.pack(padx=16, anchor="w", fill="x")
        self.rincian = ctk.CTkFrame(kanan, fg_color="transparent")
        self.rincian.pack(fill="x", padx=16, pady=(6, 0))
        self.fig, (self.ax,), self.kv = charts.buat_kanvas(kanan, 3.8, 2.6)
        self.kv.get_tk_widget().pack(fill="x", padx=8, pady=(6, 0))
        aksi = ctk.CTkFrame(kanan, fg_color="transparent")
        aksi.pack(fill="x", padx=16, pady=(8, 14))
        self.btn_buka = tombol(aksi, "Buka Hasil", self._buka, "utama", 130, 36)
        self.btn_buka.pack(side="left")
        self.btn_csv = tombol(aksi, "Ekspor CSV", self._ekspor, "sekunder", 130, 36)
        self.btn_csv.pack(side="left", padx=8)
        self.btn_buka.configure(state="disabled")
        self.btn_csv.configure(state="disabled")

    def on_show(self) -> None:
        self.muat()

    def muat(self) -> None:
        self.daftar = self.app.data.penyimpanan.daftar()
        baris = []
        for h in self.daftar:
            baris.append((h.dibuat_pada.replace("T", " ")[:16], h.nama,
                          h.ringkasan.get("strategi_ringkas", h.ringkasan.get("strategi", "")),
                          f"{h.survival:.1f}%", f"{h.total_populasi_hidup}"))
        self.tabel.isi(baris)
        self.jumlah.configure(text=str(len(self.daftar)))
        if self.daftar:
            self.kosong.pack_forget()
        else:
            self.kosong.pack(padx=16, pady=(0, 14), anchor="w")
        self.terpilih = None
        self.btn_buka.configure(state="disabled")
        self.btn_csv.configure(state="disabled")

    def _pilih(self, _e=None) -> None:
        sel = self.tabel.tree.selection()
        if not sel:
            return
        h = self.daftar[int(sel[0])]
        self.terpilih = h
        self.btn_buka.configure(state="normal")
        self.btn_csv.configure(state="normal")
        self.judul.configure(text=h.nama)
        self.sub.configure(text=f"{h.dibuat_pada.replace('T', ' ')[:16]}  ·  "
                                f"{h.ringkasan.get('jenis_kolam', '')}")
        for w in self.rincian.winfo_children():
            w.destroy()
        for nama, nilai in (
            ("Strategi", h.ringkasan.get("strategi_ringkas", h.ringkasan.get("strategi", "–"))),
            ("Survival rate", f"{h.survival:.1f}%"),
            ("Di kolam / tersortir",
             f"{h.populasi_akhir_kolam} / {h.populasi_tersortir} ekor"),
            ("Total hidup", f"{h.total_populasi_hidup} ekor"),
            ("Dimangsa", f"{h.total_kanibal} ekor"),
            ("Durasi", f"{h.ringkasan.get('hari_terjalankan', len(h.riwayat))} hari"),
            ("FCR / pakan", f"{h.fcr:.2f} / {h.total_pakan_kg:.3f} kg"),
            ("Luas kolam", f"{h.luas_m2:g} m²"),
        ):
            f = ctk.CTkFrame(self.rincian, fg_color="transparent")
            f.pack(fill="x", pady=1)
            label(f, nama, 11, warna=theme.MUTED, width=90).pack(side="left")
            label(f, nilai, 12, True, wraplength=230).pack(side="left")
        hari, data = h.deret_populasi()
        _, total_hidup = h.deret_total_hidup()
        charts.gambar_populasi_harian(
            self.fig, self.ax, self.kv, hari, data, kompak=True, total_hidup=total_hidup)

    def _buka(self) -> None:
        if self.terpilih:
            self.app.tampilkan("hasil", self.terpilih)

    def _ekspor(self) -> None:
        h = self.terpilih
        if not h:
            return
        try:
            sumber = self.app.data.penyimpanan.ekspor_csv(h)
        except (InputTidakValidError, OSError) as e:
            pesan = pesan_validasi(e) if isinstance(e, InputTidakValidError) else str(e)
            self.app.notifikasi.tampil(f"Ekspor gagal: {pesan}", "galat")
            return
        tujuan = filedialog.asksaveasfilename(title="Simpan ekspor CSV", defaultextension=".csv",
                                              initialfile=sumber.name, filetypes=[("CSV", "*.csv")])
        if tujuan:
            try:
                shutil.copyfile(sumber, tujuan)
            except OSError as e:
                self.app.notifikasi.tampil(f"Gagal menyalin berkas: {e}", "galat")
                return
            self.app.notifikasi.tampil(f"CSV disimpan di {tujuan}", "sukses", 6)
        else:
            self.app.notifikasi.tampil(f"CSV tersimpan di {sumber}", "sukses", 6)
