"""Kolam virtual (Canvas) dengan ikan lele pixel art yang beranimasi.

Prinsip: animasi adalah CERMIN data simulasi.
  - Jumlah ikon per kategori = jumlah ikan dari SimulatorEngine, dibagi skala
    (1 ikon = k ekor, supaya kolam berisi ratusan ikan tetap terbaca).
  - Ukuran sprite mengikuti ukuran rata-rata kategori dari engine.
  - Indikator kanibalisme dan sortir muncul hanya ketika engine melaporkannya.
Animasi memakai Tkinter `after` dan hanya berjalan antara start() dan stop(),
sehingga berhenti saat simulasi dijeda atau halaman tidak ditampilkan.
"""
from __future__ import annotations

import math
import random
import tkinter as tk
from dataclasses import dataclass, field

from PIL import ImageTk

from ui import sprites, theme

INTERVAL_MS = 33          # ~30 fps
KEPADATAN_RUMPUT = 60


@dataclass
class _Ikan:
    kat: str
    x: float
    y: float
    vx: float
    vy: float
    fase: float
    g: float = 1.0              # faktor ukuran tampil (mengejar target)
    g_target: float = 1.0
    frame: int = 0
    hadap_kanan: bool = True
    item: int = 0
    kunci_gambar: tuple | None = None
    mati_mulai: int | None = None
    mati_durasi: int = 1
    tray: tuple[float, float] = (0.0, 0.0)
    lebar: int = 40
    tinggi: int = 20


