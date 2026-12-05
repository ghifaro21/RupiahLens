import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from components.ui import required, chart, evidence, line, note, reset, title
from config.settings import GROUPS, FEATURES, NAVY, TEAL
from utils.analytics import date_id, num
from utils.features import definition

title("Rekayasa fitur", "Nilai input tersedia sesudah publikasi JISDOR pada origin t")
frame = required("features")
catalog = required("catalog")
group = st.selectbox("Kelompok fitur", GROUPS, key="feat_group")
names = [name for name in GROUPS[group].split() if name in set(catalog.Feature)]
name = st.selectbox("Fitur", names, key="feat_name")
dates = frame.Date.dt.date.tolist()
chosen = st.date_input("Origin historis", value=dates[-1], min_value=dates[0], max_value=dates[-1], key="feat_date", format="DD/MM/YYYY")
reset("feat")
if chosen not in dates:
    st.info("Tanggal ini tidak memiliki publikasi. Pilih salah satu origin yang tersedia.")
    st.stop()
i = dates.index(chosen)
row = frame.iloc[i]
window = frame.iloc[max(0, i-59):i+1].copy()
desc, unit = definition(name)
value = row[name]
shown = value if isinstance(value, str) else num(value, 5 if unit=="desimal" else 2)
st.subheader(f"{name} pada {date_id(chosen)}")
st.metric(unit, shown)
fig = line(window, "Date", [name])
fig.add_scatter(x=[row.Date], y=[value], mode="markers", marker=dict(size=10, color=TEAL), name="Origin t")
chart(fig, unit, 320)
note(desc, f"Grafik menampilkan {len(window)} publikasi hingga origin. Nilai fitur berasal dari baris ekspor S7.",
     "Hubungan antarfitur dan waktu tidak membuktikan pengaruh kausal.", "rupiahlens_features.csv")
st.subheader("Observasi mana yang membentuk input dan target?")
history = required("clean")
history = history[history.Date <= row.Date].tail(60)
fig = line(history, "Date", ["JISDOR"])
fig.add_scatter(x=window.Date, y=window.MA_5, name="MA_5", line=dict(color=TEAL, dash="dash"))
fig.add_scatter(x=[row.Date], y=[row.Current_Rate], name="Origin t", mode="markers", marker_size=10)
if len(history)>1:
    fig.add_scatter(x=[history.Date.iloc[-2]], y=[row.Lag_1], name="Lag_1", mode="markers", marker_symbol="diamond")
chart(fig, "IDR/USD", 300, "x unified")
align = []
for horizon in [1, 5, 20]:
    target = row[f"Target_Date_{horizon}"]
    align.append({"Origin": row.Date, "Horizon publikasi": horizon, "Tanggal target": target,
                  "Target IDR/USD": row[f"Target_{horizon}"], "Target return (desimal)": row[f"Target_Return_{horizon}"],
                  "Status label": "Belum teramati" if pd.isna(target) else "Teramati"})
st.dataframe(pd.DataFrame(align), hide_index=True)
st.caption("Target menggunakan publikasi berikutnya dan disimpan terpisah dari input. Ketersediaan label H5/H20 hanya menunjukkan horizon target.")
evidence(pd.DataFrame({"Fitur": FEATURES, "Nilai pada origin": [str(row[f]) for f in FEATURES]}), "Seluruh input pada origin", "fitur_origin")
listing = catalog[catalog.Feature.isin(names)].copy()
listing["Definisi dan lookback"] = listing.Feature.map(lambda f: definition(f)[0])
listing["Unit"] = listing.Feature.map(lambda f: definition(f)[1])
listing["Tipe"] = listing.Feature.map(lambda f: str(frame[f].dtype))
evidence(listing, "Katalog kelompok terpilih", "katalog_fitur")
evidence(window[["Date", name]], "Observasi grafik fitur", "riwayat_fitur")
st.caption("Ridge menstandardisasi fitur numerik. OneHotEncoder memakai handle_unknown='ignore', sehingga kategori yang baru muncul setelah train dapat diproses.")
