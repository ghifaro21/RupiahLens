import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from components.ui import required, chart, dates, evidence, metrics, nonempty, note, optional, reset, scope, title
from config.settings import KEY, METRICS, NAVY, SLATE, TEAL
from utils.analytics import date_id, num
from utils.evaluation import config_rows, confusion, match_rows, scores, winners
from utils.loaders import ArtifactError

title("Evaluasi model", "Seleksi memakai MAE validation. Evaluasi test mengukur generalisasi pada observasi berikutnya.")
official = required("metrics")
selection = required("selection")
horizons = sorted(set(official.Horizon) & set(selection.Horizon))
if not horizons:
    raise ArtifactError("Horizon evaluasi dan seleksi validation tidak cocok.")
with st.expander("Pengaturan evaluasi"):
    h = st.selectbox("Horizon publikasi", horizons, format_func=lambda v: f"H{v}", key="eval_h")
    datasets = [v for v in ("Test", "Validation") if v in set(official.loc[official.Horizon == h, "Dataset"])]
    dataset = st.radio("Dataset evaluasi", datasets, horizontal=True, key="eval_dataset")
    reset("eval")
winner, ml = winners(selection, h)
official = official[official.Horizon == h]
test_win = config_rows(official[official.Dataset == "Test"], winner)
metrics([("Champion validation", winner[1]), ("MAE test champion", num(test_win.MAE.iloc[0], 3) if len(test_win) else "N/A"),
         ("Skill test vs Naive", num(test_win.MAE_Skill_Pct.iloc[0], 3)+"%" if len(test_win) else "N/A"),
         (f"Best ML · {ml[2]} · {ml[3]}" if ml else "Best ML validation", ml[1] if ml else "N/A")])
full = official[official.Dataset == dataset].copy()
full["Konfigurasi"] = full[KEY[1:]].agg(" · ".join, axis=1)
baseline = config_rows(full, (h, "Naive", "A", "Level"))
if len(baseline) != 1:
    raise ArtifactError("Baseline Naive A Level tidak tersedia untuk split ini.")
split_meta = optional("splits")
if split_meta is not None:
    selected_split = split_meta[(split_meta.Dataset == dataset) & (split_meta.Horizon == h)]
    if len(selected_split):
        split_row = selected_split.iloc[0]
        st.caption(f"{dataset} · {int(split_row.Observations)} observasi · Origin {date_id(split_row.First_Origin)} – {date_id(split_row.Last_Origin)} · Target terakhir {date_id(split_row.Last_Target)}")
tab = st.radio("Tampilan evaluasi", ["Performa", "Backtest dan residual", "Fitting dan split"], horizontal=True, key="eval_view")
if tab == "Performa":
    st.subheader(f"Performa {dataset.lower()} seluruh konfigurasi")
    measure = st.selectbox("Metrik", METRICS, key="eval_metric")
    units = {"MAE": "IDR/USD", "RMSE": "IDR/USD", "R2": "R²"}
    lower = measure in ("MAE", "RMSE", "MAPE_Pct")
    logscale = st.checkbox("Skala logaritmik", key="eval_log") if full[measure].gt(0).all() else False
    ranking = full.sort_values(measure, ascending=not lower)
    fig = px.bar(ranking, x=measure, y="Konfigurasi", orientation="h",
                 hover_data=["N", "Champion"], color_discrete_sequence=[NAVY], log_x=logscale)
    fig.update_yaxes(categoryorder="array", categoryarray=ranking.Konfigurasi.tolist())
    fig.add_vline(x=baseline[measure].iloc[0], line_dash="dot", line_color=SLATE)
    if measure == "MAE_Skill_Pct":
        fig.add_vline(x=0, line_color=SLATE)
    fig.update_xaxes(title=f"{measure} ({units.get(measure, '%')})")
    chart(fig, height=max(470, len(ranking)*32))
    tied = full[np.isclose(full.MAE, baseline.MAE.iloc[0], rtol=0, atol=.0005)].Model.unique()
    note(f"Baseline {measure} {num(baseline[measure].iloc[0], 3)}. MAE setara dengan Naive pada presisi tampilan untuk {', '.join(tied)}.",
         f"Nilai lebih {'kecil' if lower else 'besar'} lebih baik. Setiap konfigurasi memakai {int(baseline.N.iloc[0])} target pada split {dataset}.",
         "Peringkat test bersifat deskriptif. R² tinggi pada level kurs tidak menjamin prediksi arah tepat.",
         "rupiahlens_model_evaluation.csv · S9")
    evidence(full, "Metrik resmi split lengkap", "metrik_resmi")
    evidence(selection[selection.Horizon == h], "Pemilihan berdasarkan validation", "seleksi_validation")
