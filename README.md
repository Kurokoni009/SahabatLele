# SahabatLele
Aplikasi desktop untuk mensimulasikan kanibalisme pada bibit ikan lele dan menguji cara mencegahnya. Dibuat sebagai tugas UAS Pemrograman Berorientasi Objek.

Pada budidaya lele, bibit yang ukurannya timpang sering saling memangsa, terutama kalau ikannya lapar atau kolamnya terlalu padat. Aplikasi ini menjalankan kejadian itu hari demi hari di layar, supaya terlihat apa yang terjadi di kolam dan seberapa besar pengaruh tiap strategi pencegahan.

## Yang bisa dilakukan
- Mengatur kolam (jenis dan luas), jumlah bibit, komposisi ukuran bibit, porsi pakan, dan lama simulasi.
- Memilih strategi: tanpa intervensi, sortir rutin, atau pakan bertahap.
- Menonton simulasi di kolam bergaya pixel art. Jumlah ikan, ukuran ikan, ikan yang dimangsa, dan kejadian sortir semuanya mengikuti hasil hitungan, bukan animasi acak.
- Melihat ringkasan hasil, grafik populasi per hari, dan mengekspor datanya ke CSV.

## Menjalankan
Butuh Python 3.10 atau lebih baru. Di Linux, pasang juga paket `python3-tk`.

```
pip install -r requirements.txt
python main.py
```

Jalankan dari folder yang berisi `main.py`. Hasil simulasi disimpan otomatis di folder `data_simulasi`.

## Struktur folder
```
main.py          titik masuk aplikasi
models/          kelas lele, kolam, strategi, dan exception
engine/          mesin simulasi harian
storage/         penyimpanan hasil ke JSON dan CSV
ui/              tampilan (CustomTkinter, Canvas, Matplotlib)
data_simulasi/   hasil simulasi, dibuat saat aplikasi dijalankan
```

Isi folder `ui`:
```
app_gui.py            jendela utama dan menu
controller.py         penghubung antara tampilan dan mesin
pond_view.py          kolam beranimasi
sprites.py            gambar lele pixel art
theme.py              warna dan font
widgets.py            komponen tampilan yang dipakai ulang
charts.py             grafik
halaman_*.py          satu berkas untuk tiap halaman
```

## Cara kerjanya
Tampilan tidak menghitung apa pun sendiri. Setiap hari simulasi, `controller.py` memanggil `SimulatorEngine.jalankan_hari()` satu kali, lalu hasilnya dikirim ke kolam dan panel angka untuk digambar.

Dalam satu hari, mesin bekerja dengan urutan: hitung rasio kepadatan kolam dan kepadatan ekor per meter persegi, cek apakah pakan cukup, jalankan strategi (misalnya sortir), ikan tumbuh, lalu hitung kanibalisme. Risiko kanibalisme ditentukan oleh rasio panjang ikan terbesar terhadap terkecil, kerentanan ikan terbesar, kepadatan, kecukupan pakan, dan faktor lingkungan kolam. Pakan harian dihitung sebagai 5,5% biomassa saat cukup atau 2,5% saat defisit. Hasil mencatat jumlah yang masih di kolam terpisah dari ikan hidup yang sudah disortir, serta FCR.

Kolam hanya muat sekitar 26 ikon, jadi satu ikon bisa mewakili beberapa ekor. Misalnya pada 600 bibit, satu ikon mewakili 24 ekor.

## Asumsi dan batasan
Beberapa angka ditetapkan di aplikasi, bukan berasal dari mesin atau data lapangan:

- Kapasitas kolam 100 ekor per meter persegi.
- Pakan dianggap cukup bila porsinya minimal 3 persen bobot ikan per hari. Mesin hanya mengenal status cukup atau kurang, jadi porsi di atas 3 persen tidak memberi efek tambahan.
- Ukuran bibit awal dibatasi 1 sampai 20 cm, dan lama simulasi paling lama 120 hari.

Batasan lain:
- Jenis kolam memengaruhi faktor lingkungan dan pertumbuhan melalui model masing-masing.
- Strategi pakan bertahap hanya berbeda dari tanpa intervensi bila pakan awalnya di bawah 3 persen.
- Sortir rutin berjalan setiap 14 hari secara default ketika rasio ukuran mencapai 1,40x.
- Meter risiko di halaman simulasi mengikuti ambang rasio kanibalisme mesin. Jumlah korban yang sebenarnya tetap dihitung mesin.

Hasil disimpan sebagai JSON dan diekspor sebagai CSV. Aplikasi ini tidak menggunakan SQLite.

## Tim
- Narendra F. A. (021)
- Tsabhita R. Y. I. (050)

## Lisensi
Lihat berkas `LICENSE`.