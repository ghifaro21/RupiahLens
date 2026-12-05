import pandas as pd
import plotly.express as px
import streamlit as st

from components.ui import required, chart, dates, evidence, metrics, nonempty, note, reset, title
from config.contracts import REGISTRY
from utils.analytics import num

title("Eksplorasi data", "Telusuri observasi sumber, skema dan kelengkapan internal")
options = {"JISDOR mentah": "raw", "Pemerintahan asli": "terms_raw", "Pemilu asli": "elections_raw",
           "Pemerintahan bersih": "terms", "Pemilu bersih": "elections", "JISDOR terintegrasi": "clean",
           "Fitur dan target": "features", "Katalog fitur": "catalog"}
name = options[st.selectbox("Dataset", options, key="explore_source")]
frame = required(name)
dt = next((col for col in ["Date", "Tanggal", "Start_Date", "Election_Date"] if col in frame), None)
if dt:
    frame = dates(frame, dt, f"explore_{name}_dates")
nonempty(frame)
metrics([("Baris", num(len(frame), 0)), ("Kolom", str(len(frame.columns))),
         ("Baris duplikat", str(frame.duplicated().sum())),
         ("Tanggal duplikat", str(frame[dt].duplicated().sum()) if dt else "N/A")])
st.caption(f"Checksum dan kunci unik cocok dengan manifest · {REGISTRY[name].file}")
if dt:
    annual = frame[dt].dt.year.value_counts().sort_index().rename_axis("Tahun").reset_index(name="Observasi")
    st.subheader("Berapa observasi tersedia per tahun?")
    chart(px.bar(annual, x="Tahun", y="Observasi"), "Observasi", 300)
    if name in ("raw", "clean", "features"):
        gaps = pd.bdate_range(frame[dt].min(), frame[dt].max()).difference(frame[dt])
        note(f"Ada {len(gaps)} tanggal Senin–Jumat tanpa observasi dalam rentang terpilih.",
             "Daftar tanggal membantu penelusuran kalender publikasi.",
             "Libur dan jadwal resmi BI belum diselaraskan. Hari tanpa observasi tidak diimputasi.", REGISTRY[name].file)
        evidence(pd.DataFrame({"Tanggal kandidat": gaps}), "Tanggal kerja tanpa observasi", "jeda_publikasi")
st.subheader("Kolom mana yang memiliki nilai kosong?")
schema = pd.DataFrame({"Kolom": frame.columns, "Tipe": frame.dtypes.astype(str).values,
                       "Kosong": frame.isna().sum().values})
if schema.Kosong.any():
    chart(px.bar(schema[schema.Kosong > 0], x="Kosong", y="Kolom", orientation="h"), height=300)
    st.caption("Label pemerintahan dapat kosong selama warm-up. Target di akhir seri menunggu publikasi berikutnya.")
else:
    st.write("Semua kolom terisi pada rentang ini.")
evidence(schema, "Skema dan jumlah nilai kosong", "skema_" + name)
cols = st.multiselect("Kolom pratinjau dan unduhan", list(frame), default=list(frame), key=f"explore_{name}_cols")
reset("explore")
if cols:
    evidence(frame[cols], "Pratinjau dan unduh data terpilih", "eksplorasi_" + name)
else:
    st.info("Pilih setidaknya satu kolom.")