elif tab == "Backtest dan residual":
    labels = full.Konfigurasi.tolist()
    selected = st.selectbox("Model · skenario · mode target", labels, index=labels.index(" · ".join(winner[1:])), key="eval_model")
    key = tuple(full[full.Konfigurasi == selected].iloc[0][KEY])
    predictions = required("pred")
    predictions = predictions[predictions.Dataset == dataset]
    paired = match_rows(config_rows(predictions, key), config_rows(predictions, (h, "Naive", "A", "Level")))
    subset = dates(paired, "Target_Date", f"eval_dates_{dataset}_{h}")
    nonempty(subset)
    st.caption("Rentang terpilih · " + scope(subset, "Target_Date"))
    sub = scores(subset)
    base_sub = scores(subset.assign(Predicted=subset.Baseline))
    submetrics = pd.DataFrame([{"Konfigurasi": selected, **sub}, {"Konfigurasi": "Baseline Naive", **base_sub}])
    st.subheader("Seberapa dekat prediksi dengan kurs publikasi berikutnya?")
    fig = go.Figure()
    for col, label, color, dash in [("Actual", "Aktual", NAVY, "solid"), ("Predicted", selected, TEAL, "dash"), ("Baseline", "Naive", SLATE, "dot")]:
        fig.add_scatter(x=subset.Target_Date, y=subset[col], name=label, mode="lines" if len(subset)>1 else "markers",
                        line=dict(color=color, dash=dash), customdata=subset.assign(Origin=subset.Date.dt.strftime("%d/%m/%Y"))[["Origin", "Residual"]],
                        hovertemplate="%{y:,.2f} IDR/USD<br>Origin %{customdata[0]} · residual model %{customdata[1]:,.2f}<extra>%{fullData.name}</extra>")
    chart(fig, "IDR/USD", hover="x unified")
    diagnostic = st.selectbox("Diagnosis error", ["Residual per tanggal", "Histogram residual", "Perubahan aktual vs prediksi", "Confusion matrix arah"], key="eval_diagnostic")
    if diagnostic == "Residual per tanggal":
        diag = px.line(subset, x="Target_Date", y="Residual", markers=len(subset)==1)
        diag.add_hline(y=0, line_dash="dot")
        axis = "Aktual − prediksi (IDR/USD)"
    elif diagnostic == "Histogram residual":
        diag = px.histogram(subset, x="Residual", labels={"Residual": "Residual (IDR/USD)"})
        axis = "Frekuensi"
    elif diagnostic == "Perubahan aktual vs prediksi":
        diag = px.scatter(x=subset.Actual-subset.Current_Rate, y=subset.Predicted-subset.Current_Rate,
                          labels={"x": "Perubahan aktual (IDR/USD)", "y": "Perubahan prediksi (IDR/USD)"})
        axis = "Perubahan prediksi (IDR/USD)"
    else:
        matrix = confusion(subset)
        diag = px.imshow(matrix, text_auto=True, color_continuous_scale="Blues",
                         labels={"x": "Arah prediksi", "y": "Arah aktual", "color": "Observasi"})
        axis = "Arah aktual"
    chart(diag, axis, 340)
    note(f"MAE {num(sub['MAE'], 3)} IDR/USD dan kecocokan arah {num(sub['Directional_Accuracy_Pct'], 3)}% pada {sub['N']} target.",
         "Residual positif berarti model memprediksi kurs terlalu rendah. Arah memakai tanda perubahan terhadap kurs origin.",
         "Naive memprediksi tetap sehingga hanya tepat arah bila kurs aktual tidak berubah.", "rupiahlens_predictions.csv · S9")
    evidence(submetrics, "Metrik hitung ulang · rentang terpilih", "metrik_backtest")
    evidence(subset, "Prediksi dan baseline per target", "prediksi_backtest")
else:
    split = required("splits")
    split = split[split.Horizon == h].copy()
    st.subheader("Kapan origin dan label setiap split tersedia?")
    fig = px.timeline(split, x_start="First_Origin", x_end="Last_Target", y="Dataset", color="Dataset",
                      hover_data=["Observations", "Last_Origin", "Last_Target"])
    chart(fig, height=275)
    st.caption("Development mencakup train, validation dan label yang tersedia di batas internal. Target terakhir setiap split tetap berada dalam cutoff.")
    evidence(split, "Tanggal origin, target dan ukuran split", "split")
    fitting = required("fitting")
    fitting = fitting[fitting.Horizon == h].copy()
    fitting["Konfigurasi"] = fitting[KEY[1:]].agg(" · ".join, axis=1)
    long = fitting.melt(id_vars=["Konfigurasi", "CV_MAE_SD", "CV_Gap"], value_vars=["CV_Train_MAE", "CV_MAE", "Validation_MAE"], var_name="Pengukuran", value_name="MAE")
    st.subheader("Bagaimana MAE berubah antara train, CV dan validation?")
    fig = px.bar(long, x="MAE", y="Konfigurasi", color="Pengukuran", barmode="group", orientation="h", hover_data=["CV_MAE_SD", "CV_Gap"])
    fig.add_vline(x=fitting.Naive_CV_MAE.iloc[0], line_dash="dot")
    chart(fig, height=620)
    note(f"Gap CV−train berkisar {num(fitting.CV_Gap.min(), 3)} hingga {num(fitting.CV_Gap.max(), 3)} IDR/USD.",
         "Garis putus menandai MAE Naive pada CV. Simpangan antar-fold tersedia pada tooltip.",
         "Perbedaan MAE memberi indikasi generalisasi. Skor fold individual tidak diekspor.", "rupiahlens_fitting_analysis.csv · S9")
    evidence(fitting, "Diagnosis fitting", "fitting")
    for source, label in [("grid", "Hasil grid seluruh kandidat"), ("best", "Parameter ML terpilih"), ("arima", "Tuning order ARIMA pada validation")]:
        data = optional(source)
        if data is not None:
            evidence(data[data.Horizon == h], label, source)
