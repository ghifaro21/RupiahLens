# Rupiahlens

Rupiahlens adalah aplikasi Streamlit untuk memprediksi kurs JISDOR USD/IDR dan mengklasifikasikan volatilitas rupiah menggunakan Random Forest dan XGBoost.

Pilih tanggal tujuan untuk membandingkan proyeksi kedua model, atau gunakan tanggal historis untuk melihat seberapa dekat prediksi dengan kurs yang benar-benar terbit.

![Kurs JISDOR aktual dari 11 November hingga 11 Desember 2026 dan proyeksi Random Forest hingga 15 Januari 2027](docs/proyeksi-jisdor.png)

*Contoh simulasi dari [riwayat JISDOR](data/cleaned_data.csv). Dari kurs Rp18.423 pada 11 Desember 2026, Random Forest menghasilkan proyeksi Rp18.465,98 untuk 15 Januari 2027 setelah 21 langkah publikasi. Akurasi proyeksi sepanjang ini belum diuji.*

## Menjalankan aplikasi

Gunakan **Python 3.12**. Unduh atau kloning repositori, lalu buka terminal di folder yang memuat [app.py](app.py) dan [requirements.txt](requirements.txt). Data dan model terlatih sudah disertakan.

### Windows · PowerShell

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address=127.0.0.1
```

Setelah instalasi pertama, klik ganda [Rupiahlens.cmd](Rupiahlens.cmd) untuk menjalankan aplikasi kembali.

### macOS dan Linux

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py --server.address=127.0.0.1
```

Buka alamat lokal yang muncul di terminal. Biarkan terminal tetap terbuka selama aplikasi berjalan. Tekan `Ctrl+C` untuk menghentikannya.

## Menjelajahi Rupiahlens

| Menu | Yang bisa dilakukan |
| --- | --- |
| **Ringkasan** | Lihat kurs terakhir, perubahan dari publikasi sebelumnya, grafik historis, dan peluang setiap kelas volatilitas. |
| **Simulasi** | Pilih tanggal tujuan, bandingkan proyeksi Random Forest, XGBoost, dan Random Walk, lalu unduh hasil per publikasi sebagai CSV. |
| **Simulasi → Uji historis** | Pilih tanggal acuan untuk membandingkan prediksi dengan kurs dan kelas volatilitas aktual. |
| **Performa model** | Bandingkan metrik pelatihan, validasi, dan pengujian kedua model dengan metode pembanding. |

**Tanggal tujuan** adalah tanggal yang ingin diprediksi. **Tanggal acuan** adalah batas terakhir informasi yang dipakai untuk membuat prediksi. Sebagai contoh, pilih 10 Desember 2026 di **Uji historis** untuk memeriksa prediksi kurs 11 Desember. Kurs aktualnya sudah tersedia, tetapi penilaian volatilitas masih membutuhkan empat publikasi lagi.

## Cara kerja model

Riwayat yang disertakan mencakup **3.286 publikasi** dari 20 Mei 2013 hingga 11 Desember 2026. Aplikasi membaca dua kolom, `Tanggal` dan `Kurs`. [Kode inferensi](engine.py) menghitung fitur dari data sampai tanggal acuan, termasuk perubahan kurs harian, jarak terhadap rata-rata 20 publikasi, dan volatilitas historis. Setiap model menggunakan fitur sesuai [daftar fitur saat pelatihan](pickle/feature_columns.pkl).

- **Regresi** memperkirakan persentase perubahan kurs untuk satu publikasi berikutnya. Aplikasi mengalikan perubahan tersebut dengan bobot dari metadata model, lalu mengonversinya menjadi rupiah per dolar AS.
- **Klasifikasi** memperkirakan peluang volatilitas rendah, sedang, dan tinggi untuk lima publikasi berikutnya. Kelas aktual ditentukan dari simpangan baku lima perubahan persentase harian menggunakan ambang dari data latih. Volatilitas menggambarkan besar fluktuasi. Arah penguatan atau pelemahan rupiah dibaca dari perubahan kurs.
- **Proyeksi beberapa langkah** memakai kurs hasil prediksi untuk menghitung ulang fitur pada langkah selanjutnya. Karena model tidak menerima data pasar baru selama simulasi, garis proyeksi bisa terlihat mulus dan kesalahan dapat terakumulasi.

## Hasil pengujian

Periode uji dimulai pada 26 Maret 2024. Angka berikut berasal dari [hasil evaluasi notebook](data/diagnostik_train_validasi_test.csv) untuk model yang digunakan aplikasi.

