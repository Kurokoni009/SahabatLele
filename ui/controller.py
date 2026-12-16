from __future__ import annotations

import math
from dataclasses import asdict, dataclass, replace
from datetime import datetime
from pathlib import Path
from typing import Any

from engine.simulator import SimulatorEngine
from models.exceptions import InputTidakValidError
from models.kolam import KolamBeton, KolamTanah, KolamTerpal
from models.lele import LeleBongsor, LeleKuntet, LeleNormal
from models.strategi import (
    StrategiBudidaya,
    StrategiPakanBertahap,
    StrategiSortirRutin,
    StrategiTanpaIntervensi,
)
from storage.repository import SimulasiRepository

DAYA_TAMPUNG_PER_M2 = 100
AMBANG_PAKAN_CUKUP = 3.0
UKURAN_MIN, UKURAN_MAKS = 1.0, 20.0
DURASI_MAKS = 120
KATEGORI = ["LeleBongsor", "LeleNormal", "LeleKuntet"]

JENIS_KOLAM = {"Terpal": KolamTerpal, "Beton": KolamBeton, "Tanah": KolamTanah}
STRATEGI = ["Tanpa Intervensi", "Sortir Rutin", "Pakan Bertahap"]

PENJELASAN_STRATEGI = {
    "Tanpa Intervensi": "Ikan dibiarkan tumbuh alami. Tidak ada sortir sama sekali.",
    "Sortir Rutin": "Setiap beberapa hari ikan disortir. Jika rasio panjang ikan terbesar "
                    "terhadap terkecil melewati ambang, Lele Bongsor dipisah.",
    "Pakan Bertahap": "Pakan dibatasi di awal, lalu dibuat penuh setelah hari transisi.",
}


@dataclass
class KonfigurasiSimulasi:
    nama_skenario: str = "Skenario 1"
    jenis_kolam: str = "Terpal"
    luas_m2: float = 10.0
    jumlah_bibit: int = 600
    persen_bongsor: int = 20
    persen_kuntet: int = 25
    ukuran_bongsor: float = 6.5
    ukuran_normal: float = 5.5
    ukuran_kuntet: float = 4.8
    porsi_pakan_persen: float = 4.0
    durasi_hari: int = 30
    strategi: str = "Sortir Rutin"
    interval_sortir: int = 14
    ambang_rasio_ukuran: float = 1.40
    hari_transisi: int = 10
    sensitivitas: float = 0.04

    @property
    def kapasitas_maks(self) -> int:
        return int(self.luas_m2 * DAYA_TAMPUNG_PER_M2)

    @property
    def pakan_cukup(self) -> bool:
        return self.porsi_pakan_persen >= AMBANG_PAKAN_CUKUP

    def jumlah_per_kategori(self) -> dict[str, int]:
        bongsor = round(self.jumlah_bibit * self.persen_bongsor / 100)
        kuntet = round(self.jumlah_bibit * self.persen_kuntet / 100)
        normal = self.jumlah_bibit - bongsor - kuntet
        return {"LeleBongsor": bongsor, "LeleNormal": normal, "LeleKuntet": kuntet}

    def ukuran_per_kategori(self) -> dict[str, float]:
        return {"LeleBongsor": self.ukuran_bongsor, "LeleNormal": self.ukuran_normal,
                "LeleKuntet": self.ukuran_kuntet}

    def ringkas_strategi(self) -> str:
        pakan = "pakan cukup" if self.pakan_cukup else "pakan terbatas"
        if self.strategi == "Sortir Rutin":
            return f"Sortir Rutin (tiap {self.interval_sortir} hari, {pakan})"
        if self.strategi == "Pakan Bertahap":
            return f"Pakan Bertahap (penuh mulai hari ke-{self.hari_transisi})"
        return f"Tanpa Intervensi ({pakan})"


def label_pakan(cfg: KonfigurasiSimulasi) -> str:
    if cfg.strategi == "Pakan Bertahap":
        return f"Bertahap (penuh mulai hari ke-{cfg.hari_transisi})"
    return "Cukup" if cfg.pakan_cukup else "Terbatas"


