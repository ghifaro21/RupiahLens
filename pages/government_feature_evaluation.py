import numpy as np
import plotly.express as px
import streamlit as st

from components.ui import required, chart, evidence, nonempty, note, reset, title
from utils.analytics import num
from utils.evaluation import config_rows, paired_results

title("Evaluasi fitur pemerintahan", "Eksperimen berpasangan · B memakai 20 fitur dasar, C menambah 6 fitur kalender pemerintahan")
pairs = required("pairs")
dataset = st.radio("Dataset", [v for v in ["Test", "Validation"] if v in set(pairs.Dataset)], horizontal=True, key="gov_dataset")
pairs = pairs[pairs.Dataset == dataset]
h = st.selectbox("Horizon publikasi", sorted(pairs.Horizon.unique()), key="gov_h")
pairs = pairs[pairs.Horizon == h]
a, b = st.columns(2)
models = pairs.Model.unique().tolist()
modes = pairs.Target_Mode.unique().tolist()
chosen_models = a.multiselect("Model", models, default=models, key="gov_models")
chosen_modes = b.multiselect("Mode target", modes, default=modes, key="gov_modes")
reset("gov")
pairs = pairs[pairs.Model.isin(chosen_models) & pairs.Target_Mode.isin(chosen_modes)]
nonempty(pairs)
frame = paired_results(pairs, required("pred"))
frame["Konfigurasi"] = frame.Model + " · " + frame.Target_Mode
st.subheader("Apakah penambahan fitur kalender menurunkan MAE?")
long = frame.melt(id_vars=["Konfigurasi", "N"], value_vars=["MAE_Without_Gov", "MAE_With_Gov"], var_name="Skenario", value_name="MAE")
long.Skenario = long.Skenario.map({"MAE_Without_Gov": "B · Tanpa fitur", "MAE_With_Gov": "C · Dengan fitur"})
fig = px.bar(long, x="MAE", y="Konfigurasi", color="Skenario", barmode="group", orientation="h", hover_data=["N"])
fig.update_xaxes(title="MAE (IDR/USD)")
chart(fig, height=max(290, len(frame)*66))
st.subheader("Seberapa besar perubahan relatif terhadap skenario B?")
fig = px.bar(frame, x="Improvement_Pct", y="Konfigurasi", orientation="h", hover_data=["Improvement_IDR", "N"])
fig.add_vline(x=0, line_dash="dot")
fig.update_xaxes(title="Penurunan MAE (%)")
chart(fig, height=320)
tol = 1e-8
delta = frame.Improvement_IDR
best = frame.loc[delta.idxmax()]
worst = frame.loc[delta.idxmin()]
baseline = config_rows(required("metrics").query("Dataset == @dataset"), (h, "Naive", "A", "Level"))
benchmark = f"{(frame.MAE_With_Gov < baseline.MAE.iloc[0]-tol).sum()} konfigurasi C mengalahkan Naive." if len(baseline) else "Baseline tidak tersedia."
note(f"{(delta>tol).sum()} membaik, {(delta < -tol).sum()} memburuk, {(delta.abs()<=tol).sum()} setara. {benchmark}",
     f"Perubahan MAE B−C terbesar {best.Konfigurasi} ({num(best.Improvement_IDR, 3)} IDR/USD), terkecil {worst.Konfigurasi} ({num(worst.Improvement_IDR, 3)}). Nilai positif berarti error turun.",
     "Toleransi setara 10⁻⁸ IDR/USD. Kalender berkorelasi dengan waktu, jumlah transisi terbatas dan signifikansi belum diuji. Hasil tidak mengidentifikasi efek kebijakan.",
     "rupiahlens_government_comparison.csv dan pasangan origin/target rupiahlens_predictions.csv")
evidence(frame, "Pasangan B/C terverifikasi", "eksperimen_pemerintahan")
