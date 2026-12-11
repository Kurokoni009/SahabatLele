"""Hierarki model wadah budidaya (Kolam) dengan validasi minimal dan faktor lingkungan."""

from abc import ABC, abstractmethod

from models.exceptions import InputTidakValidError


class Kolam(ABC):
    """Kelas abstrak dasar wadah budidaya; kepadatan boleh > 1.0 untuk uji padat tebar tinggi."""

    def __init__(self, jenis_kolam: str, kapasitas_maks: int, kepadatan_saat_ini: float = 0.0) -> None:
        if kapasitas_maks <= 0:
            raise InputTidakValidError("Kapasitas maksimal kolam harus lebih dari 0.", field="kapasitas_maks")
        if kepadatan_saat_ini < 0:
            raise InputTidakValidError("Kepadatan kolam tidak boleh negatif.", field="kepadatan_saat_ini")

        self._jenis_kolam = jenis_kolam
        self._kapasitas_maks = int(kapasitas_maks)
        self._kepadatan_saat_ini = float(kepadatan_saat_ini)

    @property
    def jenis_kolam(self) -> str:
        return self._jenis_kolam

    @property
    def kapasitas_maks(self) -> int:
        return self._kapasitas_maks

    @property
    def kepadatan_saat_ini(self) -> float:
        return self._kepadatan_saat_ini

    @kepadatan_saat_ini.setter
    def kepadatan_saat_ini(self, nilai: float) -> None:
        if nilai < 0:
            raise InputTidakValidError("Kepadatan kolam tidak boleh negatif.", field="kepadatan_saat_ini")
        self._kepadatan_saat_ini = float(nilai)

    def perbarui_kepadatan(self, total_populasi: int) -> float:
        """Menghitung rasio populasi terhadap kapasitas (diizinkan > 1.0 sesuai skenario)."""
        if total_populasi < 0:
            raise InputTidakValidError("Total populasi tidak boleh negatif.", field="total_populasi")
        self._kepadatan_saat_ini = total_populasi / self._kapasitas_maks
        return self._kepadatan_saat_ini

    @abstractmethod
    def hitung_faktor_lingkungan(self) -> float:
        """Mengembalikan pengali kondisi wadah/lingkungan (acuan realitas & skenario pengguna)."""


class KolamTerpal(Kolam):
    def __init__(self, kapasitas_maks: int = 1000, kepadatan_saat_ini: float = 0.0) -> None:
        super().__init__("Kolam Terpal", kapasitas_maks, kepadatan_saat_ini)

    def hitung_faktor_lingkungan(self) -> float:
        # Acuan netral awal; dapat disesuaikan sesuai asumsi kondisi wadah pada skenario
        return 1.0


class KolamBeton(Kolam):
    def __init__(self, kapasitas_maks: int = 1000, kepadatan_saat_ini: float = 0.0) -> None:
        super().__init__("Kolam Beton", kapasitas_maks, kepadatan_saat_ini)

    def hitung_faktor_lingkungan(self) -> float:
        return 1.0


class KolamTanah(Kolam):
    def __init__(self, kapasitas_maks: int = 1000, kepadatan_saat_ini: float = 0.0) -> None:
        super().__init__("Kolam Tanah", kapasitas_maks, kepadatan_saat_ini)

    def hitung_faktor_lingkungan(self) -> float:
        return 1.0