def label_sortir(cfg: KonfigurasiSimulasi) -> str:
    if cfg.strategi == "Sortir Rutin":
        return f"Tiap {cfg.interval_sortir} hari · ≥{cfg.ambang_rasio_ukuran:.2f}x"
    return "Tidak ada"


def porsi_untuk(cukup: bool, dasar: float) -> float:
    if cukup:
        return max(dasar, AMBANG_PAKAN_CUKUP)
    return min(dasar, AMBANG_PAKAN_CUKUP * 0.6)


def validasi(cfg: KonfigurasiSimulasi) -> None:
    if not cfg.nama_skenario.strip():
        raise InputTidakValidError("Nama skenario tidak boleh kosong.", field="nama_skenario")
    if cfg.jenis_kolam not in JENIS_KOLAM:
        raise InputTidakValidError("Pilih jenis kolam terlebih dahulu.", field="jenis_kolam")
    if not math.isfinite(cfg.luas_m2) or cfg.luas_m2 <= 0:
        raise InputTidakValidError("Luas kolam harus lebih dari 0 m².", field="luas_m2")
    if cfg.jumlah_bibit < 2:
        raise InputTidakValidError("Jumlah bibit awal minimal 2 ekor.", field="jumlah_bibit")
    if cfg.kapasitas_maks < 1:
        raise InputTidakValidError("Kolam terlalu kecil untuk menampung bibit.", field="luas_m2")
    if cfg.jumlah_bibit > cfg.kapasitas_maks:
        butuh = cfg.jumlah_bibit / DAYA_TAMPUNG_PER_M2
        raise InputTidakValidError(
            f"Kolam {cfg.luas_m2:g} m² hanya muat {cfg.kapasitas_maks} ekor "
            f"(maks {DAYA_TAMPUNG_PER_M2} ekor/m²). Perbesar kolam jadi ≥ {butuh:.1f} m² "
            f"atau kurangi bibit.", field="jumlah_bibit")
    if cfg.persen_bongsor < 0 or cfg.persen_kuntet < 0:
        raise InputTidakValidError("Persentase tidak boleh negatif.", field="persen")
    if cfg.persen_bongsor + cfg.persen_kuntet > 100:
        raise InputTidakValidError(
            "Bongsor + Kuntet melebihi 100%. Kurangi salah satunya.", field="persen")
    per_kat = cfg.jumlah_per_kategori()
    if sum(1 for v in per_kat.values() if v > 0) < 2:
        raise InputTidakValidError(
            "Butuh minimal dua kategori ikan agar perbedaan ukuran bisa disimulasikan.",
            field="persen")
    for nama, ukuran in cfg.ukuran_per_kategori().items():
        if not (UKURAN_MIN <= ukuran <= UKURAN_MAKS):
            raise InputTidakValidError(
                f"Ukuran awal {nama.replace('Lele', 'Lele ')} harus antara "
                f"{UKURAN_MIN:g}–{UKURAN_MAKS:g} cm.", field="ukuran")
    if not (cfg.ukuran_bongsor >= cfg.ukuran_normal >= cfg.ukuran_kuntet):
        raise InputTidakValidError(
            "Urutan ukuran awal harus Bongsor ≥ Normal ≥ Kuntet.", field="ukuran")
    if not math.isfinite(cfg.porsi_pakan_persen) or cfg.porsi_pakan_persen < 0:
        raise InputTidakValidError("Porsi pakan tidak boleh negatif.", field="porsi_pakan_persen")
    if not (1 <= cfg.durasi_hari <= DURASI_MAKS):
        raise InputTidakValidError(
            f"Durasi simulasi harus 1–{DURASI_MAKS} hari.", field="durasi_hari")
    if cfg.strategi not in STRATEGI:
        raise InputTidakValidError("Pilih strategi terlebih dahulu.", field="strategi")
    if cfg.strategi == "Sortir Rutin":
        if cfg.interval_sortir < 1:
            raise InputTidakValidError("Interval sortir minimal 1 hari.", field="interval_sortir")
        if not math.isfinite(cfg.ambang_rasio_ukuran) or cfg.ambang_rasio_ukuran <= 1.0:
            raise InputTidakValidError(
                "Ambang rasio ukuran harus lebih dari 1.0.", field="ambang_rasio_ukuran")
    if cfg.strategi == "Pakan Bertahap" and cfg.hari_transisi < 1:
        raise InputTidakValidError("Hari transisi minimal hari ke-1.", field="hari_transisi")
    if not math.isfinite(cfg.sensitivitas) or cfg.sensitivitas < 0:
        raise InputTidakValidError("Kerawanan kanibalisme tidak boleh negatif.",
                                   field="sensitivitas")