class PondView(tk.Canvas):
    def __init__(self, master, jenis_kolam: str = "Terpal", maks_ikon: int = 26, **kw) -> None:
        kw.setdefault("highlightthickness", 0)
        kw.setdefault("bg", theme.SAGE_LIGHT)
        super().__init__(master, **kw)
        self.jenis = jenis_kolam
        self.maks_ikon = maks_ikon
        self.k = 1
        self.ikan: list[_Ikan] = []
        self.ukuran_awal: dict[str, float] = {}
        self._lw, self._lh = 820, 470
        self._t = 0
        self._after: str | None = None
        self._kecepatan = 1.0
        self._foto: dict[tuple, ImageTk.PhotoImage] = {}
        self._rng = random.Random(7)
        self._hud_kiri = ""
        self._efek: list[dict] = []
        self._sortir: dict | None = None
        self._ombak: list[dict] = []
        self.bind("<Configure>", self._saat_ubah_ukuran)
        self._gambar_latar()

    # ------------------------------------------------------------------ API
    def atur_kolam(self, jenis: str) -> None:
        self.jenis = jenis
        self._gambar_latar()

    def mulai_sesi(self, jumlah: dict[str, int], ukuran: dict[str, float],
                   ukuran_awal: dict[str, float] | None = None) -> None:
        """Mengosongkan kolam lalu mengisinya sesuai data engine."""
        for f in self.ikan:
            self.delete(f.item)
        self.ikan.clear()
        self._efek.clear()
        self._sortir = None
        self.delete("fx")
        total = sum(jumlah.values())
        self.k = max(1, math.ceil(total / self.maks_ikon)) if total else 1
        self.ukuran_awal = dict(ukuran_awal or ukuran)
        self.sinkron(jumlah, ukuran)
        self._gambar_hud()

    def _jumlah_ikon(self, jumlah: int) -> int:
        return 0 if jumlah <= 0 else max(1, int(round(jumlah / self.k)))

    _UKURAN_ACUAN = {"LeleBongsor": 8.0, "LeleNormal": 6.0, "LeleKuntet": 4.0}

    @classmethod
    def _faktor_ukuran(cls, kat: str, u: float, u0: float) -> float:
        """Ukuran tampil = ukuran awal (relatif terhadap acuan) x pertumbuhan.
        Pertumbuhan menjenuh (maks sekitar 1,5x) supaya ikan tetap muat di kolam."""
        if u0 <= 0:
            return 1.0
        rel = max(0.75, min(1.35, (u0 / cls._UKURAN_ACUAN[kat]) ** 0.4))
        return rel * (1.0 + 0.5 * (1.0 - math.exp(-max(0.0, u - u0) / u0)))

    def sinkron(self, jumlah: dict[str, int], ukuran: dict[str, float],
                tandai_korban: dict[str, int] | None = None) -> None:
        """Menyamakan kolam dengan data: tambah/kurangi ikon, perbarui ukuran."""
        for kat in sprites.BENTUK:
            target = self._jumlah_ikon(jumlah.get(kat, 0))
            hidup = [f for f in self.ikan if f.kat == kat and f.mati_mulai is None]
            while len(hidup) < target:
                hidup.append(self._buat_ikan(kat))
            kelebihan = len(hidup) - target
            for f in self._rng.sample(hidup, kelebihan) if kelebihan > 0 else []:
                f.mati_mulai = self._t
                f.mati_durasi = 12
            g = self._faktor_ukuran(kat, ukuran.get(kat, 1.0), self.ukuran_awal.get(kat, ukuran.get(kat, 1.0)))
            for f in self.ikan:
                if f.kat == kat:
                    f.g_target = g
                    if not self._aktif():
                        f.g = g

    def _aktif(self) -> bool:
        return self._after is not None

    def terapkan_peristiwa(self, ev, durasi_tick: int = 36) -> None:
        """Menampilkan satu hari simulasi: kanibalisme, sortir, dan perubahan jumlah."""
        durasi_tick = max(10, int(durasi_tick))
        korban_ikon: list[_Ikan] = []
        if ev.korban > 0 and ev.kategori_korban:
            hidup_korban = [f for f in self.ikan
                            if f.kat == ev.kategori_korban and f.mati_mulai is None]
            target = self._jumlah_ikon(ev.jumlah.get(ev.kategori_korban, 0))
            hilang = max(0, len(hidup_korban) - target)
            # beri sorotan minimal 1 ikon; tampilkan maksimal 3 agar tidak ramai
            n_sorot = min(3, max(1, hilang), len(hidup_korban))
            korban_ikon = self._rng.sample(hidup_korban, n_sorot) if hidup_korban else []
            for f in korban_ikon[:hilang]:
                f.mati_mulai = self._t + durasi_tick // 2
                f.mati_durasi = max(8, durasi_tick // 2)
        self.sinkron(ev.jumlah, ev.ukuran)
        if korban_ikon:
            pemangsa = [f for f in self.ikan
                        if f.kat == ev.kategori_pemangsa and f.mati_mulai is None]
            pm = None
            if pemangsa:
                vx, vy = korban_ikon[0].x, korban_ikon[0].y
                pm = min(pemangsa, key=lambda f: (f.x - vx) ** 2 + (f.y - vy) ** 2)
            self._efek.append({"jenis": "kanibal", "t": 0, "dur": durasi_tick,
                               "korban": korban_ikon, "pemangsa": pm,
                               "teks": f"-{ev.korban} ekor"})
        if ev.sortir:
            self._mulai_sortir(durasi_tick)

    def set_hud(self, teks: str) -> None:
        self._hud_kiri = teks
        self._gambar_hud()

    def set_kecepatan(self, kali: float) -> None:
        self._kecepatan = kali

    def ada_efek(self) -> bool:
        return bool(self._efek) or self._sortir is not None

    def start(self) -> None:
        if self._after is None:
            self._after = self.after(INTERVAL_MS, self._tick)

    def stop(self) -> None:
        if self._after is not None:
            self.after_cancel(self._after)
            self._after = None

    def destroy(self) -> None:
        self.stop()
        super().destroy()

    # ------------------------------------------------------------ ukuran
    def _saat_ubah_ukuran(self, e) -> None:
        if e.width < 50 or e.height < 50:
            return
        sx, sy = e.width / self._lw, e.height / self._lh
        self._lw, self._lh = e.width, e.height
        for f in self.ikan:
            f.x *= sx
            f.y *= sy
        self._gambar_latar()
        self._gambar_hud()
        if not self._aktif():
            self._render_semua()

    def _air(self) -> tuple[float, float, float, float]:
        """Kotak air (x0, y0, x1, y1)."""
        m = 22
        return m, m, self._lw - m, self._lh - m

    # ------------------------------------------------------------ latar
    def _gambar_latar(self) -> None:
        self.delete("bg")
        self.delete("ombak")
        w, h = self._lw, self._lh
        rng = random.Random(3)
        x0, y0, x1, y1 = self._air()
        bingkai = {"Terpal": (theme.WATER_DEEP, theme.WATER_DARK),
                   "Beton": ("#A9A598", "#C9C5B8"),
                   "Tanah": (theme.BROWN_DARK, theme.BROWN)}[self.jenis]
        # rumput di luar kolam
        for _ in range(KEPADATAN_RUMPUT):
            gx, gy = rng.randrange(0, w, 4), rng.randrange(0, h, 4)
            if x0 - 14 < gx < x1 + 14 and y0 - 14 < gy < y1 + 14:
                continue
            self.create_rectangle(gx, gy, gx + 4, gy - 8, fill=theme.SAGE, outline="", tags="bg")
            self.create_rectangle(gx + 4, gy, gx + 8, gy - 5, fill=theme.SAGE_DARK, outline="", tags="bg")
        # bingkai kolam
        self.create_rectangle(x0 - 12, y0 - 12, x1 + 12, y1 + 12, fill=bingkai[0], outline="", tags="bg")
        self.create_rectangle(x0 - 8, y0 - 8, x1 + 8, y1 + 8, fill=bingkai[1], outline="", tags="bg")
        if self.jenis == "Beton":      # garis sambungan beton
            for gx in range(int(x0), int(x1), 60):
                self.create_rectangle(gx, y0 - 8, gx + 2, y0 - 4, fill=bingkai[0], outline="", tags="bg")
                self.create_rectangle(gx, y1 + 4, gx + 2, y1 + 8, fill=bingkai[0], outline="", tags="bg")
        # air: pita datar
        self.create_rectangle(x0, y0, x1, y1, fill=theme.WATER, outline="", tags="bg")
        self.create_rectangle(x0, y0, x1, y0 + 10, fill=theme.WATER_DARK, outline="", tags="bg")
        self.create_rectangle(x0, y1 - 26, x1, y1, fill="#559A97", outline="", tags="bg")
        # dasar kolam + kerikil
        for _ in range(26):
            px = rng.randrange(int(x0) + 4, int(x1) - 12, 4)
            py = rng.randrange(int(y1) - 20, int(y1) - 4, 4)
            warna = rng.choice([theme.SAND, theme.BROWN_LIGHT, "#9DB9A8"])
            self.create_rectangle(px, py, px + 8, py + 4, fill=warna, outline="", tags="bg")
        # tanaman air
        for px in (x0 + 30, x0 + 46, x1 - 60, x1 - 40, (x0 + x1) // 2 - 10):
            tinggi = rng.choice([22, 30, 38])
            for s in range(0, tinggi, 6):
                dx = 4 if (s // 6) % 2 else 0
                self.create_rectangle(px + dx, y1 - 8 - s, px + dx + 4, y1 - 2 - s,
                                      fill=theme.SAGE_DARK, outline="", tags="bg")
        # daun teratai
        for px, py in ((x0 + 90, y0 + 36), (x1 - 120, y0 + 44)):
            self.create_oval(px, py, px + 34, py + 14, fill=theme.SAGE, outline=theme.SAGE_DARK, tags="bg")
        self.tag_lower("bg")
        # gelombang kecil yang bergeser
        self._ombak = []
        for _ in range(9):
            ox = rng.uniform(x0, x1 - 30)
            oy = rng.uniform(y0 + 18, y1 - 40)
            item = self.create_rectangle(ox, oy, ox + 18, oy + 3, fill=theme.WATER_LIGHT,
                                         outline="", tags="ombak")
            self._ombak.append({"item": item, "x": ox, "y": oy, "v": rng.uniform(0.15, 0.4)})
        self.tag_raise("ombak", "bg")
        for f in self.ikan:
            self.tag_raise(f.item)

    def _gambar_hud(self) -> None:
        self.delete("hud")
        if self._hud_kiri:
            self.create_rectangle(32, 32, 32 + 12 * len(self._hud_kiri) + 18, 62,
                                  fill=theme.PANEL, outline=theme.BROWN_DARK, width=2, tags="hud")
            self.create_text(41, 47, text=self._hud_kiri, anchor="w", fill=theme.TEXT,
                             font=theme.font_mono(12, True), tags="hud")
        if self.ikan:
            teks = "1 ikon = 1 ekor" if self.k == 1 else f"1 ikon = {self.k} ekor"
            x0, y0, x1, y1 = self._air()
            self.create_rectangle(x1 - 8 - 9 * len(teks) - 14, y1 - 30, x1 - 8, y1 - 8,
                                  fill=theme.PANEL, outline=theme.BROWN_DARK, width=2, tags="hud")
            self.create_text(x1 - 15, y1 - 19, text=teks, anchor="e", fill=theme.MUTED,
                             font=theme.font_mono(10), tags="hud")
        self.tag_raise("hud")

    # ------------------------------------------------------------ ikan
    def _buat_ikan(self, kat: str) -> _Ikan:
        x0, y0, x1, y1 = self._air()
        kecepatan = {"LeleBongsor": 0.7, "LeleNormal": 0.95, "LeleKuntet": 1.3}[kat]
        arah = self._rng.choice((-1, 1))
        f = _Ikan(kat=kat, x=self._rng.uniform(x0 + 60, x1 - 60),
                  y=self._rng.uniform(y0 + 40, y1 - 50),
                  vx=arah * kecepatan * self._rng.uniform(0.7, 1.2),
                  vy=self._rng.uniform(-0.25, 0.25), fase=self._rng.uniform(0, 6.28),
                  hadap_kanan=arah > 0)
        f.item = self.create_image(f.x, f.y, anchor="center")
        self.ikan.append(f)
        self.tag_raise(f.item)
        return f

    def _skala_kolam(self) -> float:
        return max(0.65, min(1.45, self._lw / 820))

    def _perbarui_gambar(self, f: _Ikan, pengali: float = 1.0) -> None:
        sel = 2.0 * self._skala_kolam()
        lebar = sprites.lebar_dasar(f.kat, 1) * sel * f.g * pengali
        lebar = max(8, int(round(lebar / 4.0)) * 4)
        kunci = (f.kat, f.frame, f.hadap_kanan, lebar)
        if kunci == f.kunci_gambar:
            return
        foto = self._foto.get(kunci)
        if foto is None:
            foto = ImageTk.PhotoImage(sprites.ambil_gambar(f.kat, f.frame, f.hadap_kanan, lebar))
            self._foto[kunci] = foto
        f.kunci_gambar = kunci
        f.lebar, f.tinggi = foto.width(), foto.height()
        self.itemconfigure(f.item, image=foto)

    # ------------------------------------------------------------ efek
    def _mulai_sortir(self, durasi: int) -> None:
        x0, y0, x1, y1 = self._air()
        tray = (x1 - (x1 - x0) * 0.46, y1 - (y1 - y0) * 0.52, x1 - 22, y1 - 52)
        for f in self.ikan:
            f.tray = (self._rng.uniform(tray[0] + 30, tray[2] - 30),
                      self._rng.uniform(tray[1] + 24, tray[3] - 16))
        self._sortir = {"t": 0, "dur": max(18, durasi), "tray": tray,
                        "home": {id(f): (f.x, f.y) for f in self.ikan}}

    @staticmethod
    def _halus(u: float) -> float:
        u = max(0.0, min(1.0, u))
        return u * u * (3 - 2 * u)

    def _p_sortir(self, u: float) -> float:
        if u < 0.35:
            return self._halus(u / 0.35)
        if u < 0.65:
            return 1.0
        return self._halus(1 - (u - 0.65) / 0.35)

    # ------------------------------------------------------------ loop
    def _tick(self) -> None:
        self._after = None
        self._t += 1
        self._gerak_ikan()
        for o in self._ombak:
            o["x"] += o["v"] * self._kecepatan
            if o["x"] > self._lw - 24:
                o["x"] = 24
            self.coords(o["item"], o["x"], o["y"], o["x"] + 18, o["y"] + 3)
        self._gambar_efek()
        self._after = self.after(INTERVAL_MS, self._tick)

    def _gerak_ikan(self) -> None:
        x0, y0, x1, y1 = self._air()
        sort = self._sortir
        p = 0.0
        if sort:
            p = self._p_sortir(sort["t"] / sort["dur"])
        hapus: list[_Ikan] = []
        for f in self.ikan:
            f.g += (f.g_target - f.g) * 0.07
            pengali = 1.0
            if f.mati_mulai is not None:
                if self._t < f.mati_mulai:
                    pass
                else:
                    pengali = 1.0 - (self._t - f.mati_mulai) / f.mati_durasi
                    if pengali <= 0.15:
                        hapus.append(f)
                        continue
            if sort:
                hx, hy = sort["home"].get(id(f), (f.x, f.y))
                f.frame = (self._t // 3) % 2
                cx = hx + (f.tray[0] - hx) * p
                cy = hy + (f.tray[1] - hy) * p
                f.hadap_kanan = f.tray[0] >= hx if p < 0.5 else True
                self._perbarui_gambar(f, pengali)
                self.coords(f.item, cx, cy)
                continue
            f.fase += 0.08 * self._kecepatan
            f.x += f.vx * self._kecepatan
            f.y += f.vy * self._kecepatan + math.sin(f.fase) * 0.25
            sisi_x = f.lebar / 2 + 4
            sisi_y = f.tinggi / 2 + 4
            if f.x < x0 + sisi_x:
                f.x, f.vx = x0 + sisi_x, abs(f.vx)
                f.vy = self._rng.uniform(-0.3, 0.3)
            elif f.x > x1 - sisi_x:
                f.x, f.vx = x1 - sisi_x, -abs(f.vx)
                f.vy = self._rng.uniform(-0.3, 0.3)
            if f.y < y0 + sisi_y + 8:
                f.y, f.vy = y0 + sisi_y + 8, abs(f.vy)
            elif f.y > y1 - sisi_y - 14:
                f.y, f.vy = y1 - sisi_y - 14, -abs(f.vy)
            if self._rng.random() < 0.004:
                f.vx = -f.vx
                f.vy = self._rng.uniform(-0.3, 0.3)
            f.hadap_kanan = f.vx > 0
            f.frame = int(f.fase * 1.6) % 2
            self._perbarui_gambar(f, pengali)
            self.coords(f.item, f.x, f.y)
        for f in hapus:
            self.delete(f.item)
            self.ikan.remove(f)
            for e in self._efek:
                if f in e.get("korban", []):
                    e["korban"] = [v for v in e["korban"] if v is not f]
        if sort:
            sort["t"] += 1
            if sort["t"] >= sort["dur"]:
                self._sortir = None

    def _gambar_efek(self) -> None:
        self.delete("fx")
        sort = self._sortir
        if sort:
            u = sort["t"] / sort["dur"]
            x0, y0, x1, y1 = self._air()
            tx0, ty0, tx1, ty1 = sort["tray"]
            alpha_tray = self._p_sortir(u)
            if alpha_tray > 0.02:
                self.create_rectangle(tx0 - 6, ty0 - 6, tx1 + 6, ty1 + 6, fill=theme.BROWN,
                                      outline=theme.BROWN_DARK, width=3, tags=("fx", "bak"))
                self.create_rectangle(tx0, ty0, tx1, ty1, fill=theme.WATER_LIGHT,
                                      outline="", tags=("fx", "bak"))
                self.create_text((tx0 + tx1) / 2, ty0 - 16, text="BAK SORTIR",
                                 fill=theme.BROWN_DARK, font=theme.font_mono(11, True), tags="fx")
            if u < 0.35:                       # jaring menyapu kolam
                nx = x0 + (x1 - x0) * (u / 0.35)
                self.create_rectangle(nx - 4, y0, nx + 4, y1, fill=theme.BROWN_DARK, outline="", tags="fx")
                for yy in range(int(y0), int(y1), 14):
                    self.create_rectangle(nx - 10, yy, nx + 10, yy + 3, fill=theme.BROWN_LIGHT,
                                          outline="", tags="fx")
            teks = "SORTIR: ukuran dirapatkan" if u > 0.3 else "SORTIR berjalan..."
            self.create_rectangle(self._lw / 2 - 130, 30, self._lw / 2 + 130, 58,
                                  fill=theme.BROWN_LIGHT, outline=theme.BROWN_DARK, width=2, tags="fx")
            self.create_text(self._lw / 2, 44, text=teks, fill=theme.BROWN_DARK,
                             font=theme.font_mono(11, True), tags="fx")
        selesai = []
        for e in self._efek:
            e["t"] += 1
            u = e["t"] / e["dur"]
            if e["jenis"] == "kanibal":
                denyut = 3 + int(3 * abs(math.sin(e["t"] * 0.4)))
                pm = e["pemangsa"]
                for v in e["korban"]:
                    if sort:
                        break
                    if pm is not None and pm in self.ikan:
                        self.create_line(pm.x, pm.y, v.x, v.y, fill=theme.DANGER, width=2,
                                         dash=(5, 4), tags="fx")
                    r = max(v.lebar, v.tinggi) / 2 + denyut
                    self.create_oval(v.x - r, v.y - r, v.x + r, v.y + r,
                                     outline=theme.DANGER, width=2, tags="fx")
                    by = v.y - v.tinggi / 2 - 18
                    self.create_rectangle(v.x - 9, by - 10, v.x + 9, by + 10, fill=theme.DANGER,
                                          outline=theme.WHITE, width=2, tags="fx")
                    self.create_text(v.x, by, text="!", fill=theme.WHITE,
                                     font=theme.font_mono(12, True), tags="fx")
                if e["korban"] and not sort:
                    cx = sum(v.x for v in e["korban"]) / len(e["korban"])
                    cy = sum(v.y for v in e["korban"]) / len(e["korban"])
                    self.create_text(cx, cy - 46 - 30 * u, text=e["teks"], fill=theme.WHITE,
                                     font=theme.font_mono(13, True), tags="fx")
                    self.create_text(cx + 1, cy - 45 - 30 * u, text=e["teks"], fill=theme.DANGER,
                                     font=theme.font_mono(13, True), tags="fx")
            if e["t"] >= e["dur"]:
                selesai.append(e)
        for e in selesai:
            self._efek.remove(e)
        self.tag_raise("fx")
        if self.find_withtag("bak"):       # bak sortir berada DI BAWAH ikan
            for f in self.ikan:
                self.tag_raise(f.item)
            self.tag_lower("bak", self.ikan[0].item if self.ikan else "fx")
            self.tag_raise("bak", "ombak")
            for f in self.ikan:
                self.tag_raise(f.item)
        self.tag_raise("hud")

    def _render_semua(self) -> None:
        for f in self.ikan:
            self._perbarui_gambar(f)
            self.coords(f.item, f.x, f.y)
