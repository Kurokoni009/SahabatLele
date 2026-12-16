"""Hierarki kategori ukuran lele berdasarkan fenomena heterogenitas ukuran (Clarias spp.).

Ref: Hecht & Appelbaum (1988); Baras & Jobling (2002) tentang shooters/jumpers vs. runts
serta panduan ukuran benih/sortasi lapangan (KKP / dinas perikanan) sebagai acuan skala.
"""

from abc import ABC, abstractmethod

from models.exceptions import InputTidakValidError


class Lele(ABC):
    """Kelas abstrak kelompok ukuran lele; input ukuran bebas selama > 0."""

    def __init__(self, kategori: str, jumlah: int, ukuran_rata2: float) -> None:
        if jumlah < 0:
            raise InputTidakValidError("Jumlah ikan tidak boleh negatif.", field="jumlah")
        if ukuran_rata2 <= 0:
            raise InputTidakValidError("Ukuran rata-rata ikan harus lebih dari 0.", field="ukuran_rata2")

        self.kategori = kategori
        self._jumlah = int(jumlah)
        self.ukuran_rata2 = float(ukuran_rata2)

    @property
    def jumlah(self) -> int:
        return self._jumlah

    def ubah_jumlah(self, selisih: int) -> int:
        """Mengubah jumlah ikan dengan batas bawah 0 agar populasi tidak negatif."""
        self._jumlah = max(0, self._jumlah + int(selisih))
        return self._jumlah

    @abstractmethod
    def tumbuh(self, pakan_cukup: bool, faktor_lingkungan: float = 1.0) -> None:
        """Memperbarui ukuran rata-rata harian berdasarkan pakan dan kondisi lingkungan."""

    @abstractmethod
    def hitung_kerentanan_kanibal(self) -> float:
        """Mengembalikan bobot kerentanan/peran kanibalisme pada kelompok ukuran ini."""


class LeleBongsor(Lele):
    """Kelompok tumbuh cepat (shooters) yang memicu dominasi ukuran jika tidak disortir.

    Rujukan konsep disparitas ukuran/kanibalisme: Mwangi et al. (2020).
    Angka laju & bobot di bawah merupakan parameter kalibrasi simulasi (satuan: cm/hari).
    """

    def __init__(self, jumlah: int, ukuran_rata2: float) -> None:
        super().__init__("LeleBongsor", jumlah, ukuran_rata2)

    def tumbuh(self, pakan_cukup: bool, faktor_lingkungan: float = 1.0) -> None:
        if self.jumlah <= 0:
            return
        laju_dasar = 1.0 if pakan_cukup else 0.35
        lingkungan_efektif = max(0.1, faktor_lingkungan)
        self.ukuran_rata2 += laju_dasar * lingkungan_efektif

    def hitung_kerentanan_kanibal(self) -> float:
        """Bobot/kecenderungan kanibalisme kohort ini (parameter kalibrasi simulasi)."""
        return 0.8 if self.jumlah > 0 else 0.0


class LeleNormal(Lele):
    """Kelompok ukuran utama kohort budidaya (parameter kalibrasi simulasi)."""

    def __init__(self, jumlah: int, ukuran_rata2: float) -> None:
        super().__init__("LeleNormal", jumlah, ukuran_rata2)

    def tumbuh(self, pakan_cukup: bool, faktor_lingkungan: float = 1.0) -> None:
        if self.jumlah <= 0:
            return
        laju_dasar = 0.75 if pakan_cukup else 0.25
        lingkungan_efektif = max(0.1, faktor_lingkungan)
        self.ukuran_rata2 += laju_dasar * lingkungan_efektif

    def hitung_kerentanan_kanibal(self) -> float:
        return 0.4 if self.jumlah > 0 else 0.0


class LeleKuntet(Lele):
    """Kelompok pertumbuhan tertinggal (runts) yang paling rentan menjadi mangsa kanibalisme."""

    def __init__(self, jumlah: int, ukuran_rata2: float) -> None:
        super().__init__("LeleKuntet", jumlah, ukuran_rata2)

    def tumbuh(self, pakan_cukup: bool, faktor_lingkungan: float = 1.0) -> None:
        if self.jumlah <= 0:
            return
        laju_dasar = 0.35 if pakan_cukup else 0.10
        lingkungan_efektif = max(0.1, faktor_lingkungan)
        self.ukuran_rata2 += laju_dasar * lingkungan_efektif

    def hitung_kerentanan_kanibal(self) -> float:
        return 0.1 if self.jumlah > 0 else 0.0