def bangun_strategi(cfg: KonfigurasiSimulasi) -> StrategiBudidaya:
    if cfg.strategi == "Sortir Rutin":
        return StrategiSortirRutin(cfg.interval_sortir, cfg.ambang_rasio_ukuran, cfg.pakan_cukup)
    if cfg.strategi == "Pakan Bertahap":
        return StrategiPakanBertahap(cfg.hari_transisi, cfg.pakan_cukup)
    return StrategiTanpaIntervensi(cfg.pakan_cukup)


def bangun_engine(cfg: KonfigurasiSimulasi) -> SimulatorEngine:
    validasi(cfg)
    try:
        kolam = JENIS_KOLAM[cfg.jenis_kolam](
            kapasitas_maks=cfg.kapasitas_maks, luas_m2=cfg.luas_m2)
        n = cfg.jumlah_per_kategori()
        populasi = [
            LeleBongsor(n["LeleBongsor"], cfg.ukuran_bongsor),
            LeleNormal(n["LeleNormal"], cfg.ukuran_normal),
            LeleKuntet(n["LeleKuntet"], cfg.ukuran_kuntet),
        ]
        strategi = bangun_strategi(cfg)
        return SimulatorEngine(kolam, populasi, strategi,
                               sensitivitas_kanibal=cfg.sensitivitas)
    except InputTidakValidError as e:
        raise InputTidakValidError(e.pesan, field=e.field) from e


def pesan_validasi(error: InputTidakValidError) -> str:
    nama_field = {
        "ambang_rasio_ukuran": "Ambang rasio ukuran",
        "ambang rasio ukuran": "Ambang rasio ukuran",
        "kapasitas_maks": "Kapasitas kolam",
        "durasi_hari": "Durasi simulasi",
        "hari_ke": "Hari simulasi",
        "hari_transisi": "Hari transisi",
        "interval_hari": "Interval sortir",
        "interval_sortir": "Interval sortir",
        "jenis_kolam": "Jenis kolam",
        "jumlah_bibit": "Jumlah bibit",
        "luas_m2": "Luas kolam",
        "nama_skenario": "Nama skenario",
        "pakan_cukup": "Porsi pakan",
        "populasi": "Populasi awal",
        "porsi_pakan_persen": "Porsi pakan",
        "sensitivitas": "Sensitivitas kanibalisme",
        "sensitivitas_kanibal": "Sensitivitas kanibalisme",
        "total_hari": "Durasi simulasi",
        "total_populasi_kolam": "Populasi kolam",
        "ukuran": "Ukuran ikan",
        "ukuran_rata2_cm": "Ukuran rata-rata ikan",
    }.get(error.field)
    return f"{nama_field}: {error.pesan}" if nama_field else error.pesan


