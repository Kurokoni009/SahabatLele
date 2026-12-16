"""Hierarki model wadah budidaya (Kolam) dengan parameter kepadatan & faktor lingkungan.

Rujukan:
- Hossain et al. (1998) mengenai pengaruh kepadatan tebar, cahaya, dan shelter terhadap
  agresivitas serta kanibalisme benih Clarias gariepinus.
- Panduan Teknis KKP (SPO Budidaya Ikan Lele di Bak Bulat) untuk skala kapasitas dan
  perbedaan karakteristik kolam terpal, beton, dan tanah.
"""

import math
from abc import ABC, abstractmethod

from models.exceptions import InputTidakValidError


class Kolam(ABC):
    """Kelas abstrak dasar wadah budidaya; kepadatan boleh > 1.0 untuk skenario padat tebar tinggi."""

    def __init__(
        self,
        jenis_kolam: str,
        kapasitas_maks: int,
        luas_m2: float = 10.0,
        kepadatan_saat_ini: float = 0.0,
    ) -> None:
        if kapasitas_maks <= 0:
            raise InputTidakValidError("Kapasitas maksimal kolam harus lebih dari 0.", field="kapasitas_maks")
        if not math.isfinite(luas_m2) or luas_m2 <= 0:
            raise InputTidakValidError("Luas kolam (m2) harus lebih dari 0.", field="luas_m2")
        if not math.isfinite(kepadatan_saat_ini) or kepadatan_saat_ini < 0:
            raise InputTidakValidError("Kepadatan kolam tidak boleh negatif.", field="kepadatan_saat_ini")

        self._jenis_kolam = jenis_kolam
        self._kapasitas_maks = int(kapasitas_maks)
        self._luas_m2 = float(luas_m2)
        self._kepadatan_saat_ini = float(kepadatan_saat_ini)

    @property
    def jenis_kolam(self) -> str:
        return self._jenis_kolam

    @property
    def kapasitas_maks(self) -> int:
        return self._kapasitas_maks

    @property
    def luas_m2(self) -> float:
        return self._luas_m2

    @property
    def kepadatan_saat_ini(self) -> float:
        return self._kepadatan_saat_ini

    @kepadatan_saat_ini.setter
    def kepadatan_saat_ini(self, nilai: float) -> None:
        if not math.isfinite(nilai) or nilai < 0:
            raise InputTidakValidError("Kepadatan kolam tidak boleh negatif.", field="kepadatan_saat_ini")
        self._kepadatan_saat_ini = float(nilai)

    def perbarui_kepadatan(self, total_populasi: int) -> float:
        """Menghitung rasio total_populasi / kapasitas_maks (diizinkan > 1.0 sesuai skenario)."""
        if total_populasi < 0:
            raise InputTidakValidError(
                "Total populasi tidak boleh negatif.", field="total_populasi_kolam")
        self._kepadatan_saat_ini = total_populasi / self._kapasitas_maks
        return self._kepadatan_saat_ini

    def hitung_kepadatan_per_m2(self, total_populasi: int) -> float:
        """Menghitung padat tebar aktual dalam satuan ekor/m2."""
        if total_populasi < 0:
            raise InputTidakValidError(
                "Total populasi tidak boleh negatif.", field="total_populasi_kolam")
        return total_populasi / self._luas_m2

    @abstractmethod
    def hitung_faktor_lingkungan(self) -> float:
        """Mengembalikan pengali risiko stres/visibilitas kanibalisme khas jenis wadah."""

    @abstractmethod
    def hitung_faktor_pertumbuhan(self) -> float:
        """Mengembalikan pengali kestabilan pertumbuhan harian khas jenis wadah."""


class KolamTerpal(Kolam):
    """Wadah budidaya terpal (baseline standar bak bulat KKP = 1.0)."""

    def __init__(
        self,
        kapasitas_maks: int = 1000,
        luas_m2: float = 10.0,
        kepadatan_saat_ini: float = 0.0,
    ) -> None:
        super().__init__("Kolam Terpal", kapasitas_maks, luas_m2, kepadatan_saat_ini)

    def hitung_faktor_lingkungan(self) -> float:
        return 1.0

    def hitung_faktor_pertumbuhan(self) -> float:
        return 1.0


class KolamBeton(Kolam):
    """Wadah budidaya beton (dinding keras & air lebih jernih -> risiko agresi sedikit lebih tinggi)."""

    def __init__(
        self,
        kapasitas_maks: int = 1000,
        luas_m2: float = 10.0,
        kepadatan_saat_ini: float = 0.0,
    ) -> None:
        super().__init__("Kolam Beton", kapasitas_maks, luas_m2, kepadatan_saat_ini)

    def hitung_faktor_lingkungan(self) -> float:
        return 1.15

    def hitung_faktor_pertumbuhan(self) -> float:
        return 0.98


class KolamTanah(Kolam):
    """Wadah budidaya tanah (kekeruhan & substrat alami meredam visibilitas pemangsaan)."""

    def __init__(
        self,
        kapasitas_maks: int = 1000,
        luas_m2: float = 10.0,
        kepadatan_saat_ini: float = 0.0,
    ) -> None:
        super().__init__("Kolam Tanah", kapasitas_maks, luas_m2, kepadatan_saat_ini)

    def hitung_faktor_lingkungan(self) -> float:
        return 0.85

    def hitung_faktor_pertumbuhan(self) -> float:
        return 1.0