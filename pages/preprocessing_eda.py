import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from components.ui import required, chart, dates, evidence, line, nonempty, note, reset, scope, title
from config.settings import DEV_END, MAIN_START
from utils.analytics import num
from utils.loaders import manifest
from utils.statistics import diagnostics

title("Preprocessing & EDA", "Eksplorasi development · statistik formal memakai seluruh periode development")
clean = required("clean")
frame = required("features").query("Date <= @DEV_END").copy()
frame["Return_Pct"] = frame.Daily_Return * 100
frame["Volatility_Pct"] = frame.Volatility_20 * 100
raw_n = manifest()["artifacts"]["raw"].get("rows")
st.write(f"**Mentah {num(raw_n, 0)} → Terintegrasi {num(len(clean), 0)} → Utama {num((clean.Date >= MAIN_START).sum(), 0)} → Development {num(len(frame), 0)}**")
st.caption(f"{num((clean.Date < MAIN_START).sum(), 0)} publikasi warm-up mendahului periode utama. Indikator memakai histori ini sebelum pemotongan tanggal.")
section = st.radio("Analisis", ["Tren dan return", "Distribusi dan outlier", "Stasioneritas dan korelasi"], horizontal=True, key="eda_tab")
reset("eda")
if section == "Stasioneritas dan korelasi":
    col = st.selectbox("Seri development", ["JISDOR", "Daily_Return"], key="eda_series")
    maximum = min(80, len(frame)//2-1)
    if maximum < 2:
        st.info("Development terlalu pendek untuk analisis lag.")
        st.stop()
    lag = st.slider("Lag maksimum", 1, maximum, min(40, maximum), key="eda_lag")
    (stat, p, used_lag, n), data = diagnostics(frame[col], lag)
    st.subheader("Apakah uji ADF menolak hipotesis akar unit?")
    p_label = "<0,0001" if p < .0001 else num(p, 5)
    st.write(f"**{col}** · Statistik {num(stat, 4)} · p {p_label} · lag {used_lag} · N efektif {n}")
    kind = st.radio("Korelasi lag", ["ACF", "PACF"], horizontal=True, key="eda_corr")
    shown = data[data.Statistik == kind]
    fig = go.Figure()
    fig.add_scatter(x=shown.Lag, y=shown.Bawah, mode="lines", line_width=0, showlegend=False)
    fig.add_scatter(x=shown.Lag, y=shown.Atas, mode="lines", line_width=0, fill="tonexty", name="Pita 95% di sekitar nol")
    fig.add_bar(x=shown.Lag, y=shown.Koefisien, name=kind)
    fig.update_xaxes(title="Lag publikasi")
    chart(fig, "Koefisien", 330)
    note(f"ADF {'menolak' if p < .05 else 'gagal menolak'} H0 pada taraf 5%.",
         "ADF menggunakan autolag AIC. ACF mengukur korelasi antarlag dan PACF mengontrol lag lebih pendek.",
         "Uji ini bergantung pada spesifikasi dan cakupan development. PACF memakai metode Yule–Walker (ywm).",
         f"S6 · {scope(frame)}")
    evidence(shown, "Koefisien dan pita 95%", "korelasi_lag")
else:
    subset = dates(frame, "Date", "eda_dates")
    nonempty(subset)
    st.caption(scope(subset))
    if section == "Tren dan return":
        st.subheader("Bagaimana tren dan variasi return development?")
        variable = st.radio("Indikator", ["Kurs dan moving average", "Return harian", "Volatilitas 20 observasi"], horizontal=True, key="eda_indicator")
        cols = {"Kurs dan moving average": ["JISDOR", "MA_5", "MA_20"], "Return harian": ["Return_Pct"], "Volatilitas 20 observasi": ["Volatility_Pct"]}[variable]
        chart(line(subset, "Date", cols), "IDR/USD" if len(cols)>1 else "%", hover="x unified")
        note(f"Rata-rata {cols[0]} dalam rentang ini {num(subset[cols[0]].mean(), 3)}.",
             "MA dan volatilitas memakai observasi publikasi sebelumnya.", "Volatilitas 20 observasi ditampilkan sebagai simpangan baku harian.", "S6/S7 · rupiahlens_features.csv")
        evidence(subset[["Date", *cols]], "Data tren terpilih", "eda_tren")
    else:
        bins = st.slider("Jumlah bin histogram", 8, 100, 40, key="eda_bins")
        series = st.selectbox("Variabel distribusi", ["Return_Pct", "JISDOR"], key="eda_distribution")
        st.subheader("Bagaimana distribusi nilai pada rentang ini?")
        chart(px.histogram(subset, x=series, nbins=bins, marginal="box"), "Frekuensi", 360)
        q1, q3 = subset[series].quantile([.25, .75])
        width = 1.5 * (q3 - q1)
        outside = subset[~subset[series].between(q1-width, q3+width)]
        note(f"{len(outside)} dari {len(subset)} observasi berada di luar pagar IQR.",
             f"Pagar bawah {num(q1-width, 3)} dan atas {num(q3+width, 3)} dihitung dari kuartil rentang terpilih.",
             "Nilai ekstrem tetap dipertahankan dalam dataset.", "S6 · rupiahlens_features.csv")
        evidence(outside[["Date", series]], "Kandidat outlier", "kandidat_iqr")
        evidence(subset[["Date", series]], "Data distribusi", "distribusi")
