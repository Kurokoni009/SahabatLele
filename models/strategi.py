"""Strategi pengelolaan pakan & penyortiran (grading) untuk skenario simulasi.

Catatan referensi & asumsi:
- Konsep grading berkala untuk menekan kesenjangan ukuran/kanibalisme mengacu secara umum
  pada studi grading Clarias gariepinus (misalnya Mwangi et al., 2020), namun interval,
  ambang ukuran, formula perataan ukuran, dan transisi pakan merupakan parameter asumsi
  simulasi, bukan nilai empiris langsung dari paper.
"""

from abc import ABC, abstractmethod

from models.exceptions import InputTidakValidError
from models.lele import Lele


class StrategiBudidaya(ABC):
    """Kontrak dasar strategi pengelolaan harian pada simulasi."""

    def __init__(self, nama_strategi: str) -> None:
        if not nama_strategi or not nama_strategi.strip():
            raise InputTidakValidError("Nama strategi tidak boleh kosong.", field="nama_strategi")
        self.nama_strategi = nama_strategi.strip()

    @abstractmethod
    def evaluasi_kecukupan_pakan(self, populasi: list[Lele], hari_ke: int) -> bool:
        """Menentukan apakah pakan pada hari_ke terpenuhi (True) atau defisit (False)."""

    @abstractmethod
    def terapkan_strategi(self, populasi: list[Lele], hari_ke: int) -> str:
        """Menjalankan aksi pengelolaan harian dan mengembalikan log singkat."""


class StrategiTanpaIntervensi(StrategiBudidaya):
    """Skenario tanpa grading rutin: kesenjangan ukuran berkembang sesuai pakan & model."""

    def __init__(self, pakan_cukup: bool = True) -> None:
        super().__init__("Tanpa Intervensi / Alami")
        self.pakan_cukup = bool(pakan_cukup)

    def evaluasi_kecukupan_pakan(self, populasi: list[Lele], hari_ke: int) -> bool:
        return self.pakan_cukup

    def terapkan_strategi(self, populasi: list[Lele], hari_ke: int) -> str:
        return "Tidak ada intervensi sortir."


class StrategiSortirRutin(StrategiBudidaya):
    """Skenario grading berkala untuk menekan selisih ukuran antar-kelompok aktif."""

    def __init__(
        self,
        interval_hari: int = 7,
        ambang_selisih_ukuran: float = 3.0,
        pakan_cukup: bool = True,
    ) -> None:
        super().__init__(f"Sortir Rutin (Setiap {interval_hari} Hari)")
        if interval_hari < 1:
            raise InputTidakValidError("Interval sortir minimal 1 hari.", field="interval_hari")
        if ambang_selisih_ukuran <= 0:
            raise InputTidakValidError(
                "Ambang selisih ukuran sortir harus lebih dari 0.",
                field="ambang_selisih_ukuran",
            )
        self.interval_hari = int(interval_hari)
        self.ambang_selisih_ukuran = float(ambang_selisih_ukuran)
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

        selisih = max(ikan.ukuran_rata2 for ikan in aktif) - min(ikan.ukuran_rata2 for ikan in aktif)
        if selisih >= self.ambang_selisih_ukuran:
            # Parameter asumsi: menarik ukuran rata-rata tiap kohort aktif separuh menuju rata-rata kelompok
            rata2_gabungan = sum(ikan.ukuran_rata2 for ikan in aktif) / len(aktif)
            for ikan in aktif:
                ikan.ukuran_rata2 = (ikan.ukuran_rata2 + rata2_gabungan) / 2.0
            return f"Sortir dijalankan (selisih {selisih:.2f} >= ambang {self.ambang_selisih_ukuran:.2f})."

        return f"Jadwal sortir dicek, selisih ukuran ({selisih:.2f}) masih di bawah ambang."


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
        status = "pakan penuh" if self.evaluasi_kecukupan_pakan(populasi, hari_ke) else "pakan terbatas"
        return f"Pola pakan bertahap aktif ({status})."