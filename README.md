# PANDU (Pantau Data Utilitas), prototipe

Tahap saat ini: Masuk, kerangka layar, dan Isian Bulanan (peran Unit). Layar lain menampilkan "Layar ini dibuat pada tahap berikutnya".
Semua data adalah data dummy. Kata sandi semua akun demo: `pandu123` (hanya untuk demo lokal).

## Menjalankan di laptop (Windows)
1. Pasang Python 3.10 atau lebih baru dari python.org. Centang "Add python.exe to PATH" saat memasang.
2. Ekstrak folder ini, buka Command Prompt di dalam foldernya.
3. Jalankan sekali:  `py -m pip install -r requirements.txt`
4. Jalankan aplikasi:  `py -m streamlit run app.py`
5. Peramban terbuka di http://localhost:8501. Hentikan dengan Ctrl+C di Command Prompt.

Mac atau Linux: ganti `py` dengan `python3`.

## Akun demo
| Nama pengguna | Peran | Catatan |
|---|---|---|
| unit_h03 | Unit | Isian Oktober kosong, banner pengingat tampil. Air limbah tidak berlaku |
| unit_h07 | Unit | Tidak punya parameter berlaku |
| unit_r01 | Unit | Resort, semua parameter terisi, ada penanda terbuka |
| unit_h01 sampai unit_p07 | Unit | Satu akun per unit |
| sustainability | Sustainability | Layar lain belum dibuat |
| manajemen | Manajemen | Layar lain belum dibuat |

## Skenario uji Isian Bulanan (masuk sebagai unit_h03)
1. Banner kuning: "Pengingat harian 6 November: listrik, air tanah, dan PDAM belum diisi. Batas isi 5 November sudah lewat."
2. Status ketiga parameter Terlambat. Air limbah tidak tampil.
3. Isi Listrik 24000, Air Tanah 2300, PDAM 110, tekan Simpan: muncul "Data tersimpan", status berubah, Air Bersih terhitung otomatis.
4. Isi Listrik 0 lalu Simpan: dicatat sebagai penanda Nol (terlihat di tahap Status Kelengkapan nanti). Isi 24000 lagi: penanda hilang.
5. Isi Listrik 150000 (lebih dari 3 kali rata rata): penanda Lebih dari 3 kali.
6. Ganti Periode ke September 2026: semua isian tidak bisa diubah (hanya baca).
7. Ubah Tanggal Simulasi di sidebar ke 04/11/2026 lalu pilih Periode Oktober 2026: status menjadi Belum (belum lewat tanggal 5).

## Mengatur ulang data demo
`py seed.py` membuat ulang `pandu_demo.db` dari nol (isian yang kamu simpan hilang).

## Uji otomatis
`py tests/test_pandu.py` (memakai salinan basis data, data asli tidak berubah).
