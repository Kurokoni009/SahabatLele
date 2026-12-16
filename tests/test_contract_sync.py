import csv
import tempfile
import unittest

from engine.simulator import SimulatorEngine
from models.exceptions import InputTidakValidError
from models.kolam import KolamTerpal
from models.lele import LeleBongsor, LeleNormal
from models.strategi import StrategiSortirRutin, StrategiTanpaIntervensi
from storage.repository import SimulasiRepository
from ui.controller import KonfigurasiSimulasi, bangun_engine, validasi


class ContractSyncTests(unittest.TestCase):
    def test_controller_defaults_and_pond_area(self):
        cfg = KonfigurasiSimulasi()
        self.assertEqual(cfg.ukuran_bongsor, 6.5)
        self.assertEqual(cfg.ukuran_normal, 5.5)
        self.assertEqual(cfg.ukuran_kuntet, 4.8)
        self.assertLess(cfg.ukuran_bongsor / cfg.ukuran_kuntet, 1.40)
        self.assertEqual(cfg.interval_sortir, 14)
        self.assertEqual(cfg.ambang_rasio_ukuran, 1.40)
        self.assertEqual(cfg.sensitivitas, 0.04)

        engine = bangun_engine(cfg)
        self.assertEqual(engine.kolam.luas_m2, cfg.luas_m2)
        self.assertEqual(engine.sensitivitas_kanibal, 0.04)
        self.assertEqual(engine.strategi.interval_hari, 14)
        self.assertEqual(engine.strategi.ambang_rasio_ukuran, 1.40)

    def test_daily_and_summary_keys_follow_model_contract(self):
        cfg = KonfigurasiSimulasi(
            jumlah_bibit=60,
            luas_m2=1.0,
            interval_sortir=1,
            durasi_hari=4,
        )
        engine = bangun_engine(cfg)
        history = engine.jalankan_simulasi(cfg.durasi_hari)

        day = history[0]
        self.assertIn("total_populasi_kolam", day)
        self.assertIn("total_tersortir", day)
        self.assertIn("kepadatan_rasio", day)
        self.assertIn("kepadatan_ekor_m2", day)
        self.assertIn("pakan_harian_g", day)
        self.assertIn("ukuran_rata2_cm", day["detail_kategori"]["LeleNormal"])
        self.assertIn("bobot_rata2_g", day["detail_kategori"]["LeleNormal"])

        summary = engine.buat_ringkasan()
        self.assertGreater(summary["populasi_tersortir"], 0)
        self.assertEqual(
            summary["total_populasi_hidup"],
            summary["populasi_akhir_kolam"] + summary["populasi_tersortir"],
        )
        self.assertEqual(summary["luas_m2"], 1.0)
        self.assertGreaterEqual(summary["total_pakan_kg"], 0)
        self.assertEqual(summary["total_pakan_kg"], round(engine.total_pakan_gram / 1000, 3))
        self.assertEqual(summary["fcr"], round(engine.hitung_fcr(), 2))

    def test_csv_exports_new_daily_and_category_fields(self):
        engine = bangun_engine(KonfigurasiSimulasi(jumlah_bibit=60, luas_m2=1.0))
        history = engine.jalankan_simulasi(1)
        with tempfile.TemporaryDirectory() as folder:
            path = SimulasiRepository(folder).ekspor_csv("hasil", history)
            with path.open(newline="", encoding="utf-8") as file:
                reader = csv.DictReader(file)
                self.assertIn("total_populasi_kolam", reader.fieldnames)
                self.assertIn("total_populasi_hidup", reader.fieldnames)
                self.assertIn("kepadatan_ekor_m2", reader.fieldnames)
                self.assertIn("pakan_harian_g", reader.fieldnames)
                self.assertIn("LeleNormal_ukuran_rata2_cm", reader.fieldnames)
                row = next(reader)
                self.assertEqual(
                    int(row["total_populasi_hidup"]),
                    int(row["total_populasi_kolam"]) + int(row["total_tersortir"]),
                )

    def test_ratio_threshold_is_validated(self):
        with self.assertRaises(InputTidakValidError) as error:
            validasi(KonfigurasiSimulasi(ambang_rasio_ukuran=1.0))
        self.assertEqual(error.exception.field, "ambang_rasio_ukuran")
        with self.assertRaises(InputTidakValidError):
            validasi(KonfigurasiSimulasi(ambang_rasio_ukuran=float("nan")))

    def test_model_constructors_report_non_finite_inputs(self):
        with self.assertRaises(InputTidakValidError):
            KolamTerpal(luas_m2=float("nan"))
        with self.assertRaises(InputTidakValidError):
            LeleNormal(2, float("nan"))
        with self.assertRaises(InputTidakValidError):
            StrategiSortirRutin(ambang_rasio_ukuran=float("nan"))
        with self.assertRaises(InputTidakValidError):
            SimulatorEngine(
                KolamTerpal(),
                [LeleBongsor(1, 8.0), LeleNormal(1, 6.0)],
                StrategiTanpaIntervensi(),
                sensitivitas_kanibal=float("nan"),
            )


if __name__ == "__main__":
    unittest.main()
