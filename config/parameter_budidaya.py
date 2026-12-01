from dataclasses import dataclass, field

SUMBER_RUJUKAN_AWAL = {
    "sni_6484_3_2014": "BSN (2014). SNI 6484.3:2014 Ikan lele dumbo (Clarias sp.) - Bagian 3: Produksi induk.",
}


@dataclass(frozen=True)
class RentangNilai:
    minimum: float
    maksimum: float
    satuan: str
    sumber: str


PARAMETER_KUALITAS_AIR: dict[str, RentangNilai] = {
    "suhu": RentangNilai(25.0, 30.0, "°C", "SNI 6484.3:2014 Tabel 1"),
    "ph": RentangNilai(6.5, 8.0, "pH", "SNI 6484.3:2014 Tabel 1"),
    "oksigen_terlarut_min": RentangNilai(3.0, 14.0, "mg/L", "SNI 6484.3:2014 Tabel 1"),
    "kecerahan": RentangNilai(25.0, 30.0, "cm", "SNI 6484.3:2014 Tabel 1"),
    "amoniak_maks": RentangNilai(0.0, 0.1, "mg/L", "SNI 6484.3:2014 Tabel 1"),
}

ACUAN_WADAH_SNI: dict[str, dict[str, object]] = {
    "kolam_tanah": {
        "luas_acuan_m2": 100.0,
        "kedalaman_min_m": 1.0,
        "kedalaman_maks_m": 1.5,
        "sumber": "SNI 6484.3:2014 Pasal 4.1.2",
    },
    "kolam_beton": {
        "luas_acuan_m2": 20.0,
        "kedalaman_min_m": 1.0,
        "kedalaman_maks_m": 1.5,
        "sumber": "SNI 6484.3:2014 Pasal 4.1.2",
    },
}


TAHAPAN_PEMBESARAN_SNI: dict[str, dict[str, object]] = {
    "pembesaran_1": {
        "padat_tebar_min_ekor_m3": 100,
        "padat_tebar_maks_ekor_m3": 150,
        "bobot_awal_g": 5.0,
        "frekuensi_pakan_min_per_hari": 2,
        "frekuensi_pakan_maks_per_hari": 3,
        "metode_pakan": "at satiation",
        "durasi_bulan_min": 2.0,
        "durasi_bulan_maks": 2.5,
        "target_sr_persen": 80.0,
        "bobot_panen_min_g": 100.0,
        "bobot_panen_maks_g": 150.0,
        "sumber": "SNI 6484.3:2014 Tabel 2",
    },
    "pembesaran_2": {
        "padat_tebar_min_ekor_m3": 50,
        "padat_tebar_maks_ekor_m3": 75,
        "bobot_awal_min_g": 100.0,
        "bobot_awal_maks_g": 150.0,
        "frekuensi_pakan_min_per_hari": 2,
        "frekuensi_pakan_maks_per_hari": 3,
        "metode_pakan": "at satiation",
        "durasi_bulan_min": 4.0,
        "durasi_bulan_maks": 5.0,
        "target_sr_min_persen": 80.0,
        "target_sr_maks_persen": 90.0,
        "bobot_panen_min_g": 300.0,
        "bobot_panen_maks_g": 400.0,
        "sumber": "SNI 6484.3:2014 Tabel 2",
    },
    "pembesaran_3": {
        "padat_tebar_min_ekor_m3": 25,
        "padat_tebar_maks_ekor_m3": 50,
        "bobot_awal_min_g": 300.0,
        "bobot_awal_maks_g": 400.0,
        "frekuensi_pakan_min_per_hari": 2,
        "frekuensi_pakan_maks_per_hari": 3,
        "metode_pakan": "at satiation",
        "durasi_bulan_min": 4.0,
        "durasi_bulan_maks": 6.0,
        "target_sr_min_persen": 80.0,
        "target_sr_maks_persen": 90.0,
        "bobot_panen_min_g": 1000.0,
        "sumber": "SNI 6484.3:2014 Tabel 2",
    },
}


PARAMETER_LANJUTAN: dict[str, dict[str, object]] = {
    "kanibalisme": {
        "status": "menunggu_literatur_tambahan",
        "catatan": "Belum tercantum di SNI 6484.3:2014; tambahkan koefisien/ambang selisih ukuran dari jurnal Clarias.",
    },
    "fcr_dan_sortir": {
        "status": "menunggu_literatur_tambahan",
        "catatan": "Tambahkan nilai FCR, rasio pakan harian, dan interval grading/sortir sesuai literatur acuan.",
    },
}


BATAS_VALIDASI_DASAR: dict[str, tuple[float, float]] = {
    "jumlah_ikan_awal": (1, 100_000),
    "bobot_rata2_gram": (0.1, 5_000.0),
    "durasi_hari": (1, 365),
}


@dataclass
class PresetSimulasi:
    nama: str
    jenis_kolam: str
    jumlah_ikan_awal: int
    bobot_awal_gram: float
    durasi_hari: int
    frekuensi_pakan_per_hari: int
    keterangan: str
    referensi: list[str] = field(default_factory=lambda: ["SNI 6484.3:2014"])


PRESET_SIMULASI: dict[str, PresetSimulasi] = {
    "awal_pembesaran_1": PresetSimulasi(
        nama="Acuan Awal Pembesaran I (SNI)",
        jenis_kolam="kolam_tanah",
        jumlah_ikan_awal=1000,
        bobot_awal_gram=5.0,
        durasi_hari=60,
        frekuensi_pakan_per_hari=2,
        keterangan="Mengacu pada bobot awal 5 g, frekuensi pakan 2-3x/hari, dan periode awal ~2 bulan (60 hari) pada Pembesaran I.",
    ),
}