@dataclass
class HasilSimulasi:
    nama: str
    ringkasan: dict[str, Any]
    riwayat: list[dict[str, Any]]
    konfigurasi: dict[str, Any] | None = None
    dibuat_pada: str = ""
    path: Path | None = None

    @property
    def survival(self) -> float:
        return float(self.ringkasan.get("survival_rate_persen", 0.0))

    @property
    def populasi_awal(self) -> int:
        return int(self.ringkasan.get("populasi_awal", 0))

    @property
    def populasi_akhir_kolam(self) -> int:
        return int(self.ringkasan.get("populasi_akhir_kolam", 0))

    @property
    def populasi_tersortir(self) -> int:
        return int(self.ringkasan.get("populasi_tersortir", 0))

    @property
    def total_populasi_hidup(self) -> int:
        return int(self.ringkasan.get("total_populasi_hidup", self.populasi_akhir_kolam))

    @property
    def fcr(self) -> float:
        return float(self.ringkasan.get("fcr", 0.0))

    @property
    def total_pakan_kg(self) -> float:
        return float(self.ringkasan.get("total_pakan_kg", 0.0))

    @property
    def luas_m2(self) -> float:
        return float(self.ringkasan.get("luas_m2", 0.0))

    @property
    def total_kanibal(self) -> int:
        return int(self.ringkasan.get("total_korban_kanibal", 0))

    def jumlah_awal_kategori(self) -> dict[str, int] | None:
        return (self.ringkasan.get("jumlah_awal_kategori")
                or (KonfigurasiSimulasi(**{k: v for k, v in self.konfigurasi.items()
                                           if k in KonfigurasiSimulasi.__dataclass_fields__})
                    .jumlah_per_kategori() if self.konfigurasi else None))

    def jumlah_akhir_kategori(self) -> dict[str, int]:
        if not self.riwayat:
            return {k: 0 for k in KATEGORI}
        det = self.riwayat[-1]["detail_kategori"]
        return {k: int(det.get(k, {}).get("jumlah", 0)) for k in KATEGORI}

    def deret_populasi(self) -> tuple[list[int], dict[str, list[int]]]:
        hari: list[int] = []
        data: dict[str, list[int]] = {k: [] for k in KATEGORI}
        awal = self.jumlah_awal_kategori()
        if awal:
            hari.append(0)
            for k in KATEGORI:
                data[k].append(int(awal.get(k, 0)))
        for h in self.riwayat:
            hari.append(int(h["hari"]))
            for k in KATEGORI:
                data[k].append(int(h["detail_kategori"].get(k, {}).get("jumlah", 0)))
        return hari, data

    def deret_total_hidup(self) -> tuple[list[int], list[int]]:
        hari = [0] if self.populasi_awal else []
        total = [self.populasi_awal] if self.populasi_awal else []
        for item in self.riwayat:
            hari.append(int(item["hari"]))
            total.append(int(item["total_populasi_kolam"]) + int(item.get("total_tersortir", 0)))
        return hari, total

    @classmethod
    def dari_payload(cls, payload: dict[str, Any], path: Path | None = None) -> "HasilSimulasi":
        ring = dict(payload.get("ringkasan", {}))
        return cls(
            nama=str(ring.get("nama_skenario") or (path.stem if path else "Tanpa nama")),
            ringkasan=ring,
            riwayat=list(payload.get("riwayat_harian", [])),
            konfigurasi=ring.get("konfigurasi"),
            dibuat_pada=str(payload.get("dibuat_pada", "")),
            path=path,
        )


@dataclass
class PeristiwaHari:
    hari: int
    log: dict[str, Any]
    jumlah: dict[str, int]
    ukuran: dict[str, float]
    korban: int = 0
    kategori_korban: str | None = None
    kategori_pemangsa: str | None = None
    sortir: bool = False
    pakan_cukup: bool = True


def tingkat_risiko(skor: float) -> tuple[str, float]:
    if skor < 0.03:
        return "Rendah", min(1.0, skor / 0.15)
    if skor < 0.08:
        return "Sedang", min(1.0, skor / 0.15)
    return "Tinggi", min(1.0, skor / 0.15)


