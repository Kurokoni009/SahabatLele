"""Mesin simulasi harian SahabatLele dengan kalkulasi biologis & FCR berbasis rujukan.

Rujukan utama:
- Mwangi et al. (2020, hlm. 6 & Tabel 1-2): ambang rasio panjang kritis kanibalisme
  (mangsa <= 78% panjang predator / >= 1.28x; target proteksi <= 1.40x) dan pengaruh
  frekuensi grading terhadap FCR serta pertumbuhan.
- Solomon & Okomoda (2012): pengaruh ketersediaan pakan (~5% bobot tubuh) terhadap agresivitas.
- Rumus FCR (OOP_Laporan / PakanPabrik.com): FCR = F / (Wt + D - W0).
"""

from models.exceptions import InputTidakValidError
from models.kolam import Kolam
from models.lele import Lele
from models.strategi import StrategiBudidaya


class SimulatorEngine:
    """Menjalankan loop simulasi harian, mencatat riwayat, FCR, dan ringkasan."""

    AMBANG_RASIO_KANIBAL = 1.40  # Rasio panjang kritis predator/mangsa (Mwangi et al., 2020)

    def __init__(
        self,
        kolam: Kolam,
        populasi: list[Lele],
        strategi: StrategiBudidaya,
        sensitivitas_kanibal: float = 0.04,
    ) -> None:
        if not populasi:
            raise InputTidakValidError("Populasi awal tidak boleh kosong.", field="populasi")

        total_awal = sum(ikan.jumlah for ikan in populasi)
        if total_awal < 2:
            raise InputTidakValidError(
                "Total bibit awal minimal 2 ekor agar interaksi populasi dapat disimulasikan.",
                field="populasi",
            )

        if sensitivitas_kanibal < 0:
            raise InputTidakValidError(
                "Sensitivitas kanibalisme tidak boleh negatif.",
                field="sensitivitas_kanibal",
            )

        self.kolam = kolam
        self.populasi = populasi
        self.strategi = strategi
        self.sensitivitas_kanibal = float(sensitivitas_kanibal)
        self.populasi_awal = total_awal
        self.biomassa_awal_gram = sum(ikan.hitung_biomassa_gram() for ikan in populasi)
        self.total_pakan_gram: float = 0.0
        self.biomassa_mati_gram: float = 0.0
        self.biomassa_tersortir_gram: float = 0.0
        self.riwayat_harian: list[dict[str, object]] = []

        self.kolam.perbarui_kepadatan(self.populasi_awal)

    def _hitung_kanibalisme_harian(self, pakan_cukup: bool, faktor_lingkungan: float) -> int:
        """Menghitung mortalitas kanibalisme harian berdasarkan rasio panjang & defisit pakan."""
        aktif = [ikan for ikan in self.populasi if ikan.jumlah > 0]
        if len(aktif) < 2:
            return 0

        terbesar = max(aktif, key=lambda x: x.ukuran_rata2)
        terkecil = min(aktif, key=lambda x: x.ukuran_rata2)
        if terbesar is terkecil:
            return 0

        rasio_ukuran = terbesar.ukuran_rata2 / max(0.1, terkecil.ukuran_rata2)
        if rasio_ukuran < self.AMBANG_RASIO_KANIBAL:
            return 0

        # Kelebihan rasio di atas ambang kritis 1.40x memicu kanibalisme secara non-linear
        kelebihan_rasio = rasio_ukuran - self.AMBANG_RASIO_KANIBAL
        pengali_pakan = 1.0 if pakan_cukup else 2.5  # Defisit pakan = pemicu terkuat kanibalisme
        tekanan_kepadatan = max(0.5, min(2.5, self.kolam.kepadatan_saat_ini))
        lingkungan_efektif = max(0.1, faktor_lingkungan)

        skor_kanibal = (
            (kelebihan_rasio + 0.15)
            * terbesar.hitung_kerentanan_kanibal()
            * tekanan_kepadatan
            * pengali_pakan
            * lingkungan_efektif
            * self.sensitivitas_kanibal
        )

        # Batas atas mortalitas harian 15% dari kelompok terkecil agar realistis secara biologis
        korban = int(round(terkecil.jumlah * min(0.15, max(0.0, skor_kanibal))))
        if korban <= 0 and skor_kanibal >= 0.02 and terkecil.jumlah > 1:
            korban = 1

        bobot_per_ekor = terkecil.hitung_bobot_rata2_gram()
        jumlah_sebelum = terkecil.jumlah
        terkecil.ubah_jumlah(-korban)
        korban_aktual = jumlah_sebelum - terkecil.jumlah
        self.biomassa_mati_gram += korban_aktual * bobot_per_ekor
        return korban_aktual

    def jalankan_hari(self, hari_ke: int) -> dict[str, object]:
        if hari_ke < 1:
            raise InputTidakValidError("Nomor hari simulasi minimal 1.", field="hari_ke")

        total_sekarang = sum(ikan.jumlah for ikan in self.populasi)
        kepadatan = self.kolam.perbarui_kepadatan(total_sekarang)
        kepadatan_m2 = self.kolam.hitung_kepadatan_per_m2(total_sekarang)
        faktor_lingkungan = self.kolam.hitung_faktor_lingkungan()
        faktor_pertumbuhan = self.kolam.hitung_faktor_pertumbuhan()

        pakan_cukup = self.strategi.evaluasi_kecukupan_pakan(self.populasi, hari_ke)

        biomassa_sebelum_sortir = sum(ikan.hitung_biomassa_gram() for ikan in self.populasi)
        catatan_strategi = self.strategi.terapkan_strategi(self.populasi, hari_ke)
        biomassa_sesudah_sortir = sum(ikan.hitung_biomassa_gram() for ikan in self.populasi)
        if biomassa_sebelum_sortir > biomassa_sesudah_sortir:
            self.biomassa_tersortir_gram += biomassa_sebelum_sortir - biomassa_sesudah_sortir

        pakan_hari_ini = self.strategi.hitung_pakan_harian_gram(self.populasi, pakan_cukup)
        self.total_pakan_gram += pakan_hari_ini

        for ikan in self.populasi:
            ikan.tumbuh(pakan_cukup=pakan_cukup, faktor_pertumbuhan=faktor_pertumbuhan)

        korban_kanibal = self._hitung_kanibalisme_harian(pakan_cukup, faktor_lingkungan)
        total_akhir_hari = sum(ikan.jumlah for ikan in self.populasi)

        detail_kategori = {
            ikan.kategori: {
                "jumlah": ikan.jumlah,
                "ukuran_rata2_cm": round(ikan.ukuran_rata2, 2),
                "bobot_rata2_g": round(ikan.hitung_bobot_rata2_gram(), 2),
            }
            for ikan in self.populasi
        }

        log_hari: dict[str, object] = {
            "hari": hari_ke,
            "total_populasi_kolam": total_akhir_hari,
            "total_tersortir": self.strategi.total_tersortir,
            "kepadatan_rasio": round(kepadatan, 3),
            "kepadatan_ekor_m2": round(kepadatan_m2, 1),
            "pakan_cukup": pakan_cukup,
            "pakan_harian_g": round(pakan_hari_ini, 2),
            "korban_kanibal": korban_kanibal,
            "survival_rate": round(self.hitung_survival_rate(), 2),
            "catatan_strategi": catatan_strategi,
            "detail_kategori": detail_kategori,
        }
        self.riwayat_harian.append(log_hari)
        return log_hari

    def jalankan_simulasi(self, total_hari: int) -> list[dict[str, object]]:
        if total_hari < 1:
            raise InputTidakValidError("Durasi simulasi minimal 1 hari.", field="total_hari")

        self.riwayat_harian.clear()
        self.total_pakan_gram = 0.0
        self.biomassa_mati_gram = 0.0
        self.biomassa_tersortir_gram = 0.0
        for hari in range(1, int(total_hari) + 1):
            self.jalankan_hari(hari)
            if sum(ikan.jumlah for ikan in self.populasi) <= 1 and self.strategi.total_tersortir == 0:
                break
        return self.riwayat_harian

    def hitung_survival_rate(self) -> float:
        """Menghitung persentase bibit hidup (di kolam utama + yang aman tersortir)."""
        if self.populasi_awal <= 0:
            return 0.0
        sisa_hidup = sum(ikan.jumlah for ikan in self.populasi) + self.strategi.total_tersortir
        return (sisa_hidup / self.populasi_awal) * 100.0

    def hitung_fcr(self) -> float:
        """Menghitung FCR sesuai rumus OOP_Laporan: FCR = F / (Wt + D - W0)."""
        biomassa_akhir = sum(ikan.hitung_biomassa_gram() for ikan in self.populasi) + self.biomassa_tersortir_gram
        pertambahan_biomassa = (biomassa_akhir + self.biomassa_mati_gram) - self.biomassa_awal_gram
        if pertambahan_biomassa <= 0:
            return 0.0
        return self.total_pakan_gram / pertambahan_biomassa

    def buat_ringkasan(self) -> dict[str, object]:
        sisa_kolam = sum(ikan.jumlah for ikan in self.populasi)
        total_hidup = sisa_kolam + self.strategi.total_tersortir
        total_kanibal = sum(int(item["korban_kanibal"]) for item in self.riwayat_harian)
        return {
            "jenis_kolam": self.kolam.jenis_kolam,
            "kapasitas_maks": self.kolam.kapasitas_maks,
            "luas_m2": self.kolam.luas_m2,
            "strategi": self.strategi.nama_strategi,
            "sensitivitas_kanibal": self.sensitivitas_kanibal,
            "populasi_awal": self.populasi_awal,
            "populasi_akhir_kolam": sisa_kolam,
            "populasi_tersortir": self.strategi.total_tersortir,
            "total_populasi_hidup": total_hidup,
            "total_korban_kanibal": total_kanibal,
            "total_pakan_kg": round(self.total_pakan_gram / 1000.0, 3),
            "fcr": round(self.hitung_fcr(), 2),
            "hari_terjalankan": len(self.riwayat_harian),
            "survival_rate_persen": round(self.hitung_survival_rate(), 2),
        }