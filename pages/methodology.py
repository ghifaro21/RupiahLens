import pandas as pd
import streamlit as st

from components.ui import evidence, optional, title
from utils.loaders import manifest

title("Metodologi", "RupiahLens AI · riset akademik prediksi kurs referensi USD/IDR")
st.markdown("JISDOR menyatakan rupiah per dolar AS. Studi ini menelusuri tren historis, menguji prediksi publikasi berikutnya dan membandingkan fitur kalender pemerintahan. [Sumber JISDOR Bank Indonesia](https://www.bi.go.id/id/statistik/informasi-kurs/jisdor/default.aspx)")
st.subheader("Alur penelitian")
st.table(pd.DataFrame([
    ("Pemahaman masalah dan data", "S1–S2", "Muat kurs serta referensi, periksa satuan, tipe dan cakupan."),
    ("Persiapan data", "S3–S5", "Bersihkan format lokal, validasi kalender dan integrasikan label periode. Simpan warm-up."),
    ("Eksplorasi dan rekayasa fitur", "S6–S7", "EDA development. Hitung indikator pada histori sebelum membatasi periode utama."),
    ("Pemodelan", "S8", "Split kronologis dan TimeSeriesSplit lima fold. Pilih konfigurasi dari MAE validation."),
    ("Evaluasi", "S9", "Refit development, bekukan estimator ML untuk test. ARIMA memperbarui state sampai origin."),
    ("Penyajian prediksi", "S10", "Refit pada label yang tersedia hingga cutoff, ekspor point forecast dan interval empiris.")
], columns=["Tahap CRISP-DM", "Notebook", "Prosedur"]).set_index("Notebook"))
st.subheader("Target, baseline dan seleksi")
st.write("Horizon menghitung jumlah publikasi sesudah origin. Target level memakai kurs di t+h. Target return memakai kurs di t+h dibagi kurs t dikurangi satu. Label wajib tersedia sebelum cutoff split. Model Return dikonversi kembali ke IDR/USD untuk evaluasi.")
st.write("A adalah Naive yang menyalin kurs terakhir. Statistical adalah ARIMA. B menggunakan fitur dasar dan C menambahkan kalender pemerintahan. Validation menentukan champion dan best ML. Split development mencakup train dan validation.")
selection = optional("selection")
if selection is not None:
    evidence(selection, "Registri konfigurasi dan MAE validation", "registry")
st.subheader("Cara membaca metrik")
st.table(pd.DataFrame([
    ("MAE", "Rata-rata |aktual − prediksi|, IDR/USD."),
    ("RMSE", "Akar rata-rata kuadrat error, IDR/USD."),
    ("MAPE", "100 × rata-rata |error / aktual|, untuk kurs aktual positif."),
    ("R²", "1 − jumlah kuadrat error / jumlah kuadrat deviasi aktual dari mean."),
    ("Directional accuracy", "Persentase tanda perubahan terhadap origin yang cocok. Nol adalah kelas tetap."),
    ("Skill MAE", "100 × (1 − MAE model / MAE Naive), dengan origin yang identik."),
    ("Improvement B/C", "MAE B − MAE C. Persentase memakai MAE B sebagai penyebut."),
    ("Cakupan interval", "Proporsi error absolut test ≤ kuantil error absolut validation.")
], columns=["Ukuran", "Definisi"]).set_index("Ukuran"))
st.subheader("Cakupan dan keterbatasan")
st.write("Studi memakai satu seri kurs referensi. Perbedaan periode bersifat deskriptif. Jumlah transisi terbatas, periode pengamatan berbeda panjang dan faktor makro eksternal belum dimodelkan. Kurs historis dan hasil riset ini tidak menyediakan rekomendasi investasi.")
st.write("Kalender pemerintahan dan pemilu bersumber dari referensi proyek. Validasi eksternal tanggal dan kelengkapan publikasi masih terbuka. Log riset mencatat perubahan metodologi JISDOR pada April 2021 sebagai isu dokumentasi. Uji sensitivitas perubahan tersebut belum dilakukan.")
index = manifest()
st.subheader("Versi dan asal artefak")
st.caption(f"{index['provenance']} · Manifest skema {index['schema_version']} · Indeks {index['indexed']}")
rows = [{"File": v["file"], "Tahap": v.get("stage", "S9/S10"), "Status inventaris": v["status"],
         "Baris": v.get("rows"), "SHA-256": v.get("sha256")} for v in index["artifacts"].values()]
evidence(pd.DataFrame(rows), "Inventaris dan checksum ekspor", "inventaris")
st.caption("Reproduksi menggunakan notebook RupiahLens_FullDurasi.ipynb dan ekspor dari satu run. README menjelaskan struktur paket serta prosedur pemeriksaan. Model hanya dapat dimuat dari bundle lokal setelah verifikasi checksum dan lingkungan asal.")