### Prediksi kurs satu publikasi ke depan

[647 observasi uji](data/test_predictions_regression.csv) · Nilai MAE, RMSE, dan MAPE yang lebih kecil menunjukkan galat yang lebih rendah.

| Model | MAE (Rp) | RMSE (Rp) | MAPE |
| --- | ---: | ---: | ---: |
| Random Walk | 42,470 | 56,623 | 0,256% |
| Random Forest | **42,429** | **56,475** | 0,255% |
| XGBoost | 42,437 | 56,550 | 0,255% |

Random Walk memakai kurs terakhir sebagai prediksi berikutnya. Random Forest mencatat MAE terendah, tetapi selisihnya dari Random Walk hanya **Rp0,041 per dolar AS**. Keunggulan ini kecil dan belum menunjukkan seberapa akurat proyeksi beberapa langkah ke depan.

### Klasifikasi volatilitas lima publikasi ke depan

[643 observasi uji](data/test_predictions_classification.csv) · Macro F1 memberi bobot yang sama kepada ketiga kelas volatilitas.

| Model | Akurasi | Macro F1 |
| --- | ---: | ---: |
| Majority | 21,77% | 0,119 |
| Persistence | 44,48% | 0,425 |
| Random Forest | **52,26%** | **0,479** |
| XGBoost | 48,37% | 0,469 |

Majority selalu memilih kelas yang paling sering muncul pada data latih. Persistence meneruskan kelas volatilitas lima publikasi terakhir. Random Forest mengungguli keduanya, tetapi hanya sekitar separuh prediksi kelasnya tepat. Gunakan estimasi volatilitas sebagai informasi pendamping.

## Memperbarui data

Aplikasi membaca [CSV lokal](data/cleaned_data.csv) saat dijalankan. Untuk memperbarui kurs, tambahkan satu baris per publikasi aktual dengan tanggal unik dan angka tanpa pemisah ribuan. Pertahankan seluruh riwayat. Berikut contoh dua baris terakhir pada data bawaan.

```csv
Tanggal,Kurs
2026-12-10,18387.0
2026-12-11,18423.0
```

Muat ulang halaman setelah menyimpan CSV. Perubahan ini memperbarui fitur dan prediksi. Model terlatih dan metrik uji tetap berasal dari eksperimen awal. Simpan hasil proyeksi terpisah dari data aktual.

JISDOR mengikuti [jadwal publikasi Bank Indonesia](https://www.bi.go.id/id/fungsi-utama/moneter/informasi-kurs/Documents/FAQ_JISDOR_Bahasa.pdf). Untuk akhir pekan atau hari libur, aplikasi menampilkan kurs atau proyeksi dari publikasi sebelumnya. Fungsi `future_dates` di [engine.py](engine.py) memuat hari libur nasional dan cuti bersama untuk [Desember 2026](https://www.bi.go.id/id/publikasi/Kalender/Documents/Kalender-Libur-BI-2026.pdf) dan [2027](https://www.bi.go.id/id/publikasi/Kalender/Documents/Kalender-Libur-BI-2027.pdf). Perbarui kalender ini jika jadwal berubah atau simulasi memasuki tahun berikutnya.

## Struktur proyek

| Berkas | Fungsi |
| --- | --- |
| [app.py](app.py) | Menjalankan Streamlit dan menyimpan hasil inferensi dalam cache. |
| [engine.py](engine.py) | Membaca model, menghitung fitur, serta menjalankan prediksi dan proyeksi. |
| [dashboard.js](dashboard.js) dan [style.css](style.css) | Mengatur grafik, tabel, pemilih tanggal, dan tampilan aplikasi. |
| [data/](data/) | Menyimpan riwayat kurs, hasil prediksi, serta metrik eksperimen. |
| [pickle/](pickle/) | Menyimpan empat model, metadata, urutan fitur, dan ambang volatilitas. |

Gunakan berkas PKL dari sumber tepercaya. Versi pustaka di `requirements.txt` mengikuti lingkungan yang digunakan untuk menjalankan model. Jika pemulihan XGBoost dari Colab gagal di Windows, aplikasi dapat membaca bagian model UBJSON dari berkas yang sama tanpa pelatihan ulang.

Rupiahlens dikembangkan untuk pembelajaran dan evaluasi model deret waktu. Hasil simulasi tidak dimaksudkan sebagai rekomendasi transaksi valuta asing.
