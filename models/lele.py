from abc import ABC, abstractmethod
from models.exceptions import ValueError

class Lele(ABC):
    def __init__(self, kategori: str, jumlah: int, ukuran_rata2: float) -> None:
        if jumlah < 0:
            raise ValueError("Jumlah ikan tidak boleh negatif.", field="jumlah")
        if ukuran_rata2 <= 0:
            raise ValueError("Ukuran rata-rata ikan harus lebih dari 0.", field="ukuran_rata2")

        self.kategori = kategori
        self._jumlah = int(jumlah)
        self.ukuran_rata2 = float(ukuran_rata2)

    @property
    def jumlah(self) -> int:
        return self._jumlah

    def ubah_jumlah(self, selisih: int) -> int:
        hasil = self._jumlah + int(selisih)
        self._jumlah = max(0, hasil)
        return self._jumlah

    @abstractmethod
    def tumbuh(self, pakan_cukup: bool, faktor_lingkungan: float = 1.0) -> None:
        pass

    @abstractmethod
    def hitung_kerentanan_kanibal(self) -> float:
        pass

class LeleBongsor(Lele):
    def __init__(self, jumlah: int, ukuran_rata2: float) -> None:
        super().__init__("LeleBongsor", jumlah, ukuran_rata2)

    def tumbuh(self, pakan_cukup: bool, faktor_lingkungan: float = 1.0) -> None:
        if self._jumlah <= 0:
            return
        laju = 1.0 if pakan_cukup else 0.35
        self.ukuran_rata2 += laju * max(0.1, faktor_lingkungan)

    def hitung_kerentanan_kanibal(self) -> float:
        return 0.8 if self._jumlah > 0 else 0.0

class LeleNormal(Lele):
    def __init__(self, jumlah: int, ukuran_rata2: float) -> None:
        super().__init__("LeleNormal", jumlah, ukuran_rata2)

    def tumbuh(self, pakan_cukup: bool, faktor_lingkungan: float = 1.0) -> None:
        if self._jumlah <= 0:
            return
        laju = 0.75 if pakan_cukup else 0.25
        self.ukuran_rata2 += laju * max(0.1, faktor_lingkungan)

    def hitung_kerentanan_kanibal(self) -> float:
        return 0.4 if self._jumlah > 0 else 0.0

class LeleKuntet(Lele):
    def __init__(self, jumlah: int, ukuran_rata2: float) -> None:
        super().__init__("LeleKuntet", jumlah, ukuran_rata2)

    def tumbuh(self, pakan_cukup: bool, faktor_lingkungan: float = 1.0) -> None:
        if self._jumlah <= 0:
            return
        laju = 0.35 if pakan_cukup else 0.1
        self.ukuran_rata2 += laju * max(0.1, faktor_lingkungan)

    def hitung_kerentanan_kanibal(self) -> float:
        return 0.9 if self._jumlah > 0 else 0.0