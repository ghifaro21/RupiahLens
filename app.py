"""Jalankan dengan perintah python -m streamlit run app.py."""

import streamlit as st

from engine import DATA, PKL, ROOT, dashboard_data


st.set_page_config(page_title="Rupiahlens | Kurs JISDOR", layout="wide", page_icon=":material/monitoring:")
st.html("""
<style>
    [data-testid="stHeader"], [data-testid="stToolbar"], #MainMenu, footer {display:none}
    [data-testid="stApp"] { background:#f5f7f8 }
    [data-testid="stMainBlockContainer"] { padding:0!important; max-width:none!important }
    [data-testid="stVerticalBlock"] { gap:0 }
    [data-testid="stElementContainer"]:has([data-testid="stHtml"]) { display:none }
</style>
""")


@st.cache_data(show_spinner="Menyiapkan riwayat dan prediksi JISDOR…")
def load_dashboard(file_versions):
    # Streamlit memperbarui cache saat data atau model berubah.
    return dashboard_data()


files = [
    ROOT / "engine.py", DATA / "cleaned_data.csv",
    DATA / "diagnostik_train_validasi_test.csv", *sorted(PKL.glob("*.pkl")),
]
try:
    # Isi file ikut menentukan cache, termasuk saat waktu modifikasi tidak berubah.
    payload = load_dashboard([(file.name, file.read_bytes()) for file in files])
except (OSError, ValueError, KeyError) as exc:
    st.error(f"Data Rupiahlens tidak dapat dimuat. {exc}")
    st.stop()

rupiahlens = st.components.v2.component(
    "rupiahlens",
    html='<div id="rupiahlens" lang="id"></div>',
    css=(ROOT / "style.css").read_text(encoding="utf-8"),
    js=(ROOT / "dashboard.js").read_text(encoding="utf-8"),
)
rupiahlens(data=payload, key="dashboard")
