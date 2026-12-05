# RupiahLens AI

Dashboard riset USD/IDR berbasis JISDOR Bank Indonesia. Sembilan halaman berbahasa Indonesia menghubungkan observasi sumber, analisis periode pemerintahan, rekayasa fitur, evaluasi terhadap Naive, dan prediksi pada publikasi terakhir. Data, grafik dan unduhan menggunakan ekspor lokal dari notebook.

## Menjalankan aplikasi

Jalankan dari direktori yang berisi `app.py`. Versi yang diuji adalah Python 3.14.0 dan Streamlit 1.63.0. Pada workspace Windows ini, virtual environment lokal sudah tersedia.

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
```

Untuk salinan baru, buat environment dan instal dependensi aplikasi. Instalasi ini memerlukan akses ke paket Python. Setelah terpasang, app membaca data dan menyajikan grafik secara lokal.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
```

Pada macOS/Linux, gunakan `.venv/bin/python` untuk perintah yang sama. Buka alamat lokal yang dicetak Streamlit. Navigasi, tema, dan font menggunakan komponen bawaan. Tidak ada API key atau training saat halaman dibuka.

## Membaca hasil snapshot

Snapshot ini berakhir 30 November 2026. Scope utama dimulai 20 Oktober 2014 setelah 343 publikasi warm-up. EDA development berakhir 31 Desember 2025. Statistik seluruh periode pada halaman pemerintahan menyertakan test dan diberi label tersendiri.

Validation memilih Naive untuk H1. ARIMA mencapai MAE validation yang sama. Ridge B Level merupakan alternatif ML terbaik pada validation. Test memiliki 218 label. MAE test Naive adalah 41,243 IDR/USD dan MAE test Ridge B Level 41,980 IDR/USD. Kenaikan USD/IDR berarti rupiah melemah. Skill positif berarti MAE turun dibandingkan Naive pada target yang sama.

Forecast champion adalah **18.392 IDR/USD**, dengan rentang prediksi empiris **18.305–18.479** dan level nominal 90%. Cakupan pada test historis 91,284%. Target adalah satu publikasi setelah origin. H5 dan H20 tersedia sebagai label historis untuk pembelajaran fitur. Inferensi, seleksi dan evaluasi di aplikasi hanya menawarkan horizon pada ekspor yang relevan.

## Struktur dan sumber data

| Modul | Berkas sumber dan fungsi |
|---|---|
| Ringkasan pasar | `data/processed/rupiahlens_features.csv` menyediakan kurs, lag, MA, return dan volatilitas sebelum filter. |
| Periode pemerintahan | `data/eda/rupiahlens_government_eda.csv` memuat statistik development. Scope penuh dihitung dari preprocessed. |
| Eksplorasi data | `data/raw/`, `data/reference/` dan `data/processed/` memuat observasi asli, tabel referensi, fitur dan katalog. |
| Preprocessing & EDA | `preprocessed_jisdor.csv` dan fitur S7 dengan cutoff development. ADF, ACF dan PACF dihitung dari seri numerik. |
| Rekayasa fitur | Katalog S7, 26 input pada origin, histori dan tiga horizon label. |
| Evaluasi model | `data/evaluation/` untuk split, grid, tuning, seleksi validation, metrik, prediksi dan fitting. |
| Evaluasi fitur pemerintahan | B/C dicocokkan pada konfigurasi, origin, tanggal target, kurs origin dan aktual sebelum membandingkan MAE. |
| Prediksi kurs | `data/forecast/` untuk snapshot, fitur origin, fit cutoff dan interval khusus champion. |
| Metodologi | CRISP-DM, kamus metrik, batas riset dan inventaris dengan SHA-256. |

`config/contracts.py` mendefinisikan nama file, skema dan kunci. `config/artifact_manifest.json` merekam inventaris aktual dan checksum. Path runtime berakar pada lokasi kode aplikasi. Notebook sumber ada di `../notebook/RupiahLens_FullDurasi.ipynb` pada struktur proyek asli. Model evaluasi S9 memakai cutoff 31 Desember 2025. Bundle forecasting S10 memakai cutoff 30 November 2026.

## Memperbarui atau memulihkan ekspor

