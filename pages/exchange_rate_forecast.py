import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from components.ui import required, chart, evidence, line, metrics, note, optional, reset, title
from config.settings import KEY, TEAL
from utils.analytics import date_id, num
from utils.evaluation import winners
from utils.forecasting import bundle_gate, interval_for, recompute, validate_points
from utils.loaders import ArtifactError

title("Prediksi kurs", "Snapshot hasil notebook S10 · estimasi pada origin publikasi terakhir")
points = required("forecast")
origin = optional("origin")
if origin is not None:
    validate_points(points, origin)
h = st.selectbox("Horizon publikasi", sorted(points.Horizon.unique()), format_func=lambda value: f"H{value}", key="fx_h")
points = points[points.Horizon == h].copy()
if points.Champion.sum() != 1 or points.Origin_Date.nunique() != 1:
    raise ArtifactError("Periksa origin dan champion tunggal dalam ekspor forecast H" + str(h))
selection = optional("selection")
best_ml = None
if selection is not None:
    champion, best_ml = winners(selection, h)
    if tuple(points[points.Champion].iloc[0][KEY]) != champion:
        raise ArtifactError("Champion snapshot berbeda dari hasil seleksi validation.")
points["Peran"] = ["Champion (berdasarkan validation)" if row.Champion else
                  ("Best ML" if tuple(row[KEY]) == best_ml else "Pembanding") for _, row in points.iterrows()]
points.sort_values("Champion", ascending=False, inplace=True)
choice = st.radio("Konfigurasi forecast", points.Peran.tolist(), horizontal=True, key="fx_role")
row = points[points.Peran == choice].iloc[0]
reset("fx")
st.subheader(f"{row.Model} · {row.Scenario} · {row.Target_Mode}")
st.caption(f"Origin {date_id(row.Origin_Date)} · Target {h} observasi publikasi setelah origin")
metrics([("Kurs pada origin", num(row.Current_Rate, 0)), ("Forecast · IDR/USD", num(row.Forecast_Rate, 3)),
         ("Perubahan · IDR", num(row.Change_IDR, 3)), (row.Direction, num(row.Change_Pct, 3)+"%")])
history = optional("clean")
if history is not None:
    count = st.radio("Riwayat publikasi", [30, 60, 120], index=1, horizontal=True, key="fx_history")
    recent = history[history.Date <= row.Origin_Date].tail(count)
    st.subheader("Bagaimana riwayat kurs sampai origin?")
    chart(line(recent, "Date", ["JISDOR"]), "IDR/USD", 290, "x unified")
    st.caption(f"{len(recent)} publikasi aktual hingga {date_id(row.Origin_Date)} · preprocessed_jisdor.csv")
    evidence(recent, "Riwayat yang ditampilkan", "riwayat_forecast")
bands = optional("interval") if row.Champion else None
band = interval_for(row, bands) if bands is not None else None
st.subheader("Berapa estimasi pada horizon terpilih?")
fig = go.Figure()
fig.add_scatter(x=[f"H{h}"], y=[row.Forecast_Rate], mode="markers", name=row.Model,
                marker=dict(symbol="diamond-open", size=15, color=TEAL, line_width=3),
                error_y=dict(type="data", symmetric=False, array=[band.Upper-row.Forecast_Rate],
                             arrayminus=[row.Forecast_Rate-band.Lower]) if band is not None else None,
                hovertemplate="%{x} · %{y:,.3f} IDR/USD<extra>%{fullData.name}</extra>")
fig.add_hline(y=row.Current_Rate, line_dash="dot", line_color="#64748B")
limits = [row.Current_Rate, row.Forecast_Rate]
if band is not None:
    limits.extend([band.Lower, band.Upper])
padding = max(1, (max(limits) - min(limits)) * 0.2)
fig.update_yaxes(range=[min(limits)-padding, max(limits)+padding],
                 tickformat=",.2f" if max(limits)-min(limits)<5 else ",.0f")
chart(fig, "IDR/USD", 305)
if band is not None:
    note(f"Rentang prediksi empiris {num(band.Lower, 0)}–{num(band.Upper, 0)} IDR/USD. Radius {num(band.Error_Quantile, 1)}.",
         f"Kuantil absolut residual validation memakai metode higher pada level nominal {num(band.Nominal_Level_Pct, 0)}%. Cakupan test historis {num(band.Historical_Test_Coverage_Pct, 3)}%.",
         "Validation juga dipakai memilih champion. Cakupan masa depan dapat berubah.", "rupiahlens_forecast_interval.csv · S10")
else:
    st.write("Rentang prediksi empiris · N/A. Kalibrasi khusus konfigurasi ini belum tersedia.")
st.caption("Garis putus menandai kurs pada origin. Arah merangkum selisih point forecast dan kurs origin. Tanggal publikasi masa depan belum terverifikasi.")
summary = points.copy()
training = optional("training")
if training is not None:
    summary = summary.merge(training, on=KEY, validate="one_to_one", how="left")
    if summary.Fit_Cutoff.isna().any() or not summary.Fit_Cutoff.eq(summary.Origin_Date).all():
        raise ArtifactError("Fit_Cutoff S10 berbeda dari origin forecast.")
    st.caption(f"Cutoff fit {date_id(summary.Fit_Cutoff.iloc[0])}")
official = optional("metrics")
if official is not None:
    for dataset in ["Validation", "Test"]:
        mae = official.loc[official.Dataset.eq(dataset), KEY + ["MAE"]].rename(columns={"MAE": f"MAE_{dataset}"})
        summary = summary.merge(mae, on=KEY, how="left", validate="one_to_one")
st.subheader("Bagaimana champion dibandingkan dengan alternatif?")
st.dataframe(summary, hide_index=True, width="stretch")
download = summary[summary.Peran == choice].copy()
if band is not None:
    for col in ["Error_Quantile", "Lower", "Upper", "Nominal_Level_Pct", "Historical_Test_Coverage_Pct"]:
        download[col] = band[col]
evidence(download, "Unduh estimasi terpilih dan metadata", "forecast_terpilih")
reason = bundle_gate()
if reason or origin is None:
    st.caption("Mode snapshot · " + (reason or "Pulihkan fitur origin S10 untuk menghitung ulang."))
elif st.button("Hitung ulang prediksi", key="fx_recompute"):
    with st.spinner("Menghitung prediksi untuk origin yang sama…"):
        value = recompute(row, origin)
    st.success(f"Inferensi sesuai snapshot · {num(value, 3)} IDR/USD.")
