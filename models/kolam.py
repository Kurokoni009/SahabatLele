from abc import ABC, abstractmethod
from models.exceptions import ValueError

class Kolam(ABC):
    def __init__(self, jenis_kolam: str, kapasitas_maks: int, kepadatan_saat_ini: float = 0.0) -> None:
        if kapasitas_maks <= 0:
            raise ValueError("Kapasitas maksimum harus lebih besar dari 0.", "kapasitas_maks")
        if kepadatan_saat_ini < 0:
            raise ValueError("Kepadatan saat ini tidak boleh negatif.", "kepadatan_saat_ini")
        self._jenis_kolam = jenis_kolam
        self._kapasitas_maks = kapasitas_maks
        self.kepadatan_saat_ini = kepadatan_saat_ini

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
            raise ValueError("Kepadatan kolam tidak boleh bernilai negatif", field="kepadatan_saat_ini")
        self._kepadatan_saat_ini = float(nilai)

    def perbarui_kepadatan(self, total_populasi: int) -> float:
        if total_populasi < 0:
            raise ValueError("Total populasi tidak boleh negatif", field="total_populasi")
        self._kepadatan_saat_ini = total_populasi / self._kapasitas_maks
        return self._kepadatan_saat_ini

    @abstractmethod
    def hitung_faktor_lingkungan(self) -> float:
        raise NotImplementedError


class KolamTerpal(Kolam):
    def __init__(self, kapasitas_maks: int = 1000, kepadatan_saat_ini: float = 0.0) -> None:
        super().__init__("Kolam Terpal", kapasitas_maks, kepadatan_saat_ini)

    def hitung_faktor_lingkungan(self) -> float:
        return 1.0

class KolamBeton(Kolam):
    def __init__(self, kapasitas_maks: int= 1000, kepadatan_saat_ini: float = 0.0) -> None:
        super().__init__("Kolam Beton", kapasitas_maks, kepadatan_saat_ini)

    def hitung_faktor_lingkungan(self) -> float:
        return 1.0
class KolamTanah(Kolam):
    def __init__(self, kapasitas_maks: int = 1000, kepadatan_saat_ini: float = 0.0) -> None:
        super().__init__("Kolam Tanah", kapasitas_maks, kepadatan_saat_ini)

    def hitung_faktor_lingkungan(self) -> float:
        return 1.0