1. Gunakan notebook penuh dan runtime tepercaya yang menghasilkan eksperimen. Pulihkan satu set ekspor konsisten dari S5.5, S6.12, S7.11, S8–S9.6 dan S10.6. Jika perlu regenerasi, jalankan notebook di luar aplikasi. Simpan versi Python dan keluaran `python -m pip freeze` pada runtime itu.
2. Salin file ke path yang tercantum di manifest, termasuk CSV yang hanya ditulis di filesystem Colab. Pertahankan nama asli `goverment_period.csv`. Pulihkan data sumber asli untuk raw dan reference.
3. Untuk file hilang atau rusak pada versi yang sama, pulihkan dari ekspor yang cocok dengan checksum. Untuk pembaruan yang disengaja, periksa asal dan konsistensi semua ekspor, lalu jalankan `python -m utils.inventory`. Perintah ini mengganti manifest setelah membaca skema. Setiap rebuild mengosongkan persetujuan pemuatan bundle.
4. Jalankan pemeriksaan di bawah. Uji checkpoint merekam snapshot H1 yang dikirim bersama proyek. Saat memperbarui versi studi, tinjau perubahan baris, tanggal, horizon, champion dan cutoff terhadap output notebook sebelum memperbarui checkpoint. Mulai ulang server sesudah mengganti kode, konfigurasi atau keseluruhan versi artefak.

### Mode inferensi

CSV forecast dapat digunakan sendiri. File Joblib memakai mekanisme pickle. Operator perlu memastikan kepemilikan dan asal file serta mencocokkan hash sebelum pemuatan. Paket ini menyimpan SHA-256 kedua bundle dan tidak memuatnya saat boot. Bundle forecasting yang disertakan memuat penanda scikit-learn 1.6.1. Versi lengkap runtime asal belum tersedia. Oleh karena itu deployment yang diuji memakai snapshot.

Untuk mengaktifkan inferensi pada lingkungan kompatibel, verifikasi checksum terhadap ekspor tepercaya dan isi objek `trusted_runtime` pada entri `forecast_bundle` di manifest lokal. Isikan pasangan nama–versi persis dari runtime asal untuk `python`, `numpy`, `pandas`, `scipy`, `joblib`, `scikit-learn` serta dependensi estimator tambahan bila relevan. Buat environment yang cocok dan uji kedua konfigurasi terhadap point forecast tak dibulatkan. Tombol inferensi memeriksa versi, checksum, fitur, cutoff dan paritas. Bundle evaluasi dikhususkan untuk reproduksi S9. Pengunjung tidak dapat mengunggah model.

## Pengujian dan deployment

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Suite memakai unittest, data lokal dan Streamlit AppTest. Uji browser terpisah membutuhkan Playwright dan Chromium pada environment QA. Dengan server aktif, jalankan `python tests/browser_review.py --url http://127.0.0.1:8501 --output <folder-screenshot>`. Gunakan `--executable <path-chromium>` bila browser sudah terpasang. Pemeriksaan mencakup sembilan route pada tiga ukuran viewport, unduhan CSV, navigasi dan overflow halaman.

Untuk host Streamlit, gunakan direktori aplikasi sebagai working directory, `app.py` sebagai entrypoint, Python yang kompatibel dan `requirements.txt` sebagai daftar dependensi. Sertakan folder data, assets serta manifest dari versi studi yang sama. Hosting snapshot dapat berjalan tanpa Joblib. Rincian bukti lokal dan keterbatasan tercatat di `IMPLEMENTATION_LOG.md`.

Pada pesan checksum, periksa versi file. Untuk skema tidak cocok, periksa stage dan nama kolom yang diminta. Untuk filter kosong, perluas tanggal atau pilih kembali periode pemerintahannya. Kandidat hari kerja tanpa publikasi memerlukan pencocokan dengan kalender resmi. Perbandingan pemerintah bersifat deskriptif dan tidak menguji efek kausal kebijakan.

[Sumber kurs JISDOR Bank Indonesia](https://www.bi.go.id/id/statistik/informasi-kurs/jisdor/default.aspx) · [Navigasi Streamlit 1.63](https://docs.streamlit.io/1.63.0/develop/api-reference/navigation/st.navigation) · [Persistensi model scikit-learn](https://scikit-learn.org/stable/model_persistence.html)
