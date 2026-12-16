import csv
from datetime import datetime
import json
from pathlib import Path
from typing import Any

from models.exceptions import InputTidakValidError


class SimulasiRepository:
    def __init__(self, folder_data: str = "data_simulasi") -> None:
        self.folder_data = Path(folder_data)
        self.folder_data.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _bersihkan_nama_berkas(nama_berkas: str) -> str:
        bersih = "".join(ch if ch.isalnum() or ch in ("-", "_") else "_" for ch in nama_berkas.strip())
        if not bersih:
            raise InputTidakValidError("Nama berkas simpanan tidak boleh kosong.", field="nama_berkas")
        return bersih

    def simpan_json(
        self,
        nama_berkas: str,
        ringkasan: dict[str, Any],
        riwayat_harian: list[dict[str, Any]],
    ) -> Path:
        nama_aman = self._bersihkan_nama_berkas(nama_berkas)
        payload = {
            "dibuat_pada": datetime.now().isoformat(timespec="seconds"),
            "ringkasan": ringkasan,
            "riwayat_harian": riwayat_harian,
        }
        target = self.folder_data / f"{nama_aman}.json"
        target.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        return target

    def muat_json(self, path_berkas: str | Path) -> dict[str, Any]:
        berkas = Path(path_berkas)
        if not berkas.exists():
            raise FileNotFoundError(f"Berkas simulasi tidak ditemukan: {berkas}")
        return json.loads(berkas.read_text(encoding="utf-8"))

    def daftar_simpanan(self) -> list[Path]:
        return sorted(self.folder_data.glob("*.json"))

    def ekspor_csv(self, nama_berkas: str, riwayat_harian: list[dict[str, Any]]) -> Path:
        if not riwayat_harian:
            raise InputTidakValidError("Riwayat harian kosong, tidak ada data untuk diekspor.", field="riwayat_harian")

        nama_aman = self._bersihkan_nama_berkas(nama_berkas)
        target = self.folder_data / f"{nama_aman}.csv"

        kategori = ("LeleBongsor", "LeleNormal", "LeleKuntet")
        kolom = [
            "hari",
            "total_populasi_kolam",
            "total_tersortir",
            "total_populasi_hidup",
            "kepadatan_rasio",
            "kepadatan_ekor_m2",
            "pakan_cukup",
            "pakan_harian_g",
            "korban_kanibal",
            "survival_rate",
            "catatan_strategi",
        ]
        for nama in kategori:
            kolom.extend((
                f"{nama}_jumlah",
                f"{nama}_ukuran_rata2_cm",
                f"{nama}_bobot_rata2_g",
            ))
        with target.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=kolom, extrasaction="ignore")
            writer.writeheader()
            for hari in riwayat_harian:
                tersortir = int(hari["total_tersortir"])
                baris = {
                    "hari": hari["hari"],
                    "total_populasi_kolam": hari["total_populasi_kolam"],
                    "total_tersortir": tersortir,
                    "total_populasi_hidup": int(hari["total_populasi_kolam"]) + tersortir,
                    "kepadatan_rasio": hari["kepadatan_rasio"],
                    "kepadatan_ekor_m2": hari["kepadatan_ekor_m2"],
                    "pakan_cukup": hari["pakan_cukup"],
                    "pakan_harian_g": hari["pakan_harian_g"],
                    "korban_kanibal": hari["korban_kanibal"],
                    "survival_rate": hari["survival_rate"],
                    "catatan_strategi": hari["catatan_strategi"],
                }
                detail = hari["detail_kategori"]
                for nama in kategori:
                    ikan = detail.get(nama, {})
                    baris[f"{nama}_jumlah"] = ikan.get("jumlah", 0)
                    baris[f"{nama}_ukuran_rata2_cm"] = ikan.get("ukuran_rata2_cm", "")
                    baris[f"{nama}_bobot_rata2_g"] = ikan.get("bobot_rata2_g", "")
                writer.writerow(baris)

        return target