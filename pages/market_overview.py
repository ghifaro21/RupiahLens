import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from components.ui import chart, dates, evidence, metrics, nonempty, note, reset, scope, title
from config.settings import NAVY, SLATE, TEAL, TERM_COLORS
from utils.analytics import date_id, direction, num, period_change
from components.ui import required

title("USD/IDR Market Overview", "Kurs referensi JISDOR Bank Indonesia · rupiah per dolar AS")
history = required("features")
last = history.Date.max()
periods = {"1 bulan": 1, "3 bulan": 3, "1 tahun": 12, "Semua": None}


def start_for(preset):
    months = periods[preset]
    return max(history.Date.min(), last - pd.DateOffset(months=months)).date() if months else history.Date.min().date()


with st.expander("Periode dan indikator"):
    preset = st.radio("Rentang cepat", periods, index=2, horizontal=True, key="market_preset")
    window = dates(history, "Date", f"market_dates_{preset}", start_for(preset))
    terms = list(history.Government_Term.unique())
    selected = st.multiselect("Periode pemerintahan", terms, default=terms, key="market_terms")
    averages = st.multiselect("Moving average", ["MA_5", "MA_20"], default=["MA_20"], key="market_ma")
    shade = st.checkbox("Tandai periode pemerintahan", key="market_shade")
    reset("market")
frame = window[window.Government_Term.isin(selected)].copy()
nonempty(frame)
frame["Change_IDR"] = frame.Current_Rate - frame.Lag_1
frame["Return_Pct"] = frame.Daily_Return * 100
frame["Volatility_Pct"] = frame.Volatility_20 * 100
tail = frame.iloc[-1]
st.caption(f"{scope(frame)} · Publikasi terakhir dalam dataset {date_id(last)}")
metrics([("Kurs akhir · IDR/USD", num(tail.JISDOR, 0)), ("Selisih harian", f"{num(tail.Change_IDR, 0)} IDR"),
         ("Perubahan harian", f"{num(tail.Return_Pct, 3)}%"), ("Volatilitas 20 observasi", f"{num(tail.Volatility_Pct, 3)}%")])
st.subheader("Bagaimana kurs bergerak selama periode terpilih?")
fig = go.Figure()
segments = frame.groupby(frame.index.to_series().diff().ne(1).cumsum())
for number, (_, part) in enumerate(segments):
    for col, color, dash in [("JISDOR", NAVY, "solid"), ("MA_5", TEAL, "dot"), ("MA_20", SLATE, "dash")]:
        if col != "JISDOR" and col not in averages:
            continue
        fig.add_scatter(x=part.Date, y=part[col], name=col, legendgroup=col, showlegend=number==0,
                        mode="lines" if len(part)>1 else "markers", line=dict(color=color, dash=dash),
                        customdata=part[["Government_Term", "Return_Pct"]].to_numpy(),
                        hovertemplate="%{y:,.2f} IDR/USD · %{customdata[0]}<br>Return %{customdata[1]:.3f}%<extra>%{fullData.name}</extra>")
if shade:
    for term, part in frame.groupby("Government_Term"):
        fig.add_vrect(x0=part.Date.min(), x1=part.Date.max(), fillcolor=TERM_COLORS.get(term, SLATE),
                      opacity=0.08, line_width=0, layer="below")
fig.update_xaxes(rangeslider=dict(visible=True, thickness=0.09))
chart(fig, "IDR/USD", hover="x unified")
change = period_change(frame.JISDOR)
note(f"Perubahan awal–akhir {num(change)}% ({direction(change).lower()}). Kurs berkisar {num(frame.JISDOR.min(), 0)}–{num(frame.JISDOR.max(), 0)} IDR/USD.",
     "Kenaikan USD/IDR berarti rupiah melemah. Moving average merangkum publikasi terakhir.",
     "Return harian memakai lag asli sebelum filter. Satu observasi belum cukup untuk perubahan periode.",
     "rupiahlens_features.csv · S7")
st.subheader("Di mana perubahan harian paling besar?")
view = st.radio("Indikator harian", ["Return", "Volatilitas 20 observasi"], horizontal=True, key="market_detail")
detail = go.Figure()
if view == "Return":
    detail.add_bar(x=frame.Date, y=frame.Return_Pct, marker_color=np.where(frame.Return_Pct > 0, "#B45309", TEAL),
                   customdata=frame.Return_Pct.map(direction),
                   hovertemplate="%{x|%d/%m/%Y} · %{y:.3f}% · %{customdata}<extra></extra>")
    extreme = frame.loc[frame.Return_Pct.abs().idxmax()]
    st.caption(f"Perubahan absolut terbesar pada {date_id(extreme.Date)} · {num(extreme.Return_Pct, 3)}% ({direction(extreme.Return_Pct).lower()}).")
else:
    for _, part in segments:
        detail.add_scatter(x=part.Date, y=part.Volatility_Pct, mode="lines+markers" if len(part)==1 else "lines",
                           line_color=TEAL, showlegend=False)
    st.caption(f"Volatilitas tertinggi {num(frame.Volatility_Pct.max(), 3)}%. Simpangan baku sampel return harian selama 20 publikasi, tanpa annualisasi.")
chart(detail, "%", 320)
evidence(frame[["Date", "Government_Term", "JISDOR", *averages, "Lag_1", "Change_IDR", "Return_Pct", "Volatility_Pct"]],
         "Lihat dan unduh observasi terpilih", "market_overview")
