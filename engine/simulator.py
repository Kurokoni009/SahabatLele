from models.exceptions import InputTidakValidError, ValueError
from models.kolam import Kolam
from models.lele import Lele, LeleBongsor, LeleKuntet, LeleNormal
from models.strategi import StrategiBudidaya


class SimulatorEngine:
    def __init__(
        self,
        kolam: Kolam,
        populasi: list[Lele],
        strategi: StrategiBudidaya,
        sensitivitas_kanibal: float = 0.05,
        sensivitas_kanibal: float | None = None,
    ) -> None:
        if sensivitas_kanibal is not None:
            sensitivitas_kanibal = sensivitas_kanibal
        if not populasi:
            raise ValueError("Populasi awal tidak boleh kosong", field="populasi")
        total_awal = sum(ikan.jumlah for ikan in populasi)
        if total_awal < 2:
            raise ValueError("Total bibit awal minimal 2 ekor", field="populasi")
        if sensitivitas_kanibal < 0:
            raise ValueError("Sensitivitas kanibalisme tidak boleh negatif", field="sensitivitas_kanibal")
        self.kolam = kolam
        self.populasi = populasi
        self.strategi = strategi
        self.sensitivitas_kanibal = float(sensitivitas_kanibal)
        self.populasi_awal = total_awal
        self.riwayat_harian: list[dict[str, object]] = []

        self.kolam.perbarui_kepadatan(self.populasi_awal)

    @staticmethod
    def buat_populasi_dari_total(
        total_bibit: int,
        ukuran_awal: float = 5.0,
        proporsi_bongsor: float = 0.10,
        proporsi_normal: float = 0.75,
        proporsi_kuntet: float = 0.15,
    ) -> list[Lele]:
        if total_bibit < 2:
            raise InputTidakValidError(
                "Total bibit awal minimal 2 ekor agar dinamika populasi dapat disimulasikan.",
                field="total_bibit",
            )

        total_proporsi = proporsi_bongsor + proporsi_normal + proporsi_kuntet
        if total_proporsi <= 0 or any(
            p < 0 for p in (proporsi_bongsor, proporsi_normal, proporsi_kuntet)
        ):
            raise InputTidakValidError(
                "Proporsi kategori harus bernilai non-negatif dan berjumlah > 0.",
                field="proporsi",
            )

        p_bongsor = proporsi_bongsor / total_proporsi
        p_normal = proporsi_normal / total_proporsi

        jml_bongsor = int(total_bibit * p_bongsor)
        jml_normal_sementara = int(total_bibit * p_normal)
        jml_kuntet = max(0, total_bibit - jml_bongsor - jml_normal_sementara)
        jml_normal = total_bibit - jml_bongsor - jml_kuntet

        return [
            LeleBongsor(jumlah=jml_bongsor, ukuran_rata2=ukuran_awal * 1.25),
            LeleNormal(jumlah=jml_normal, ukuran_rata2=ukuran_awal),
            LeleKuntet(jumlah=jml_kuntet, ukuran_rata2=ukuran_awal * 0.75),
        ]

    def _hitung_kanibalisme_harian(
        self,
        pakan_cukup: bool,
        faktor_lingkungan: float,
    ) -> int:
        aktif = [ikan for ikan in self.populasi if ikan.jumlah > 0]
        if len(aktif) < 2:
            return 0

        terbesar = max(aktif, key=lambda x: x.ukuran_rata2)
        terkecil = min(aktif, key=lambda x: x.ukuran_rata2)
        if terbesar is terkecil:
            return 0

        selisih_ukuran = max(0.0, terbesar.ukuran_rata2 - terkecil.ukuran_rata2)
        if selisih_ukuran <= 0.5:
            return 0

        pengali_lapar = 1.0 if pakan_cukup else 1.8
        tekanan_kepadatan = max(0.5, self.kolam.kepadatan_saat_ini)
        skor_kanibal = (
            (selisih_ukuran / max(1.0, terkecil.ukuran_rata2))
            * terkecil.hitung_kerentanan_kanibal()
            * tekanan_kepadatan
            * pengali_lapar
            * max(0.1, faktor_lingkungan)
            * self.sensitivitas_kanibal
        )

        korban = int(round(terkecil.jumlah * min(0.5, skor_kanibal)))
        if korban <= 0 and skor_kanibal >= 0.08 and terkecil.jumlah > 1:
            korban = 1

        jumlah_sebelum = terkecil.jumlah
        terkecil.ubah_jumlah(-korban)
        return jumlah_sebelum - terkecil.jumlah

    def jalankan_hari(self, hari_ke: int) -> dict[str, object]:
        if hari_ke < 1:
            raise InputTidakValidError("Nomor hari simulasi minimal 1.", field="hari_ke")

        total_sekarang = sum(ikan.jumlah for ikan in self.populasi)
        kepadatan = self.kolam.perbarui_kepadatan(total_sekarang)
        faktor_lingkungan = self.kolam.hitung_faktor_lingkungan()

        pakan_cukup = self.strategi.evaluasi_kecukupan_pakan(self.populasi, hari_ke)
        catatan_strategi = self.strategi.terapkan_strategi(self.populasi, hari_ke)

        for ikan in self.populasi:
            ikan.tumbuh(pakan_cukup=pakan_cukup, faktor_lingkungan=faktor_lingkungan)

        korban_kanibal = self._hitung_kanibalisme_harian(pakan_cukup, faktor_lingkungan)
        total_akhir_hari = sum(ikan.jumlah for ikan in self.populasi)
        kepadatan = self.kolam.perbarui_kepadatan(total_akhir_hari)

        detail_kategori = {
            ikan.kategori: {
                "jumlah": ikan.jumlah,
                "ukuran_rata2": round(ikan.ukuran_rata2, 2),
            }
            for ikan in self.populasi
        }

        log_hari: dict[str, object] = {
            "hari": hari_ke,
            "total_populasi": total_akhir_hari,
            "kepadatan": round(kepadatan, 3),
            "pakan_cukup": pakan_cukup,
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
        for hari in range(1, int(total_hari) + 1):
            self.jalankan_hari(hari)
            if sum(ikan.jumlah for ikan in self.populasi) <= 1:
                break
        return self.riwayat_harian

    def hitung_survival_rate(self) -> float:
        if self.populasi_awal <= 0:
            return 0.0
        sisa = sum(ikan.jumlah for ikan in self.populasi)
        return (sisa / self.populasi_awal) * 100.0

    def buat_ringkasan(self) -> dict[str, object]:
        sisa_populasi = sum(ikan.jumlah for ikan in self.populasi)
        total_kanibal = sum(int(item["korban_kanibal"]) for item in self.riwayat_harian)
        return {
            "jenis_kolam": self.kolam.jenis_kolam,
            "kapasitas_maks": self.kolam.kapasitas_maks,
            "strategi": self.strategi.nama_strategi,
            "sensitivitas_kanibal": self.sensitivitas_kanibal,
            "populasi_awal": self.populasi_awal,
            "populasi_akhir": sisa_populasi,
            "total_korban_kanibal": total_kanibal,
            "hari_terjalankan": len(self.riwayat_harian),
            "survival_rate_persen": round(self.hitung_survival_rate(), 2),
        }