"""Hierarki kategori ukuran lele berdasarkan fenomena heterogenitas ukuran (Clarias spp.).

Rujukan:
- Hecht & Appelbaum (1988); Baras & Jobling (2002) tentang shooters/jumpers vs. runts.
- Panduan Teknis KKP / Minapoli: tebar benih 5-9 cm mencapai ukuran konsumsi (~20-25 cm)
  dalam 40-80 hari (laju pertumbuhan panjang normal ~0.20-0.25 cm/hari).
- Hubungan Panjang-Bobot (Froese, 2006; studi Clarias gariepinus): W (gram) = (K / 100) * L^3
  dengan faktor kondisi K ~ 1.0.
"""

import math
from abc import ABC, abstractmethod

from models.exceptions import InputTidakValidError


class Lele(ABC):
    """Kelas abstrak kelompok ukuran lele; input ukuran bebas selama > 0."""

    FAKTOR_KONDISI_K = 1.0  # Faktor kondisi standar Clarias gariepinus (K ~ 1.0)

    def __init__(self, kategori: str, jumlah: int, ukuran_rata2: float) -> None:
        if jumlah < 0:
            raise InputTidakValidError("Jumlah ikan tidak boleh negatif.", field="jumlah")
        if not math.isfinite(ukuran_rata2) or ukuran_rata2 <= 0:
            raise InputTidakValidError(
                "Ukuran rata-rata ikan harus lebih dari 0.", field="ukuran_rata2_cm")

        self.kategori = kategori
        self._jumlah = int(jumlah)
        self.ukuran_rata2 = float(ukuran_rata2)  # satuan: cm

    @property
    def jumlah(self) -> int:
        return self._jumlah

    def ubah_jumlah(self, selisih: int) -> int:
        """Mengubah jumlah ikan dengan batas bawah 0 agar populasi tidak negatif."""
        self._jumlah = max(0, self._jumlah + int(selisih))
        return self._jumlah

    def hitung_bobot_rata2_gram(self) -> float:
        """Mengestimasi bobot individu rata-rata (gram) dari panjang (cm): W = (K/100) * L^3."""
        return (self.FAKTOR_KONDISI_K / 100.0) * (self.ukuran_rata2 ** 3)

    def hitung_biomassa_gram(self) -> float:
        """Menghitung total biomassa kelompok ini dalam gram."""
        return self._jumlah * self.hitung_bobot_rata2_gram()

    @abstractmethod
    def tumbuh(self, pakan_cukup: bool, faktor_pertumbuhan: float = 1.0) -> None:
        """Memperbarui panjang rata-rata harian (cm/hari) berdasarkan pakan dan wadah."""

    @abstractmethod
    def hitung_kerentanan_kanibal(self) -> float:
        """Mengembalikan bobot kecenderungan/dominasi kanibalisme pada kelompok ini."""


class LeleBongsor(Lele):
    """Kelompok tumbuh cepat (shooters) dengan laju ~0.30 cm/hari saat pakan cukup."""

    def __init__(self, jumlah: int, ukuran_rata2: float) -> None:
        super().__init__("LeleBongsor", jumlah, ukuran_rata2)

    def tumbuh(self, pakan_cukup: bool, faktor_pertumbuhan: float = 1.0) -> None:
        if self.jumlah <= 0:
            return
        laju_dasar = 0.30 if pakan_cukup else 0.06
        faktor_efektif = max(0.1, faktor_pertumbuhan)
        self.ukuran_rata2 += laju_dasar * faktor_efektif

    def hitung_kerentanan_kanibal(self) -> float:
        return 0.8 if self.jumlah > 0 else 0.0


class LeleNormal(Lele):
    """Kelompok ukuran utama kohort budidaya dengan laju ~0.22 cm/hari saat pakan cukup."""

    def __init__(self, jumlah: int, ukuran_rata2: float) -> None:
        super().__init__("LeleNormal", jumlah, ukuran_rata2)

    def tumbuh(self, pakan_cukup: bool, faktor_pertumbuhan: float = 1.0) -> None:
        if self.jumlah <= 0:
            return
        laju_dasar = 0.22 if pakan_cukup else 0.04
        faktor_efektif = max(0.1, faktor_pertumbuhan)
        self.ukuran_rata2 += laju_dasar * faktor_efektif

    def hitung_kerentanan_kanibal(self) -> float:
        return 0.4 if self.jumlah > 0 else 0.0


class LeleKuntet(Lele):
    """Kelompok pertumbuhan tertinggal (runts) dengan laju ~0.11 cm/hari saat pakan cukup."""

    def __init__(self, jumlah: int, ukuran_rata2: float) -> None:
        super().__init__("LeleKuntet", jumlah, ukuran_rata2)

    def tumbuh(self, pakan_cukup: bool, faktor_pertumbuhan: float = 1.0) -> None:
        if self.jumlah <= 0:
            return
        laju_dasar = 0.11 if pakan_cukup else 0.02
        faktor_efektif = max(0.1, faktor_pertumbuhan)
        self.ukuran_rata2 += laju_dasar * faktor_efektif

    def hitung_kerentanan_kanibal(self) -> float:
        return 0.1 if self.jumlah > 0 else 0.0