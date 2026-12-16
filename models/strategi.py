"""Strategi pengelolaan pakan & penyortiran (grading) berbasis rujukan akuakultur.

Rujukan:
- Mwangi et al. (2020): penyortiran tiap 2 minggu (14 hari) menghasilkan bobot akhir
  tertinggi (51,72 g) dan FCR terbaik (1,21) dibanding 4 minggu (1,42) dan tanpa sortir (1,81).
- Baras & Jobling (2002) / Hecht & Appelbaum (1988): penyortiran dilakukan untuk menjaga
  rasio panjang individu terbesar terhadap terkecil <= 1.40x guna mencegah kanibalisme.
- Dosis pakan harian fase pendederan-pembesaran awal lele: ~5.5% biomassa/hari (cukup)
  vs ~2.5% biomassa/hari (defisit).
"""

import math
from abc import ABC, abstractmethod

from models.exceptions import InputTidakValidError
from models.lele import Lele, LeleBongsor


class StrategiBudidaya(ABC):
    """Kontrak dasar strategi pengelolaan harian pada simulasi."""

    RASIO_PAKAN_CUKUP = 0.055  # 5.5% dari total biomassa per hari (fase benih-pembesaran awal)
    RASIO_PAKAN_DEFISIT = 0.025  # 2.5% dari total biomassa per hari (pakan kurang)

    def __init__(self, nama_strategi: str) -> None:
        if not nama_strategi or not nama_strategi.strip():
            raise InputTidakValidError("Nama strategi tidak boleh kosong.", field="nama_strategi")
        self.nama_strategi = nama_strategi.strip()
        self.total_tersortir: int = 0

    def hitung_pakan_harian_gram(self, populasi: list[Lele], pakan_cukup: bool) -> float:
        """Menghitung kebutuhan pakan harian (gram) berdasarkan persentase biomassa aktif."""
        total_biomassa = sum(ikan.hitung_biomassa_gram() for ikan in populasi if ikan.jumlah > 0)
        rasio = self.RASIO_PAKAN_CUKUP if pakan_cukup else self.RASIO_PAKAN_DEFISIT
        return total_biomassa * rasio

    @abstractmethod
    def evaluasi_kecukupan_pakan(self, populasi: list[Lele], hari_ke: int) -> bool:
        """Menentukan apakah pakan pada hari_ke terpenuhi (True) atau defisit (False)."""

    @abstractmethod
    def terapkan_strategi(self, populasi: list[Lele], hari_ke: int) -> str:
        """Menjalankan aksi pengelolaan harian dan mengembalikan log singkat."""


class StrategiTanpaIntervensi(StrategiBudidaya):
    """Skenario tanpa grading rutin: kesenjangan ukuran berkembang alami sesuai pakan."""

    def __init__(self, pakan_cukup: bool = True) -> None:
        super().__init__("Tanpa Intervensi / Alami")
        self.pakan_cukup = bool(pakan_cukup)

    def evaluasi_kecukupan_pakan(self, populasi: list[Lele], hari_ke: int) -> bool:
        return self.pakan_cukup

    def terapkan_strategi(self, populasi: list[Lele], hari_ke: int) -> str:
        return "Tidak ada intervensi sortir."


class StrategiSortirRutin(StrategiBudidaya):
    """Skenario grading berkala: memisahkan shooters (LeleBongsor) saat rasio ukuran >= 1.40x."""

    def __init__(
        self,
        interval_hari: int = 14,
        ambang_rasio_ukuran: float = 1.40,
        pakan_cukup: bool = True,
    ) -> None:
        super().__init__(f"Sortir Rutin (Setiap {interval_hari} Hari)")
        if interval_hari < 1:
            raise InputTidakValidError("Interval sortir minimal 1 hari.", field="interval_hari")
        if not math.isfinite(ambang_rasio_ukuran) or ambang_rasio_ukuran <= 1.0:
            raise InputTidakValidError(
                "Ambang rasio ukuran sortir harus lebih dari 1.0 (rujukan kritis: 1.40).",
                field="ambang_rasio_ukuran",
            )
        self.interval_hari = int(interval_hari)
        self.ambang_rasio_ukuran = float(ambang_rasio_ukuran)
        self.pakan_cukup = bool(pakan_cukup)

    def evaluasi_kecukupan_pakan(self, populasi: list[Lele], hari_ke: int) -> bool:
        return self.pakan_cukup

    def terapkan_strategi(self, populasi: list[Lele], hari_ke: int) -> str:
        if hari_ke < 1:
            raise InputTidakValidError("Nomor hari simulasi minimal 1.", field="hari_ke")
        if hari_ke % self.interval_hari != 0:
            return "Pemantauan rutin (bukan jadwal sortir)."

        aktif = [ikan for ikan in populasi if ikan.jumlah > 0]
        if len(aktif) < 2:
            return "Jadwal sortir tiba, tetapi kurang dari 2 kategori aktif."

        ukuran_max = max(ikan.ukuran_rata2 for ikan in aktif)
        ukuran_min = min(ikan.ukuran_rata2 for ikan in aktif)
        rasio = ukuran_max / max(0.1, ukuran_min)

        if rasio >= self.ambang_rasio_ukuran:
            # Grading realistis: memisahkan kelompok bongsor (shooters) ke petak terpisah
            dipindah = 0
            for ikan in aktif:
                if isinstance(ikan, LeleBongsor) and ikan.jumlah > 0:
                    dipindah += ikan.jumlah
                    self.total_tersortir += ikan.jumlah
                    ikan.ubah_jumlah(-ikan.jumlah)
            if dipindah > 0:
                return (
                    f"Sortir dijalankan (rasio {rasio:.2f}x >= {self.ambang_rasio_ukuran:.2f}x): "
                    f"{dipindah} ekor LeleBongsor dipisah ke petak pembesaran."
                )
            return f"Sortir dijalankan (rasio {rasio:.2f}x), populasi sudah terpisah."

        return f"Jadwal sortir dicek, rasio ukuran ({rasio:.2f}x) masih aman (< {self.ambang_rasio_ukuran:.2f}x)."


class StrategiPakanBertahap(StrategiBudidaya):
    """Skenario transisi kecukupan pakan dari fase awal ke fase berikutnya."""

    def __init__(self, hari_transisi: int = 10, pakan_awal_cukup: bool = False) -> None:
        super().__init__(f"Pakan Bertahap (Transisi Hari ke-{hari_transisi})")
        if hari_transisi < 1:
            raise InputTidakValidError("Hari transisi pakan minimal hari ke-1.", field="hari_transisi")
        self.hari_transisi = int(hari_transisi)
        self.pakan_awal_cukup = bool(pakan_awal_cukup)

    def evaluasi_kecukupan_pakan(self, populasi: list[Lele], hari_ke: int) -> bool:
        if hari_ke < 1:
            raise InputTidakValidError("Nomor hari simulasi minimal 1.", field="hari_ke")
        return True if hari_ke >= self.hari_transisi else self.pakan_awal_cukup

    def terapkan_strategi(self, populasi: list[Lele], hari_ke: int) -> str:
        status = "pakan penuh (5.5% biomassa)" if self.evaluasi_kecukupan_pakan(populasi, hari_ke) else "pakan terbatas (2.5% biomassa)"
        return f"Pola pakan bertahap aktif ({status})."