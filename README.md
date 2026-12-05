# RupiahLens AI

**Exchange Rate Intelligence & Forecasting System**

![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?logo=streamlit&logoColor=white)
![Plotly](https://img.shields.io/badge/Plotly-3F4F75?logo=plotly&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-F7931E?logo=scikitlearn&logoColor=white)
![Jupyter](https://img.shields.io/badge/Jupyter-F37626?logo=jupyter&logoColor=white)

RupiahLens AI adalah aplikasi analitik dan prediksi nilai tukar rupiah terhadap dolar Amerika Serikat (USD/IDR) berbasis **Machine Learning** dan **Streamlit**. Proyek ini dikembangkan sebagai tugas besar mata kuliah Machine Learning dengan pendekatan end-to-end: pengolahan data, exploratory data analysis, feature engineering, training, evaluasi, forecasting, hingga penyajian hasil melalui dashboard interaktif.

Data utama menggunakan **Jakarta Interbank Spot Dollar Rate (JISDOR)** dari Bank Indonesia. Selain memprediksi kurs, proyek ini mengeksplorasi apakah penambahan fitur kalender pemerintahan memberikan nilai prediktif tambahan pada model, tanpa mengasumsikan adanya hubungan sebab-akibat antara pemerintahan dan perubahan kurs.

> **Research snapshot:** 30 November 2026 · USD/IDR · Horizon aktif: 1 observasi publikasi JISDOR.
> Aplikasi ini ditujukan untuk penelitian dan edukasi, bukan penyedia kurs real-time atau rekomendasi transaksi valuta asing.

## Daftar Isi

- [Tujuan Penelitian](#tujuan-penelitian)
- [Fitur Aplikasi](#fitur-aplikasi)
- [Dataset](#dataset)
- [Metodologi](#metodologi)
- [Feature Engineering](#feature-engineering)
- [Hasil Evaluasi Model](#hasil-evaluasi-model)
- [Hasil Forecasting](#hasil-forecasting)
- [Arsitektur dan Struktur Repository](#arsitektur-dan-struktur-repository)
- [Tech Stack](#tech-stack)
- [Instalasi dan Penggunaan](#instalasi-dan-penggunaan)
- [Reproduksi Eksperimen](#reproduksi-eksperimen)
- [Pengujian dan Deployment](#pengujian-dan-deployment)
- [Keterbatasan dan Pengembangan](#keterbatasan-dan-pengembangan)
- [Referensi](#referensi)

## Tujuan Penelitian

1. Menganalisis tren, return, dan volatilitas historis USD/IDR pada periode Jokowi I, Jokowi II, dan Prabowo I.
2. Mengembangkan model prediksi kurs dengan fitur historis, tren, volatilitas, momentum, dan kalender.
3. Membandingkan model Machine Learning terhadap baseline Naive Forecast dan ARIMA menggunakan evaluasi deret waktu.
4. Menguji kontribusi enam government features melalui perbandingan skenario eksperimen yang setara.
5. Menyajikan hasil analisis, evaluasi model, serta prediksi dalam antarmuka web yang interaktif dan mudah dipahami.

## Fitur Aplikasi

Rancangan dashboard mengelompokkan fungsi aplikasi ke dalam empat bagian berikut. Nama menu dan ketersediaan kontrol mengikuti implementasi aktual pada repository.

| Bagian | Modul | Fungsi |
| --- | --- | --- |
| Market Intelligence | Market Overview | Tren kurs historis, perubahan kurs, moving average, dan volatilitas |
| Market Intelligence | Government Era Analysis | Perbandingan deskriptif kurs, return, dan volatilitas antarperiode pemerintahan |
| Research Pipeline | Data Explorer | Penelusuran dataset, kualitas data, cakupan tanggal, dan tabel observasi |
| Research Pipeline | Preprocessing & EDA | Distribusi, outlier, autokorelasi (ACF/PACF), dan uji stasioneritas |
| Research Pipeline | Feature Engineering | Katalog fitur, target, serta hubungan fitur dengan data historis |
| Model Intelligence | Model Evaluation | Leaderboard, actual vs. predicted, residual, dan analisis fitting |
| Model Intelligence | Government Feature Evaluation | Perbandingan model dengan dan tanpa fitur pemerintahan |
| Model Intelligence | Exchange Rate Forecasting | Point forecast, arah perubahan, dan interval empiris model champion |
| Documentation | About / Methodology | Sumber data, metodologi penelitian, definisi metrik, dan keterbatasan |

Prinsip desain aplikasi adalah *financial research dashboard*: grafik sebagai fokus utama, visualisasi Plotly, filter yang relevan, tooltip informatif, serta penjelasan temuan berbasis data. Interpretasi harus mengikuti cakupan data yang ditampilkan; prediksi tidak boleh disajikan sebagai fakta masa depan.

<!--
Opsional: tambahkan screenshot aplikasi aktual setelah file gambar tersedia.
Contoh: ![Market Overview](assets/images/market-overview.png)
Tambahkan URL demo publik hanya setelah deployment berhasil.
-->

## Dataset

Sumber utama kurs: [Bank Indonesia — Informasi Kurs JISDOR](https://www.bi.go.id/id/statistik/informasi-kurs/jisdor/default.aspx).

| Komponen | Keterangan |
| --- | --- |
| Instrumen | USD/IDR (IDR per 1 USD) |
| Frekuensi | Harian berdasarkan observasi publikasi JISDOR |
| Periode raw | 20 Mei 2013 – 30 November 2026 |
| Periode warm-up | 20 Mei 2013 – 19 Oktober 2014 |
| Periode utama | 20 Oktober 2014 – 30 November 2026 |
| Total observasi raw | 3.277 |
| Observasi warm-up | 343 |
| Observasi periode utama | 2.934 |
| Observasi EDA development | 2.715, hingga 31 Desember 2025 |

Data warm-up digunakan untuk pembentukan fitur historis sebelum periode utama. Hari tanpa publikasi JISDOR tidak diimputasi secara otomatis. Kenaikan USD/IDR berarti rupiah melemah terhadap dolar AS; penurunan USD/IDR berarti rupiah menguat.

### Periode Pemerintahan

| Periode | Awal | Akhir pengamatan | Observasi utama |
| --- | --- | --- | ---: |
| Jokowi I | 20 Oktober 2014 | 19 Oktober 2019 | 1.215 |
| Jokowi II | 20 Oktober 2019 | 19 Oktober 2024 | 1.214 |
| Prabowo I | 20 Oktober 2024 | 30 November 2026 | 505 |
| **Total** | | | **2.934** |

Tanggal 30 November 2026 adalah cutoff penelitian, bukan akhir masa jabatan Prabowo. EDA development menggunakan subset berbeda dari statistik deskriptif periode penuh.

## Metodologi

Proyek mengacu pada **CRISP-DM (Cross-Industry Standard Process for Data Mining)**. Notebook utama `RupiahLens_FullDurasi.ipynb` mencakup sepuluh tahap, dari loading hingga ekspor hasil forecasting.

```mermaid
flowchart TD
    A[Business Understanding] --> B[Data Collection and Understanding]
    B --> C[Cleaning, Validation and Preprocessing]
    C --> D[Exploratory Data Analysis]
    D --> E[Feature and Target Engineering]
    E --> F[Chronological Split and Model Training]
    F --> G[Walk-forward CV and Validation Selection]
    G --> H[Final Testing and Government Feature Evaluation]
    H --> I[Forecasting and Empirical Interval]
    I --> J[Streamlit Dashboard]
```

### Pembagian Data

| Dataset | Rentang tahun | Observasi berlabel H1 |
| --- | --- | ---: |
| Training | 20 Oktober 2014 – 31 Desember 2023 | 2.239 |
| Validation | 1 Januari 2024 – 31 Desember 2025 | 474 |
| Development (refit) | 20 Oktober 2014 – 31 Desember 2025 | 2.714 |
| Testing | 1 Januari 2026 – 30 November 2026 | 218 |

Pembagian dilakukan secara kronologis dengan batas tanggal target, bukan random split. Hyperparameter tuning menggunakan `TimeSeriesSplit` (5 folds) dan `GridSearchCV` untuk model ML. Model champion dipilih berdasarkan MAE validation, kemudian dievaluasi pada test set yang tidak digunakan untuk pemilihan model. Jumlah development dapat berbeda dari penjumlahan training dan validation karena label yang melintasi batas internal keduanya sudah tersedia saat refit.

## Feature Engineering

Terdapat **26 fitur input** dalam eksperimen notebook: 20 fitur dasar dan 6 fitur pemerintahan.

| Kelompok | Jumlah | Fitur |
| --- | ---: | --- |
| Historical | 6 | `Current_Rate`, `Lag_1`, `Lag_3`, `Lag_5`, `Lag_10`, `Lag_20` |
| Trend | 5 | `MA_5`, `MA_10`, `MA_20`, `EMA_5`, `EMA_20` |
| Volatility | 3 | `STD_5`, `STD_20`, `Volatility_20` |
| Momentum | 3 | `Daily_Return`, `ROC_5`, `RSI_14` |
| Calendar | 3 | `Day_of_Week`, `Month`, `Quarter` |
| Government | 6 | `President_Era`, `Government_Term`, `Days_In_Office`, `Election_Year`, `Transition_Period`, `First_100_Days` |
| **Total** | **26** | |

Government features merepresentasikan kalender dan siklus pemerintahan, bukan indikator kualitas kebijakan atau sentimen politik. Fitur historis menggunakan informasi yang tersedia sampai forecast origin.

### Skenario Eksperimen

| Skenario | Model / input |
| --- | --- |
| A | Naive Forecast: menggunakan kurs terakhir sebagai prediksi |
| Statistical | ARIMA sebagai pembanding statistik |
| B | Ridge, Random Forest, XGBoost dengan 20 fitur dasar |
| C | Ridge, Random Forest, XGBoost dengan 26 fitur (termasuk government features) |

Model ML diuji dalam dua mode target: **Level** (kurs mendatang) dan **Return** (perubahan relatif terhadap kurs origin). Prediksi return dikonversi kembali ke level kurs untuk perbandingan yang setara.

Target 1, 5, dan 20 observasi telah dibentuk, tetapi snapshot eksperimen yang terdokumentasi hanya menjalankan `HORIZONS = [1]`. Horizon 5 dan 20 belum memiliki hasil model teruji pada snapshot ini.

## Hasil Evaluasi Model

Hasil berikut berasal dari output tersimpan notebook, bukan hasil pengujian ulang aplikasi. Metrik dinyatakan dalam IDR/USD untuk MAE dan RMSE, serta persen untuk MAPE dan directional accuracy.

| Model | Skenario / target | MAE validation | MAE test | RMSE test | MAPE test |
| --- | --- | ---: | ---: | ---: | ---: |
| **Naive (champion)** | A / Level | **42,297** | **41,243** | **52,845** | **0,234%** |
| ARIMA | Statistical / Level | 42,297 | 41,243 | 52,845 | 0,234% |
| Ridge (best ML validation) | B / Level | 43,717 | 41,980 | 53,594 | 0,238% |
| Random Forest | C / Return | 86,868 | 41,829 | 53,437 | 0,237% |
| XGBoost | C / Return | 82,890 | 41,728 | 53,267 | 0,237% |

Tabel menampilkan konfigurasi terpilih; notebook memuat seluruh 14 konfigurasi. Naive dipilih pada validation, dengan MAE yang sama dengan ARIMA pada presisi yang ditampilkan. Ridge B/Level adalah kandidat ML terbaik berdasarkan validation, bukan berdasarkan pemeringkatan test.

**Temuan utama:** seluruh konfigurasi ML pada snapshot H1 belum mengungguli Naive Forecast berdasarkan MAE test. Directional accuracy Naive sebesar 1,376% dan Ridge B/Level sebesar 49,083%; Naive selalu memprediksi perubahan nol sehingga metrik arah ini perlu dibaca terpisah dari akurasi level kurs. Nilai R² yang tinggi pada level kurs tidak otomatis menunjukkan kemampuan memprediksi arah atau keunggulan terhadap baseline.

### Evaluasi Government Features

Contoh perbandingan MAE test untuk pasangan model yang setara:

| Model / target | Tanpa government (B) | Dengan government (C) | Improvement MAE |
| --- | ---: | ---: | ---: |
| Ridge / Level | 41,980 | 44,561 | -6,149% |
| Random Forest / Return | 42,568 | 41,829 | +1,736% |
| XGBoost / Return | 42,084 | 41,728 | +0,846% |

Improvement positif berarti MAE berkurang. Hasil keseluruhan bercampur; belum ada bukti bahwa fitur pemerintahan secara konsisten meningkatkan kemampuan prediksi, maupun bahwa pemerintah tertentu menyebabkan perubahan kurs.

## Hasil Forecasting

Forecast dibuat setelah observasi JISDOR terakhir tersedia, menggunakan model terpilih yang disiapkan untuk inference sampai cutoff data.

**Forecast origin:** 30 November 2026 · **Kurs terakhir:** IDR 18.392/USD · **Horizon:** 1 observasi publikasi berikutnya.

| Model | Prediksi (IDR/USD) | Perubahan | Arah point forecast |
| --- | ---: | ---: | --- |
| Naive (champion) | 18.392,000 | 0,000% | Tetap |
| Ridge B/Level (best ML validation) | 18.390,785 | -0,007% | Menguat |

Interval empiris untuk model champion:

| Indikator | Nilai |
| --- | ---: |
| Batas bawah | IDR 18.305 |
| Batas atas | IDR 18.479 |
| Level nominal interval | 90% |
| Historical test coverage | 91,284% |

Interval dibentuk dari kuantil error absolut validation. Coverage adalah hasil historis pada test set, bukan probabilitas terjamin bahwa kurs berikutnya berada dalam interval. Interval ini hanya berlaku pada champion yang dikalibrasi, bukan otomatis untuk Ridge. Horizon satu observasi publikasi tidak selalu berarti satu hari kalender.

## Arsitektur dan Struktur Repository

Notebook bertanggung jawab atas pengembangan model dan ekspor artefak. Aplikasi Streamlit membaca data serta model yang disimpan untuk menyajikan analitik dan prediksi tanpa perlu menjalankan training penuh setiap kali halaman dibuka.

```mermaid
flowchart LR
    A[Notebook ML] --> B[CSV Artifacts]
    A --> C[Joblib Models]
    B --> D[Loaders and Analytics]
    C --> D
    D --> E[Shared Components and Plotly]
    E --> F[Streamlit Pages]
```

Struktur modular yang digunakan dalam rancangan repository:

```text
streamlit/
├── app.py                  # Entrypoint aplikasi (sesuaikan bila berbeda)
├── assets/
│   ├── css/
│   ├── icons/
│   └── images/
├── components/             # Komponen UI dan visualisasi yang dapat digunakan ulang
├── config/                 # Konfigurasi aplikasi dan path
├── data/
│   ├── eda/                # Output exploratory data analysis
│   ├── evaluation/         # Metrik, prediksi historis, dan hasil eksperimen
│   ├── forecast/           # Forecast, interval, dan metadata origin
│   ├── processed/          # Data preprocessing dan feature engineering
│   ├── raw/                # Dataset sumber
│   └── reference/          # Kalender pemerintahan dan pemilu
├── models/
│   ├── evaluation/         # Model final testing
│   └── forecasting/        # Model untuk inference
├── notebook/
│   └── RupiahLens_FullDurasi.ipynb
├── pages/                  # Halaman dashboard
├── tests/                  # Pengujian aplikasi
├── utils/                  # Loader, perhitungan, validasi, dan utilitas
├── requirements.txt       # Dependency aplikasi
└── README.md
```

Nama direktori mengikuti struktur proyek; detail file Python dan dependency mengikuti repository aktual. Model evaluasi dan forecasting harus dipisahkan: model evaluasi menggunakan cutoff development 31 Desember 2025, sementara model forecasting menggunakan informasi sampai 30 November 2026.

## Tech Stack

| Teknologi | Peran |
| --- | --- |
| Python | Bahasa pemrograman utama |
| Streamlit | Web dashboard dan interaksi pengguna |
| Plotly | Visualisasi data interaktif |
| Pandas & NumPy | Manipulasi data dan komputasi numerik |
| Scikit-learn | Preprocessing, Ridge, Random Forest, validasi dan evaluasi |
| XGBoost | Gradient boosting regression |
| Statsmodels | ARIMA, ACF/PACF, dan uji stasioneritas |
| Matplotlib & Seaborn | Visualisasi eksploratif dalam notebook |
| Joblib | Penyimpanan artefak model |
| Jupyter Notebook / Google Colab | Eksperimen dan reproduksi penelitian |
| Openpyxl | Pembacaan data Excel |

## Instalasi dan Penggunaan

### 1. Clone repository

Pada GitHub, pilih **Code → HTTPS**, lalu salin URL repository. Jalankan perintah di terminal dengan mengganti `REPOSITORY_URL` dengan URL tersebut.

```bash
git clone REPOSITORY_URL
```

Masuk ke direktori aplikasi yang berisi entrypoint Streamlit dan `requirements.txt`. Jika `streamlit/` adalah subfolder repository, masuk ke subfolder itu terlebih dahulu.

### 2. Siapkan virtual environment

```bash
python -m venv .venv
```

**Windows PowerShell:**

```powershell
.\.venv\Scripts\Activate.ps1
```

**Linux / macOS:**

```bash
source .venv/bin/activate
```

### 3. Instal dependency

```bash
python -m pip install -r requirements.txt
```

Gunakan versi Python dan library yang kompatibel dengan artefak model. Jika terjadi ketidakcocokan saat memuat Joblib, cocokkan versi library dengan lingkungan notebook yang menghasilkan model; jangan mengubah model secara sembarangan.

### 4. Siapkan artefak dan jalankan aplikasi

Pastikan data CSV dan model yang digunakan aplikasi tersedia pada folder yang sesuai. Gunakan tabel pada bagian reproduksi eksperimen untuk memeriksa artefak. Jika entrypoint adalah `app.py`, jalankan:

```bash
python -m streamlit run app.py
```

Buka alamat lokal yang ditampilkan terminal (biasanya `http://localhost:8501`). Jika implementasi menggunakan nama entrypoint lain, sesuaikan perintah tersebut.

## Reproduksi Eksperimen

Buka `notebook/RupiahLens_FullDurasi.ipynb` melalui Jupyter atau Google Colab. Notebook saat ini memakai path `/content/` dan utilitas `google.colab.files`, sehingga Google Colab adalah lingkungan reproduksi yang paling langsung; penggunaan Jupyter lokal memerlukan penyesuaian path dan fungsi download.

1. Siapkan `Kurs_JISDOR.xlsx`, `goverment_period.csv`, dan `election_calendar.csv` sesuai input notebook. Jika arsip asli bernama `Informasi Kurs Jisdor.xlsx`, verifikasi isi dan formatnya sebelum menyesuaikan nama/path.
2. Jalankan S1–S7 untuk data loading, cleaning, validation, preprocessing, EDA, feature dan target engineering.
3. Jalankan S8–S9 untuk training, pemilihan model berdasarkan validation, final testing, serta evaluasi government features.
4. Jalankan S10 untuk forecasting dan interval empiris, lalu unduh seluruh artefak yang diperlukan dari runtime notebook.
5. Salin hasil ekspor ke folder aplikasi sesuai kontrak data. Regenerasi artefak yang terkait secara konsisten ketika dataset atau konfigurasi eksperimen berubah.

### Artefak Utama

| Folder tujuan | File hasil ekspor notebook |
| --- | --- |
| `data/reference/` | `government_period_clean.csv`, `election_calendar_clean.csv` |
| `data/processed/` | `preprocessed_jisdor.csv`, `rupiahlens_features.csv`, `rupiahlens_latest_features.csv`, `rupiahlens_feature_list.csv` |
| `data/eda/` | `rupiahlens_government_eda.csv` |
| `data/evaluation/` | `rupiahlens_split_summary.csv`, `rupiahlens_gridsearch_best.csv`, `rupiahlens_gridsearch_all.csv`, `rupiahlens_arima_tuning.csv` |
| `data/evaluation/` | `rupiahlens_validation_selection.csv`, `rupiahlens_model_evaluation.csv`, `rupiahlens_predictions.csv`, `rupiahlens_fitting_analysis.csv`, `rupiahlens_government_comparison.csv` |
| `data/forecast/` | `rupiahlens_forecast.csv`, `rupiahlens_forecast_interval.csv`, `rupiahlens_forecast_training.csv`, `rupiahlens_forecast_origin.csv` |
| `models/evaluation/` | `rupiahlens_evaluation_models.joblib` |
| `models/forecasting/` | `rupiahlens_forecasting_models.joblib` |

File di atas merupakan nama ekspor dari notebook. Ketersediaan fisik file di GitHub bergantung pada apa yang disertakan dalam repository. Jangan memuat Joblib yang berasal dari sumber tidak tepercaya karena format serialisasi tersebut dapat menjalankan kode saat dimuat.

## Pengujian dan Deployment

Jika test suite dan `pytest` tersedia di lingkungan pengembangan, jalankan:

```bash
python -m pytest -q
```

Pemeriksaan yang penting meliputi konsistensi data CSV dengan notebook, pemetaan model dan skenario, pemisahan cutoff model, akurasi perhitungan metrik, validasi fitur input, serta fungsi filter dan visualisasi dashboard.

Aplikasi dapat disiapkan untuk deployment melalui Streamlit Community Cloud dengan menghubungkan repository GitHub, memilih branch dan entrypoint yang sesuai, serta menyediakan dependency dan artefak yang dibutuhkan. Periksa ukuran model, kompatibilitas dependency, dan izin redistribusi data terlebih dahulu. URL demo dapat ditambahkan ke README setelah deployment berhasil.

## Keterbatasan dan Pengembangan

- Dataset merupakan snapshot historis hingga 30 November 2026, bukan feed nilai tukar live. Kalender publikasi resmi BI belum diverifikasi secara menyeluruh.
- Penelitian hanya menggunakan JISDOR dan kalender pemerintahan, tanpa indikator makroekonomi seperti suku bunga, inflasi, arus modal, atau indeks dolar.
- Periode pemerintahan memiliki durasi berbeda dan berkorelasi dengan waktu; perbandingan deskriptif dan eksperimen fitur tidak membuktikan kausalitas politik.
- Perubahan metodologi JISDOR dan kemungkinan structural break perlu dipertimbangkan dalam studi lanjutan.
- Model ML pada eksperimen H1 belum mengalahkan baseline Naive berdasarkan MAE test.
- Pengembangan berikutnya dapat mencakup eksperimen horizon 5 dan 20, penambahan indikator makroekonomi, kalibrasi interval per model, serta mekanisme pembaruan data dan refit yang terpisah dari dashboard.

## Referensi

- [Bank Indonesia — Informasi Kurs JISDOR](https://www.bi.go.id/id/statistik/informasi-kurs/jisdor/default.aspx)
- [Kementerian Sekretariat Negara Republik Indonesia](https://www.setneg.go.id/) — referensi kalender pemerintahan.
- [Komisi Pemilihan Umum Republik Indonesia](https://www.kpu.go.id/) — referensi kalender pemilu.
- [Streamlit Documentation](https://docs.streamlit.io/)
- [Plotly Python Documentation](https://plotly.com/python/)
- [Scikit-learn Documentation](https://scikit-learn.org/stable/)
- [Statsmodels Documentation](https://www.statsmodels.org/stable/)
- [XGBoost Documentation](https://xgboost.readthedocs.io/)

## Tentang Proyek

**RupiahLens AI** dikembangkan untuk keperluan akademik sebagai tugas besar Machine Learning. Hasil prediksi bersifat eksperimental dan tidak menjamin pergerakan nilai tukar di masa mendatang. Proyek ini bukan aplikasi resmi Bank Indonesia dan tidak dimaksudkan sebagai rekomendasi investasi.

<!-- Tambahkan nama anggota, program studi, universitas, dan lisensi hanya jika sudah ditetapkan. -->