class SesiSimulasi:
    def __init__(self, cfg: KonfigurasiSimulasi) -> None:
        self.cfg = replace(cfg)
        self.engine = bangun_engine(self.cfg)
        self.hari = 0
        self.durasi = self.cfg.durasi_hari
        self.jumlah_awal = {i.kategori: i.jumlah for i in self.engine.populasi}
        self.ukuran_awal = {i.kategori: i.ukuran_rata2 for i in self.engine.populasi}

    def jumlah_sekarang(self) -> dict[str, int]:
        return {i.kategori: i.jumlah for i in self.engine.populasi}

    def ukuran_sekarang(self) -> dict[str, float]:
        return {i.kategori: i.ukuran_rata2 for i in self.engine.populasi}

    @property
    def selesai(self) -> bool:
        return self.hari >= self.durasi or sum(self.jumlah_sekarang().values()) <= 1

    def risiko_sekarang(self) -> float:
        e = self.engine
        aktif = [i for i in e.populasi if i.jumlah > 0]
        if len(aktif) < 2:
            return 0.0
        terbesar = max(aktif, key=lambda x: x.ukuran_rata2)
        terkecil = min(aktif, key=lambda x: x.ukuran_rata2)
        rasio = terbesar.ukuran_rata2 / max(0.1, terkecil.ukuran_rata2)
        if terbesar is terkecil or rasio < e.AMBANG_RASIO_KANIBAL:
            return 0.0
        pakan = e.strategi.evaluasi_kecukupan_pakan(e.populasi, max(1, self.hari + 1))
        return ((rasio - e.AMBANG_RASIO_KANIBAL + 0.15)
                * terbesar.hitung_kerentanan_kanibal()
                * max(0.5, min(2.5, e.kolam.kepadatan_saat_ini))
                * (1.0 if pakan else 2.5)
                * max(0.1, e.kolam.hitung_faktor_lingkungan())
                * e.sensitivitas_kanibal)

    def langkah(self) -> PeristiwaHari:
        if self.selesai:
            raise InputTidakValidError("Simulasi sudah selesai.", field="hari_ke")
        sebelum = self.jumlah_sekarang()
        ukuran_sebelum = self.ukuran_sekarang()
        aktif = [k for k, v in ukuran_sebelum.items() if sebelum.get(k, 0) > 0]

        self.hari += 1
        log = self.engine.jalankan_hari(self.hari)
        sesudah = self.jumlah_sekarang()

        korban_kat = None
        if int(log["korban_kanibal"]) > 0:
            korban_kat = max(sebelum, key=lambda k: sebelum[k] - sesudah.get(k, 0))
        pemangsa = max(aktif, key=lambda k: ukuran_sebelum[k]) if aktif else None
        sortir = str(log["catatan_strategi"]).startswith("Sortir dijalankan")

        ev = PeristiwaHari(
            hari=self.hari, log=log, jumlah=sesudah, ukuran=self.ukuran_sekarang(),
            korban=int(log["korban_kanibal"]), kategori_korban=korban_kat,
            kategori_pemangsa=pemangsa if korban_kat else None, sortir=sortir,
            pakan_cukup=bool(log["pakan_cukup"]))
        return ev

    def jalankan_semua(self) -> None:
        while not self.selesai:
            self.langkah()

    def hasil(self) -> HasilSimulasi:
        ring = self.engine.buat_ringkasan()
        ring.update({
            "nama_skenario": self.cfg.nama_skenario,
            "strategi_ringkas": self.cfg.ringkas_strategi(),
            "jumlah_awal_kategori": self.jumlah_awal,
            "ukuran_awal_kategori": self.ukuran_awal,
            "konfigurasi": asdict(self.cfg),
        })
        return HasilSimulasi(
            nama=self.cfg.nama_skenario, ringkasan=ring,
            riwayat=[dict(h) for h in self.engine.riwayat_harian],
            konfigurasi=asdict(self.cfg),
            dibuat_pada=datetime.now().isoformat(timespec="seconds"))


class PenyimpananHasil:
    def __init__(self, folder: str = "data_simulasi") -> None:
        self.repo = SimulasiRepository(folder)

    def simpan(self, hasil: HasilSimulasi) -> Path:
        stempel = datetime.now().strftime("%Y%m%d-%H%M%S")
        path = self.repo.simpan_json(f"{stempel}_{hasil.nama}", hasil.ringkasan, hasil.riwayat)
        hasil.path = path
        return path

    def daftar(self) -> list[HasilSimulasi]:
        hasil: list[HasilSimulasi] = []
        for p in self.repo.daftar_simpanan():
            try:
                hasil.append(HasilSimulasi.dari_payload(self.repo.muat_json(p), p))
            except (OSError, ValueError, KeyError):
                continue
        hasil.sort(key=lambda h: h.dibuat_pada, reverse=True)
        return hasil

    def ekspor_csv(self, hasil: HasilSimulasi) -> Path:
        nama = hasil.path.stem if hasil.path else f"{hasil.nama}"
        return self.repo.ekspor_csv(nama, hasil.riwayat)
