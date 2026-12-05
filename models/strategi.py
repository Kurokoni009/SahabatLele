from abc import ABC, abstractmethod

from models.exceptions import ValueError
from models.lele import Lele


class StrategiBudidaya(ABC):
    def __init__(self, nama_strategi: str) -> None:
        if not nama_strategi or not nama_strategi.strip():
            raise ValueError("Nama strategi tidak boleh kosong.", field="nama_strategi")
        self.nama_strategi = nama_strategi.strip()

    @abstractmethod
    def evaluasi_kecukupan_pakan(self, populasi: list[Lele], hari_ke: int) -> bool:
        pass

    @abstractmethod
    def terapkan_strategi(self, populasi: list[Lele], hari_ke: int) -> str:
        pass


class StrategiTanpaIntervensi(StrategiBudidaya):
    def __init__(self, pakan_cukup: bool) -> None:
        super().__init__("Tanpa Intervensi / Alami")
        self.pakan_cukup = bool(pakan_cukup)

    def evaluasi_kecukupan_pakan(self, populasi: list[Lele], hari_ke: int) -> bool:
        return self.pakan_cukup

    def evaluasi_kecakupan_pakan(self, populasi: list[Lele], hari_ke: int) -> bool:
        return self.evaluasi_kecukupan_pakan(populasi, hari_ke)

    def terapkan_strategi(self, populasi: list[Lele], hari_ke: int) -> str:
        return "Tidak ada intervensi sortir."


class StrategiSortirRutin(StrategiBudidaya):
    def __init__(
        self,
        interval_hari: int = 7,
        ambang_selisih_ukuran: float = 3.0,
        pakan_cukup: bool = True,
    ) -> None:
        super().__init__("Sortir Rutin")
        if interval_hari < 1:
            raise ValueError("Interval sortir minimal 1 hari.", field="interval_hari")
        if ambang_selisih_ukuran <= 0:
            raise ValueError(
                "Ambang selisih ukuran sortir harus lebih dari 0.",
                field="ambang_selisih_ukuran",
            )
        self.interval_hari = int(interval_hari)
        self.ambang_selisih_ukuran = float(ambang_selisih_ukuran)
        self.pakan_cukup = bool(pakan_cukup)

    def evaluasi_kecukupan_pakan(self, populasi: list[Lele], hari_ke: int) -> bool:
        return self.pakan_cukup

    def terapkan_strategi(self, populasi: list[Lele], hari_ke: int) -> str:
        if hari_ke % self.interval_hari != 0:
            return "Pemantauan rutin (bukan jadwal sortir)."

        aktif = [ikan for ikan in populasi if ikan.jumlah > 0]
        if len(aktif) < 2:
            return "Jadwal sortir tiba, tetapi hanya tersisa satu kategori aktif."

        ukuran_terbesar = max(ikan.ukuran_rata2 for ikan in aktif)
        ukuran_terkecil = min(ikan.ukuran_rata2 for ikan in aktif)
        selisih = ukuran_terbesar - ukuran_terkecil

        if selisih >= self.ambang_selisih_ukuran:
            rata2_gabungan = sum(ikan.ukuran_rata2 for ikan in aktif) / len(aktif)
            for ikan in aktif:
                ikan.ukuran_rata2 = (ikan.ukuran_rata2 + rata2_gabungan) / 2.0
            return (
                f"Sortir dijalankan (selisih awal {selisih:.2f} "
                f"> ambang {self.ambang_selisih_ukuran:.2f})."
            )

        return (
            "Jadwal sortir dicek, selisih ukuran "
            f"({selisih:.2f}) masih di bawah ambang."
        )


class StrategiPakanBertahap(StrategiBudidaya):
    """Persepsi pengaturan pakan: porsi awal terbatas lalu penuh saat ikan makin besar."""

    def __init__(self, hari_transisi: int = 10, pakan_awal_cukup: bool = False) -> None:
        super().__init__(f"Pakan Bertahap (Transisi Hari ke-{hari_transisi})")
        if hari_transisi < 1:
            raise ValueError(
                "Hari transisi pakan minimal hari ke-1.",
                field="hari_transisi",
            )
        self.hari_transisi = int(hari_transisi)
        self.pakan_awal_cukup = bool(pakan_awal_cukup)

    def evaluasi_kecukupan_pakan(self, populasi: list[Lele], hari_ke: int) -> bool:
        return True if hari_ke >= self.hari_transisi else self.pakan_awal_cukup

    def terapkan_strategi(self, populasi: list[Lele], hari_ke: int) -> str:
        status = (
            "pakan penuh"
            if self.evaluasi_kecukupan_pakan(populasi, hari_ke)
            else "pakan terbatas"
        )
        return f"Pola pakan bertahap aktif ({status})."